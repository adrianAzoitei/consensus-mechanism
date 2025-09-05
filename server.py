import random
import socket
import struct
import threading
import queue
from queue import Queue
from operations import OpType, Operation

import logging
import argparse
from time import sleep
from typing import Dict

logger = logging.getLogger(__name__)

HOST = "127.0.0.1"  # Standard loopback interface address (localhost)
PORT = 54321  # Port to listen on (non-privileged ports are > 1023)


class Server:
    def __init__(
        self,
        host: str,
        port: int,
        id: int,
        server_hosts: dict[int, str],
        leader_id=-1,
    ):
        self.logger = logging.getLogger("TCPServer")
        self.id = id
        self.host = host
        self.port = port
        self.listening_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.queue: queue.Queue[tuple[int, bytes]] = Queue()
        self.stop_event = threading.Event()
        self.servers = server_hosts
        self.votes = []
        self.server_sockets: Dict[int, socket.socket] = {}
        self.leader_id = leader_id
        self.candidate = False

    def handle_connection(self, conn: socket.socket, addr: str):
        with conn:
            logger.info(f"Connection from {addr}")
            while True:
                try:
                    # 4 bytes header indicating payload size
                    size = conn.recv(4)
                    if not size:
                        break  # connection was closed
                    id = conn.recv(1)
                    id = struct.unpack("<b", id)[0]
                    size = struct.unpack("<I", size)[0]
                    if size > 0:
                        data = conn.recv(size)
                        self.queue.put((id, data))
                except Exception as e:
                    logger.error(f"Connection closed ungracefully: {e}")
            logger.info(f"{addr} disconnected")

    def dequeue_messages(self):
        self.logger.info("Dequeueing messages...")
        while True:
            id, item = self.queue.get()
            op = item[-1]
            match op:
                case OpType.HB:
                    if self.id == self.leader_id:
                        # this a HB reply
                        # TODO: reset heartbeat ack timeout
                        continue
                    # TODO: should check if the leader changed?
                    # should stop heartbeats (self.stop_event.set())
                    self.logger.info(f"Heartbeat from: {id}")
                    self.leader_id = id
                    self.candidate = False
                    self.send(id, Operation(OpType.HB, self.id, None))
                case OpType.CANDIDATE:
                    if not self.candidate:
                        self.logger.info(f"Voting for {id}")
                        self.send(id, Operation(OpType.VOTE, self.id, None))
                case OpType.VOTE:
                    self.logger.info(f"Vote from {id}")
                    self.votes.append(id)

    def connect(self, target_id: int):
        srv = self.servers[target_id]
        while not self.stop_event.is_set():
            host, port = srv.split(":")
            self.logger.info(f"Connecting to server {target_id} at {host}:{port}")
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.connect((host, int(port)))
                self.server_sockets[target_id] = s
                break
            except Exception as e:
                self.logger.error(f"Could not connect to {host}:{port}. Error: {e}")
            # TODO: exponential backoff
            self.stop_event.wait(0.3)

    def send(self, target_id: int, op: Operation):
        host, port = self.servers[target_id].split(":")
        s = self.server_sockets.get(target_id)
        msg = op.serialize()
        # self.logger.info(f"Sending to {host}:{str(port)} - {msg.hex('-')}")
        if s is None:
            self.logger.error(f"No connection established with {host}:{str(port)}")
            return
        try:
            s.sendall(msg)
        except Exception as e:
            self.logger.error(
                f"Could not send message to {host}:{int(port)}. Error: {e}"
            )

    def heartbeat(self):
        while not self.stop_event.is_set():
            if self.id == self.leader_id:
                # TODO: revisit this
                if not self.stop_event.wait(0.15):
                    for id, _ in self.servers.items():
                        self.send(id, Operation(OpType.HB, self.id, None))

    def _send_run_message(self, target_id: int):
        self.send(target_id, Operation(OpType.CANDIDATE, self.id, None))

    def run_for_leader(self):
        while not self.stop_event.is_set():
            seed = random.randint(1, 3)
            if not self.stop_event.wait(seed * 0.1):
                # no leaders elected yet, i'm not yet a candidate
                if not self.candidate and self.leader_id == -1:
                    self.votes = []
                    self.logger.info("Running for leader.")
                    self.candidate = True
                    for id, _ in self.servers.items():
                        threading.Thread(
                            target=self._send_run_message,
                            args=(id,),
                        ).start()
                # no leaders elected yet, and i'm already a candidate
                elif self.leader_id == -1:
                    a = set(self.votes)
                    b = set(self.servers.keys())
                    if len(a.intersection(b)) == len(self.servers):
                        self.logger.info("Became leader.")
                        self.leader_id = self.id
                    self.candidate = False

    def start(self):
        self.stop_event.clear()
        self.listening_socket.bind((self.host, self.port))
        self.listening_socket.listen()
        if self.leader_id == self.id:
            self.logger.info("Starting leader.")
        logger.info(f"Listening on {host=} {port=}")
        threading.Thread(target=self.dequeue_messages).start()
        for srv in self.servers:
            threading.Thread(target=self.connect, args=(srv,)).start()
        threading.Thread(target=self.run_for_leader).start()
        threading.Thread(target=self.heartbeat).start()
        while True:
            conn, addr = self.listening_socket.accept()
            threading.Thread(target=self.handle_connection, args=(conn, addr)).start()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Raft for poor people.")
    parser.add_argument("--host", help=f"Host to listen on. Default: {HOST}")
    parser.add_argument("--port", type=int, help=f"Port to listen on. Default: {PORT}")
    parser.add_argument("--id", type=int, help="Server ID.")
    parser.add_argument(
        "--leader", type=bool, help="Force this server to be leader. Default: False"
    )
    parser.add_argument(
        "--loglevel",
        default="warning",
        help="Provide logging level. Example --loglevel debug. Default:warning",
    )
    args = parser.parse_args()

    logging.basicConfig(level=args.loglevel.upper())

    host, port = args.host if args.host else HOST, args.port if args.port else PORT

    with open("./config/servers.txt", "r") as servers_file:
        servers = {}
        server_id = -1
        for line in servers_file.readlines():
            row = line.strip()
            id, hostname = row.split(",")
            if str(args.id) == id:
                server_id = int(id)
            else:
                servers[int(id)] = hostname
    if args.leader:
        server = Server(
            host,
            port,
            server_id,
            server_hosts=servers,
            leader_id=server_id,
        )
    else:
        server = Server(host, port, server_id, server_hosts=servers)
    server.start()

import socket
import struct
import threading
import queue
from queue import Queue

import logging
import argparse

logger = logging.getLogger(__name__)

HOST = "127.0.0.1"  # Standard loopback interface address (localhost)
PORT = 65432  # Port to listen on (non-privileged ports are > 1023)


class TCPServer:
    def __init__(self, host: str, port: int):
        self.logger = logging.getLogger("TCPServer")
        self.host = host
        self.port = port
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.queue: queue.Queue[tuple[socket.socket, bytes]] = Queue()

    def handle_connection(self, conn: socket.socket, addr: str):
        with conn:
            logger.info(f"Connection from {addr}")
            while True:
                try:
                    size = conn.recv(4)
                    if not size:
                        break  # connection was closed
                    size = struct.unpack("<I", size)
                    data = conn.recv(size[0])
                    if not data:
                        break
                    self.queue.put((conn, data))
                except Exception as e:
                    logger.error(f"Connection closed ungracefully: {e}")
            logger.info(f"{addr} disconnected")

    def dequeue(self):
        self.logger.info("Dequeueing messages...")
        while True:
            conn, item = self.queue.get()
            self.logger.info(f"{conn}: {item.hex('-')}")
            conn.sendall(item)

    def start(self):
        self.socket.bind((self.host, self.port))
        self.socket.listen()
        logger.info(f"Listening on {host=} {port=}")
        threading.Thread(target=self.dequeue).start()
        while True:
            conn, addr = self.socket.accept()
            threading.Thread(target=self.handle_connection, args=(conn, addr)).start()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Redis for poor people.")
    parser.add_argument("--host", help=f"Host to listen on. Default: {HOST}")
    parser.add_argument("--port", type=int, help=f"Port to listen on. Default: {PORT}")
    parser.add_argument(
        "--loglevel",
        default="warning",
        help="Provide logging level. Example --loglevel debug. Default:warning",
    )
    args = parser.parse_args()

    logging.basicConfig(level=args.loglevel.upper())

    host, port = args.host if args.host else HOST, args.port if args.port else PORT
    server = TCPServer(host, port)
    server.start()

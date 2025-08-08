import socket
import threading

import logging
import argparse

logger = logging.getLogger(__name__)

HOST = "127.0.0.1"  # Standard loopback interface address (localhost)
PORT = 65432  # Port to listen on (non-privileged ports are > 1023)


def handle_connection(conn: socket.socket, addr: str):
    with conn:
        logger.info(f"Connection from {addr}")
        while True:
            try:
                data = conn.recv(1024)
                if not data:
                    break  # connection was closed
                logger.info(f"{addr}: {data}")
                conn.sendall(data)
            except Exception as e:
                logger.error(f"Connection closed ungracefully: {e}")
        logger.info(f"{addr} disconnected")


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

    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind((host, port))
    s.listen()
    logger.info(f"Listening on {host=} {port=}")
    while True:
        conn, addr = s.accept()
        threading.Thread(target=handle_connection, args=(conn, addr)).start()

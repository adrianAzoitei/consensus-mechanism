import socket
import threading
import sys

import argparse


HOST = "127.0.0.1"  # Standard loopback interface address (localhost)
PORT = 65432  # Port to listen on (non-privileged ports are > 1023)


def handle_connection(conn: socket.socket, addr: str):
    with conn:
        print(f"Connection from {addr}")
        while True:
            try:
                data = conn.recv(1024)
                if not data:
                    break  # connection was closed
                print(f"{addr}: {data}")
                conn.sendall(data)
            except Exception as e:
                print(f"Connection closed ungracefully: {e}")
        print(f"{addr} disconnected")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Redis for poor people.")

    parser.add_argument("--host", help=f"Host to listen on. Default: {HOST}")
    parser.add_argument("--port", type=int, help=f"Port to listen on. Default: {PORT}")
    args = parser.parse_args()
    host, port = args.host if args.host else HOST, args.port if args.port else PORT

    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind((host, port))
    s.listen()
    print(f"Listening on {host=} {port=}")
    while True:
        conn, addr = s.accept()
        threading.Thread(target=handle_connection, args=(conn, addr)).start()

import socket
import argparse
from time import sleep

HOST = "127.0.0.1"  # The server's hostname or IP address
PORT = 65432  # The port used by the server


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Redis for poor people.")

    parser.add_argument("--host", help=f"Host to connect to. Default: {HOST}")
    parser.add_argument("--port", type=int, help=f"Port to connect to. Default: {PORT}")
    args = parser.parse_args()
    host, port = args.host if args.host else HOST, args.port if args.port else PORT

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((host, port))
        while True:
            s.sendall(b"Hello, world")
            data = s.recv(1024)
            print(f"Received {data!r}")
            sleep(1)

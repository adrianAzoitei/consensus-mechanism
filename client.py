import socket
import argparse
from time import sleep

from operations import OpType, Operation

# import struct
import random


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
            val = random.randint(1, 10)
            op = Operation(OpType.SET, val)
            msg = op.serialize()
            # msg_size = random.randint(1, 10)
            # msg = random.randbytes(msg_size)
            # msg = b"".join([struct.pack("<I", msg_size), msg])
            print(msg.hex("-"))
            print("sending...")
            print()
            s.sendall(msg)
            data = s.recv(1024)
            print(f"Received {data.hex('-')}")
            print()
            sleep(5)

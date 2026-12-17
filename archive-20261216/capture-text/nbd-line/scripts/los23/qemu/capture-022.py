import select
import socket
import time
from pathlib import Path

with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as stream:
    for attempt in range(250):
        try:
            stream.connect("serial-022.sock")
            break
        except (FileNotFoundError, ConnectionRefusedError):
            if attempt == 249:
                raise
            time.sleep(.02)
    with open("serial-022.log", "wb", buffering=0) as out:
        while True:
            query = Path("query-022")
            if query.exists():
                stream.sendall(b"\r" + query.read_bytes() + b"\r")
                query.unlink()
            if select.select([stream], [], [], 1)[0]:
                data = stream.recv(65536)
                if not data:
                    break
                out.write(data)

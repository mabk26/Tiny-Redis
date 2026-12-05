import socket


def main():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(("0.0.0.0", 6379))
        server.listen()

        while True:
            client, _ = server.accept()
            with client:
                buffer = b""
                while True:
                    data = client.recv(4096)
                    if not data:
                        break
                    buffer += data
                    while b"\r\n" in buffer:
                        message, buffer = buffer.split(b"\r\n", 1)
                        command = message[1:].upper() if message.startswith(b"+") else b""
                        if command == b"PING":
                            client.sendall(b"+PONG\r\n")
                        elif command == b"EXIT":
                            return
                        else:
                            client.sendall(b"-Unknown command!\r\n")


if __name__ == "__main__":
    main()

import socket


class ParsingError(Exception):
    pass


def parse_request(buffer):
    """Return (arguments, bytes consumed), or None if more data is needed."""
    def read_number(position, prefix):
        if position >= len(buffer):
            return None
        if buffer[position:position + 1] != prefix:
            raise ParsingError
        end = buffer.find(b"\r\n", position)
        if end == -1:
            return None
        number = buffer[position + 1:end]
        if not number.isdigit():
            raise ParsingError
        return int(number), end + 2

    header = read_number(0, b"*")
    if header is None:
        return None
    count, position = header
    if count == 0:
        raise ParsingError

    arguments = []
    for _ in range(count):
        header = read_number(position, b"$")
        if header is None:
            return None
        length, position = header
        end = position + length
        if len(buffer) < end + 2:
            return None
        if buffer[end:end + 2] != b"\r\n":
            raise ParsingError
        arguments.append(buffer[position:end])
        position = end + 2
    return arguments, position


def main():
    store = {}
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
                    while buffer:
                        try:
                            result = parse_request(buffer)
                        except ParsingError:
                            client.sendall(b"-Parsing error!\r\n")
                            # An invalid request has no reliable boundary to recover from.
                            buffer = b""
                            break
                        if result is None:
                            break
                        arguments, consumed = result
                        buffer = buffer[consumed:]
                        command = arguments[0].upper()
                        if command == b"PING" and len(arguments) == 1:
                            client.sendall(b"+PONG\r\n")
                        elif command == b"ECHO" and len(arguments) == 2:
                            message = arguments[1]
                            client.sendall(b"$" + str(len(message)).encode() + b"\r\n" + message + b"\r\n")
                        elif command == b"SET" and len(arguments) == 3:
                            store[arguments[1]] = arguments[2]
                            client.sendall(b"+OK\r\n")
                        elif command == b"GET" and len(arguments) == 2:
                            value = store.get(arguments[1])
                            if value is None:
                                client.sendall(b"$-1\r\n")
                            else:
                                client.sendall(b"$" + str(len(value)).encode() + b"\r\n" + value + b"\r\n")
                        elif command == b"EXIT" and len(arguments) == 1:
                            return
                        elif command in (b"PING", b"ECHO", b"SET", b"GET", b"EXIT"):
                            client.sendall(b"-Parsing error!\r\n")
                        else:
                            client.sendall(b"-Unknown command!\r\n")


if __name__ == "__main__":
    main()

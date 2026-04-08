import socket
import time

from hstest import dynamic_test, TestedProgram
from hstest.stage_test import StageTest
from hstest.check_result import CheckResult

def send_redis_command(host, port, command_parts):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(1.0)
    
    try:
        sock.connect((host, port))
        command = format_redis_command(command_parts)
        sock.send(command.encode('utf-8'))
        
        try:
            response = sock.recv(1024)
            time.sleep(0.1)
            try:
                response += sock.recv(1024)
            except:
                pass
            return response
        except socket.timeout:
            if command_parts and command_parts[0].upper() == 'EXIT':
                return 'OK'
            raise

    finally:
        sock.close()


def format_redis_command(parts):
    if len(parts) == 1:
        command = f"+{parts[0]}\r\n"
    else:
        command = f"*{len(parts)}\r\n"
    
        for part in parts:
            part_str = str(part)
            command += f"${len(part_str)}\r\n{part_str}\r\n"
    
    return command


def ping(host='127.0.0.1', port=6379, message=None):
    if message:
        return send_redis_command(host, port, ['PING', message])
    else:
        return send_redis_command(host, port, ['PING'])


def exit_client(host='127.0.0.1', port=6379):
    return send_redis_command(host, port, ['EXIT'])


class TinyRedisTest(StageTest):
    @dynamic_test
    def test1(self):
        main = TestedProgram(self.source_name)
        main.start_in_background()
        time.sleep(0.2)

        try:
            resp = ping()
    
            exit_client()
        except Exception as e:
            return CheckResult.wrong(f'Got a connection error: {e}')
        
        time.sleep(0.5)
        
        if resp != b'+PONG\r\n':
            return CheckResult.wrong(f'Expected b\'+PONG\\r\\n\', got {resp}')
        return CheckResult.correct()

    @dynamic_test
    def test2(self):
        # Wait for the previous test to finish cleaning up
        time.sleep(2)
        main = TestedProgram(self.source_name)
        main.start_in_background()
        time.sleep(0.2)

        try:
            resp = send_redis_command('127.0.0.1', 6379, ['HELLO'])
    
            exit_client()
        except Exception as e:
            return CheckResult.wrong(f'Got a connection error: {e}')
        
        time.sleep(0.5)
        
        if resp != b'-Unknown command!\r\n':
            return CheckResult.wrong(f'Expected b\'-Unknown command!\\r\\n\', got {resp}')
        return CheckResult.correct()
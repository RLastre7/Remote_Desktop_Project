import json
import socket
import threading

import networking.packets as packets
from networking.client import AgentClient, HostClient

HOST = '127.0.0.1'
TCP_PORT = 7012
UDP_PORT = 7013


class UDPSocket:
    def __init__(self, address: tuple, max_buffer_size: int = 4096):
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.buffer_size = max_buffer_size
        self.address = address
        self.socket.bind(address)

    def recieve(self) -> tuple[bytes, tuple]:
        return self.socket.recvfrom(self.buffer_size)

    def send(self, data: bytes, dest: tuple):
        self.socket.sendto(data, dest)


class Server:
    def __init__(self, tcp_address=(HOST, TCP_PORT), udp_address=(HOST, UDP_PORT)):
        self.tcp_address = tcp_address
        self.udp_address = udp_address
        self.clients = []
        self.hosts = []
        self.agents = []
        self.running = threading.Event()
        self.running.set()
        self.threads = []

        self.tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.tcp_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.tcp_socket.bind(tcp_address)
        self.tcp_socket.listen()
        self.tcp_socket.settimeout(0.5)
        self.udp_socket = UDPSocket(udp_address)
        self.udp_socket.socket.settimeout(0.5)

    def start(self):
        self.running.set()
        self.threads = [
            threading.Thread(target=self.accept_clients, daemon=True),
            threading.Thread(target=self.udp_loop, daemon=True),
            threading.Thread(target=self.console_loop, daemon=True),
        ]
        print(f"[tcp] listening on {self.tcp_address}")
        print(f"[udp] listening on {self.udp_address}")
        for thread in self.threads:
            thread.start()
        for thread in self.threads:
            thread.join()

    def room_users(self, room_code):
        return [client.ip for client in self.clients
                if client.room_code == room_code]

    def update_room_users(self, room_code):
        users = self.room_users(room_code)
        for host in list(self.hosts):
            if host.room_code == room_code:
                host.users = users
                try:
                    host.send_json({'type': 'room_users', 'users': users})
                except OSError:
                    pass

    def forward_input(self, room_code, payload):
        for host in list(self.hosts):
            if host.room_code == room_code:
                try:
                    host.send_json({'type': 'input', 'input': payload})
                except OSError:
                    pass

    def console_loop(self):
        while self.running.is_set():
            try:
                command = input('server> ').strip().lower()
            except (EOFError, KeyboardInterrupt):
                self.shutdown()
                break
            if command in ('quit', 'exit'):
                self.shutdown()
                break

    def shutdown(self):
        if not self.running.is_set():
            return
        self.running.clear()
        for client in list(self.clients):
            client.close()
        self.clients.clear()
        self.hosts.clear()
        self.agents.clear()
        self.tcp_socket.close()
        self.udp_socket.socket.close()
        print('[server] shut down')

    def accept_clients(self):
        while self.running.is_set():
            try:
                client_socket, addr = self.tcp_socket.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(target=self.handle_client,
                             args=(client_socket, addr), daemon=True).start()

    def handle_client(self, client_socket, addr):
        client = None
        room_code = None
        try:
            message = json.loads(packets.recieve_packet(client_socket).decode())
            if message.get('type') == 'check_code':
                taken = any(host.room_code == message.get('room_code')
                            for host in self.hosts)
                client_socket.sendall(packets.encode_json(json.dumps({
                    'type': 'code_taken' if taken else 'code_available'})))
                return
            if message.get('type') == 'host':
                room_code = message.get('room_code')
                if any(host.room_code == room_code for host in self.hosts):
                    client_socket.sendall(packets.encode_json(json.dumps({
                        'type': 'error', 'code': 'ERR_CODE_EXISTS'})))
                    return
                client = HostClient(addr[0], room_code,
                                    tcp_socket=client_socket)
                self.hosts.append(client)
                client.send_json({'type': 'join_ok', 'room_code': room_code})
            else:
                room_code = message.get('room_code')
                if not any(host.room_code == room_code for host in self.hosts):
                    client_socket.sendall(packets.encode_json(json.dumps({
                        'type': 'error', 'code': 'ERR_ROOM_NOT_FOUND'})))
                    return
                client = AgentClient(addr[0], room_code,
                                     tcp_socket=client_socket)
                self.agents.append(client)
                client.send_json({'type': 'join_ok', 'room_code': room_code})
            self.clients.append(client)
            room_code = client.room_code
            print(f"[{message.get('type')}] {client.ip} registered "
                  f"({message.get('room_code')})")
            self.update_room_users(room_code)

            while True:
                update = json.loads(packets.recieve_packet(client_socket).decode())
                if update.get('type') == 'host_update' and isinstance(client, HostClient):
                    if 'allow_remote_control' in update:
                        client.allow_remote_control = update['allow_remote_control']
                    if 'sharing_screen' in update:
                        client.sharing_screen = update['sharing_screen']
                if update.get('type') == 'input' and isinstance(client, AgentClient):
                    self.forward_input(client.room_code, update.get('input'))
                print(f"[tcp] {client.ip}: {update}")
        except (ConnectionResetError, ConnectionError, OSError,
                json.JSONDecodeError) as exc:
            print(f"[tcp] {addr} disconnected: {exc}")
        finally:
            if client is not None and client in self.clients:
                self.clients.remove(client)
                if client in self.hosts:
                    self.hosts.remove(client)
                if client in self.agents:
                    self.agents.remove(client)
            client_socket.close()
            if self.running.is_set() and room_code is not None:
                self.update_room_users(room_code)

    def udp_loop(self):
        while self.running.is_set():
            try:
                data, src = self.udp_socket.recieve()
                print(f"[udp] Received from {src}: {len(data)}B")
                self.udp_socket.send(data, src)
            except socket.timeout:
                continue
            except OSError:
                break


def main():
    Server().start()


if __name__ == "__main__":
    main()

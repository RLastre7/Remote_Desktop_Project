import json
import socket
import threading
import tkinter as tk
from queue import Queue

import networking.packets as packets
from networking.client import (AgentClient, HostClient, AGENT_UDP_PORT,
                               get_local_ip)
from user_interface.server_ui import ServerUI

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
    def __init__(self, tcp_address=None, udp_address=None):
        server_ip = get_local_ip()
        self.tcp_address = tcp_address or (server_ip, TCP_PORT)
        self.udp_address = udp_address or (server_ip, UDP_PORT)
        self.ip_address = self.tcp_address[0]
        self.clients = []
        self.hosts = []
        self.agents = []
        self.lock = threading.Lock()
        self.log_queue = Queue()
        self.running = threading.Event()
        self.running.set()
        self.threads = []

        self.tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.tcp_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.tcp_socket.bind(self.tcp_address)
        self.tcp_socket.listen()
        self.tcp_socket.settimeout(0.5)
        self.udp_socket = UDPSocket(self.udp_address)
        self.udp_socket.socket.settimeout(0.5)

    def start(self):
        self.running.set()
        self.threads = [
            threading.Thread(target=self.accept_clients, daemon=True),
            threading.Thread(target=self.udp_loop, daemon=True),
        ]
        self.log(f"[server] ip {self.ip_address}")
        self.log(f"[tcp] listening on {self.tcp_address}")
        self.log(f"[udp] listening on {self.udp_address}")
        for thread in self.threads:
            thread.start()
        ServerUI(tk.Tk(), self).run()

    def log(self, message):
        self.log_queue.put(message)

    def room_codes(self):
        with self.lock:
            return sorted({host.room_code for host in self.hosts})

    def room_details(self, room_code):
        with self.lock:
            hosts = [host for host in self.hosts
                     if host.room_code == room_code]
            clients = [client for client in self.clients
                       if client.room_code == room_code]
            host = hosts[0] if hosts else None
            return {
                'host': {
                    'ip': host.ip,
                    'allow_remote_control': host.allow_remote_control,
                    'sharing_screen': host.sharing_screen,
                } if host is not None else None,
                'clients': tuple((client.ip,
                                  'host' if isinstance(client, HostClient)
                                  else 'agent') for client in clients),
            }

    def room_users(self, room_code):
        with self.lock:
            return [client.ip for client in self.clients
                    if client.room_code == room_code]

    def update_room_users(self, room_code):
        users = self.room_users(room_code)
        with self.lock:
            hosts = [host for host in self.hosts
                     if host.room_code == room_code]
        for host in hosts:
            host.users = users
            try:
                host.send_json({'type': 'room_users', 'users': users})
            except OSError:
                pass

    def forward_input(self, room_code, payload):
        with self.lock:
            hosts = [host for host in self.hosts
                     if host.room_code == room_code]
        self.log(f"[input] {room_code} -> {len(hosts)} host(s): {payload}")
        for host in hosts:
            try:
                host.send_json({'type': 'input', 'input': payload})
            except OSError:
                pass

    def shutdown(self):
        if not self.running.is_set():
            return
        self.running.clear()
        with self.lock:
            clients = list(self.clients)
            self.clients.clear()
            self.hosts.clear()
            self.agents.clear()
        for client in clients:
            client.close()
        self.tcp_socket.close()
        self.udp_socket.socket.close()
        self.log('[server] shut down')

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
                checked_code = message.get('room_code')
                with self.lock:
                    taken = any(host.room_code == checked_code
                                for host in self.hosts)
                client_socket.sendall(packets.encode_json(json.dumps({
                    'type': 'code_taken' if taken else 'code_available'})))
                self.log(f"[tcp] {addr[0]} checked {checked_code}: "
                         f"{'taken' if taken else 'available'}")
                return
            if message.get('type') == 'host':
                room_code = message.get('room_code')
                with self.lock:
                    taken = any(host.room_code == room_code
                                for host in self.hosts)
                if taken:
                    client_socket.sendall(packets.encode_json(json.dumps({
                        'type': 'error', 'code': 'ERR_CODE_EXISTS'})))
                    self.log(f"[tcp] {addr[0]} rejected: ERR_CODE_EXISTS")
                    return
                client = HostClient(addr[0], room_code,
                                    tcp_socket=client_socket)
                with self.lock:
                    self.hosts.append(client)
                client.send_json({'type': 'join_ok', 'room_code': room_code})
            else:
                room_code = message.get('room_code')
                with self.lock:
                    found = any(host.room_code == room_code
                                for host in self.hosts)
                if not found:
                    client_socket.sendall(packets.encode_json(json.dumps({
                        'type': 'error', 'code': 'ERR_ROOM_NOT_FOUND'})))
                    self.log(f"[tcp] {addr[0]} rejected: ERR_ROOM_NOT_FOUND")
                    return
                client = AgentClient(addr[0], room_code,
                                     tcp_socket=client_socket)
                with self.lock:
                    self.agents.append(client)
                client.send_json({'type': 'join_ok', 'room_code': room_code})
            with self.lock:
                self.clients.append(client)
            room_code = client.room_code
            self.log(f"[{message.get('type')}] {client.ip} registered "
                     f"({room_code})")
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
                self.log(f"[tcp] {client.ip} -> {update}")
        except (ConnectionResetError, ConnectionError, OSError,
                json.JSONDecodeError) as exc:
            self.log(f"[tcp] {addr} disconnected: {exc}")
        finally:
            with self.lock:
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
                with self.lock:
                    room_code = next((host.room_code for host in self.hosts
                                      if host.ip == src[0]), None)
                    targets = list({agent.ip for agent in self.agents
                                    if agent.room_code == room_code})
                for ip in targets:
                    self.udp_socket.send(data, (ip, AGENT_UDP_PORT))
                self.log(f"[udp] {src[0]}:{src[1]} -> room {room_code} "
                         f"agents {len(targets)} ({len(data)}B)")
            except socket.timeout:
                continue
            except OSError:
                break


def main():
    Server().start()


if __name__ == "__main__":
    main()

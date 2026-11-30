import json
import socket
from queue import Queue, Full, Empty

import networking.packets as packets
import user_interface.screen_capture as screen_capture

SERVER_HOST = '192.168.1.150'
SERVER_TCP_PORT = 7012
UDP_HOST = SERVER_HOST
UDP_PORT = 7013
AGENT_UDP_PORT = UDP_PORT + 1
UDP_CHUNK_SIZE = 4096
FRAME_SIZE = (720, 500)
TARGET_FPS = 30
FRAME_DELAY = 1 / TARGET_FPS


def get_local_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(('8.8.8.8', 80))
            return sock.getsockname()[0]
    except OSError:
        try:
            return socket.gethostbyname(socket.gethostname())
        except OSError:
            return SERVER_HOST


class JoinError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


class Client:
    def __init__(self, ip, tcp_socket=None, udp_socket=None):
        self.ip = ip
        self.tcp_socket = tcp_socket
        self.udp_socket = udp_socket

    def send_json(self, message):
        if self.tcp_socket is not None:
            self.tcp_socket.sendall(packets.encode_json(json.dumps(message)))

    def close(self):
        for sock in (self.tcp_socket, self.udp_socket):
            if sock is None:
                continue
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            sock.close()


class HostClient(Client):
    def __init__(self, ip, room_code=None, tcp_socket=None, udp_socket=None,
                 allow_remote_control=False, sharing_screen=True, users=None):
        super().__init__(ip, tcp_socket, udp_socket)
        self.room_code = room_code
        self.allow_remote_control = allow_remote_control
        self.sharing_screen = sharing_screen
        self.users = list(users) if users is not None else []


class AgentClient(Client):
    def __init__(self, ip, room_code=None, tcp_socket=None, udp_socket=None):
        super().__init__(ip, tcp_socket, udp_socket)
        self.room_code = room_code


def connect_to_server(role, client_class, room_code, use_udp=False):
    tcp_socket = socket.create_connection((SERVER_HOST, SERVER_TCP_PORT), timeout=2)
    tcp_socket.settimeout(None)
    udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM) if use_udp else None
    client = client_class(get_local_ip(), room_code=room_code,
                          tcp_socket=tcp_socket, udp_socket=udp_socket)
    client.send_json({'type': role, 'room_code': room_code})
    return client

def receive_json(sock):
    return json.loads(packets.recieve_packet(sock).decode())

def check_room_code(room_code):
    sock = socket.create_connection((SERVER_HOST, SERVER_TCP_PORT), timeout=2)
    try:
        sock.sendall(packets.encode_json(json.dumps({
            'type': 'check_code', 'room_code': room_code})))
        return receive_json(sock).get('type') == 'code_available'
    finally:
        sock.close()

def put_newest(q, item):
    try:
        q.put_nowait(item)
    except Full:
        try:
            q.get_nowait()
        except Empty:
            pass
        q.put_nowait(item)

def collect_udp(received_packets):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(('', AGENT_UDP_PORT))
    while True:
        data, addr = sock.recvfrom(UDP_CHUNK_SIZE)
        received_packets.put(data)

def reassemble_frames(received_packets, complete_frames):
    datagrams = {}
    while True:
        datagram = received_packets.get()
        if len(datagram) < screen_capture.FRAME_HEADER.size:
            continue
        frame_id, _, _ = screen_capture.read_header(datagram)
        datagrams.setdefault(frame_id, []).append(datagram)

        if len(datagrams) > 60:
            del datagrams[min(datagrams)]

        frame = screen_capture.join_frame(datagrams[frame_id], frame_id)
        if frame is not None:
            frame.load()
            put_newest(complete_frames, frame)
            del datagrams[frame_id]

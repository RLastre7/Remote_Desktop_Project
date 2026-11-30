import json
import secrets
import socket
import string
import threading
import time
import tkinter as tk
from queue import Queue, Empty
import user_interface.video_player as video_player
import user_interface.theme as theme
import user_interface.screen_capture as screen_capture
import user_interface.input_executor as input_executor
from networking import client
from networking.client import HostClient, JoinError

SERVER_HOST = client.SERVER_HOST
SERVER_TCP_PORT = client.SERVER_TCP_PORT
UDP_HOST = client.UDP_HOST
UDP_PORT = client.UDP_PORT
UDP_CHUNK_SIZE = client.UDP_CHUNK_SIZE
FRAME_SIZE = client.FRAME_SIZE
TARGET_FPS = client.TARGET_FPS
FRAME_DELAY = client.FRAME_DELAY
ROOM_CODE_LENGTH = 4

preview_frames = Queue(maxsize=1)
input_log_queue = Queue()
sharing_enabled = threading.Event()
remote_control_enabled = False
share_status_label = None
users_label = None
input_log_text = None
room_users = []
host = None
host_resolution = FRAME_SIZE
preview_size = FRAME_SIZE
translated_inputs = []
last_input = None

def generate_room_code(length=ROOM_CODE_LENGTH):
    alphabet = string.ascii_uppercase + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))

def send_udp(frame_chunks):
    sock = host.udp_socket if host is not None else None
    own_socket = sock is None
    if own_socket:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        for chunk in frame_chunks:
            sock.sendto(chunk, (UDP_HOST, UDP_PORT))
    except OSError as exc:
        print(f"[udp] error: {exc}")
    finally:
        if own_socket:
            sock.close()

def show_room_code(code_box, code):
    theme.label(code_box, 'ROOM CODE', size=8, weight='bold',
                color=theme.MUTED).pack()
    theme.label(code_box, code, size=16, weight='bold',
                color=theme.ACCENT).pack()

def set_room_users(users):
    global room_users
    room_users = list(users)
    if host is not None:
        host.users = room_users
    if users_label is not None:
        users_label.configure(text='\n'.join(room_users) if room_users else 'None')

def translate_input(raw):
    translated = dict(raw)
    if raw.get('type') == 'click':
        x, y = raw.get('data', (0, 0))
        source_size = raw.get('preview_size') or preview_size
        translated['data'] = (
            max(0, min(host_resolution[0] - 1,
                       round(x / source_size[0] * host_resolution[0]))),
            max(0, min(host_resolution[1] - 1,
                       round(y / source_size[1] * host_resolution[1]))))
    return translated

def log_input(message):
    input_log_queue.put(f"[{time.strftime('%H:%M:%S')}] {message}\n")


def poll_input_log(root):
    while True:
        try:
            message = input_log_queue.get_nowait()
        except Empty:
            break
        if input_log_text is None:
            continue
        input_log_text.configure(state='normal')
        input_log_text.insert(tk.END, message)
        if int(input_log_text.index('end-1c').split('.')[0]) > 200:
            input_log_text.delete('1.0', '2.0')
        input_log_text.see(tk.END)
        input_log_text.configure(state='disabled')
    root.after(100, lambda: poll_input_log(root))


def handle_input(raw):
    global last_input
    translated = translate_input(raw)
    last_input = translated
    translated_inputs.append(translated)
    print(f"[input] received {translated}")
    log_input(f"received {translated}")
    if not remote_control_enabled:
        print('[input] ignored: remote control is disabled')
        log_input('ignored: remote control is disabled')
        return
    input_executor.execute(translated)
    log_input(f"executed {translated}")

def listen_to_server():
    while host is not None:
        try:
            message = client.receive_json(host.tcp_socket)
        except socket.timeout:
            continue
        except (OSError, ConnectionError, json.JSONDecodeError):
            break
        if message.get('type') == 'room_users':
            set_room_users(message.get('users', []))
        elif message.get('type') == 'input':
            handle_input(message.get('input', {}))

def fit_size(source, available):
    scale = min(available[0] / source[0], available[1] / source[1])
    return (max(1, int(source[0] * scale)), max(1, int(source[1] * scale)))

def add_preview(content, title, img_queue, show_share_status=False,
                show_fps=False, show_users=False, show_input_log=False):
    global share_status_label, users_label, input_log_text, preview_size
    fps_label = None
    if show_users:
        users_card = theme.card(content, padx=12, pady=10)
        users_card.place(x=12, rely=0.5, anchor='w')
        theme.label(users_card, 'USERS IN ROOM', size=10, weight='bold',
                    color=theme.MUTED).pack(anchor='w', pady=(0, 8))
        users_label = theme.label(users_card, 'None', size=11)
        users_label.pack(anchor='w')
        set_room_users(room_users)

    if show_input_log:
        log_card = theme.card(content, padx=12, pady=10)
        log_card.place(relx=1.0, rely=0.5, anchor='e', x=-12)
        theme.label(log_card, 'INPUT LOG', size=10, weight='bold',
                    color=theme.MUTED).pack(anchor='w', pady=(0, 8))
        log_frame = theme.frame(log_card)
        log_frame.pack(fill=tk.BOTH, expand=True)
        input_log_text = theme.text(log_frame, state='disabled', width=26,
                                    height=16)
        scrollbar = tk.Scrollbar(log_frame, command=input_log_text.yview)
        input_log_text.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        input_log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        content.after(100, lambda: poll_input_log(content))

    preview_card = theme.card(content, padx=12, pady=10)
    preview_card.place(relx=0.5, rely=0.5, anchor='center')

    title_row = theme.frame(preview_card)
    title_row.pack(fill=tk.X, pady=(0, 8))
    theme.label(title_row, title, size=10, weight='bold',
                color=theme.MUTED).pack(side=tk.LEFT)
    if show_fps:
        fps_label = theme.label(title_row, '0 FPS', size=10, weight='bold')
        fps_label.pack(side=tk.LEFT, padx=(8, 0))
    if show_share_status:
        share_status_label = theme.label(title_row, '', size=10, weight='bold')
        share_status_label.pack(side=tk.LEFT, padx=(8, 0))
        update_share_status()

    content.update_idletasks()
    width, height = content.winfo_width(), content.winfo_height()
    side_margin = (240 if show_users else 0) + (260 if show_input_log else 0)
    available_width = max(200, width - 24 - side_margin)
    display_size = (fit_size(FRAME_SIZE, (available_width, height - 48))
                    if width > 1 and height > 1 else FRAME_SIZE)
    preview_size = display_size

    area = theme.frame(preview_card, bg=theme.PREVIEW_BG,
                       width=display_size[0], height=display_size[1])
    area.pack()
    area.pack_propagate(False)
    return video_player.VideoPlayer(area, img_queue, max_size=display_size,
                                    fps_label=fps_label)

def stream_screen():
    frame_stream = screen_capture.capture_frame(size=FRAME_SIZE)
    for frame_number, frame in enumerate(frame_stream):
        sharing_enabled.wait()
        client.put_newest(preview_frames, frame)
        chunks = screen_capture.split_frame(frame, UDP_CHUNK_SIZE, frame_number)
        send_udp(chunks)
        time.sleep(FRAME_DELAY)

def connect_to_server(code):
    connection = client.connect_to_server('host', HostClient, code, use_udp=True)
    response = client.receive_json(connection.tcp_socket)
    if response.get('type') == 'error':
        error_code = response.get('code', 'ERR_JOIN')
        connection.close()
        raise JoinError(error_code)
    return connection

def start_host():
    global host, host_resolution
    try:
        size = screen_capture.get_screen_size()
        host_resolution = size if isinstance(size, tuple) else FRAME_SIZE
    except (OSError, AttributeError, TypeError):
        host_resolution = FRAME_SIZE
    for _ in range(10):
        code = generate_room_code()
        try:
            if not client.check_room_code(code):
                continue
        except OSError:
            pass
        try:
            host = connect_to_server(code)
            break
        except JoinError as exc:
            if exc.code == 'ERR_CODE_EXISTS':
                continue
            print(f"[tcp] could not host room: {exc.code}")
            host = None
            break
        except OSError as exc:
            print(f"[tcp] could not connect to server: {exc}")
            host = None
            break
    else:
        print('[tcp] could not find a unique room code')
        code = generate_room_code()
        host = None
    sharing_enabled.set()
    if host is not None:
        host.sharing_screen = True
        threading.Thread(target=listen_to_server, daemon=True).start()
    threading.Thread(target=stream_screen, daemon=True).start()
    return code

def update_share_status():
    if share_status_label is None:
        return
    active = sharing_enabled.is_set()
    share_status_label.configure(
        text='Sharing' if active else 'Not sharing',
        fg=theme.ACCENT if active else theme.MUTED)

def set_sharing(enabled, button):
    if enabled:
        sharing_enabled.set()
        bg, hover = theme.ACCENT, theme.ACCENT_HOVER
    else:
        sharing_enabled.clear()
        bg, hover = theme.SURFACE_ALT, theme.SURFACE_HOVER
    button.configure(bg=bg, activebackground=hover)
    update_share_status()
    if host is not None:
        host.sharing_screen = enabled
        try:
            host.send_json({'type': 'host_update', 'sharing_screen': enabled})
        except OSError as exc:
            print(f"[tcp] could not update server: {exc}")

def toggle_share(button):
    set_sharing(not sharing_enabled.is_set(), button)

def set_remote_control(enabled, button):
    global remote_control_enabled
    remote_control_enabled = enabled
    print(f"[control] remote control {'enabled' if enabled else 'disabled'}")
    if enabled:
        button.configure(text='Allow Remote Control (ON)', bg=theme.ACCENT,
                         activebackground=theme.ACCENT_HOVER)
    else:
        button.configure(text='Allow Remote Control (OFF)',
                         bg=theme.SURFACE_ALT,
                         activebackground=theme.SURFACE_HOVER)
    if host is not None:
        host.allow_remote_control = enabled
        try:
            host.send_json({'type': 'host_update',
                            'allow_remote_control': enabled})
        except OSError as exc:
            print(f"[tcp] could not update server: {exc}")

def toggle_remote_control(button):
    set_remote_control(not remote_control_enabled, button)

def stop_hosting(root):
    if host is not None:
        host.close()
    root.destroy()

def show_host_controls(root, parent):
    share_button = theme.button(parent, 'Share Screen',
                                lambda: toggle_share(share_button),
                                width=24, pady=6, padx=12)
    set_sharing(True, share_button)
    control_button = theme.button(parent, 'Allow Remote Control (OFF)',
                                  lambda: toggle_remote_control(control_button),
                                  width=28, pady=6, padx=12)
    set_remote_control(False, control_button)
    stop_button = theme.button(parent, 'Stop Hosting',
                               lambda: stop_hosting(root),
                               primary=True, width=18, pady=6, padx=10)

    for column in range(3):
        parent.columnconfigure(column, weight=1)
    share_button.grid(row=0, column=0, sticky='ew', padx=(12, 6), pady=6)
    control_button.grid(row=0, column=1, sticky='ew', padx=6, pady=6)
    stop_button.grid(row=0, column=2, sticky='ew', padx=(6, 12), pady=6)

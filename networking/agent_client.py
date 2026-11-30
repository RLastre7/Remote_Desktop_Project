import threading
from queue import Queue

import user_interface.input_handler as input_handler
import user_interface.theme as theme
import networking.host_client as host_client
from networking import client
from networking.client import AgentClient, JoinError

received_packets = Queue()
complete_frames = Queue(maxsize=1)
agent = None
last_error = None

def connect_to_agent(code):
    connection = client.connect_to_server('agent', AgentClient, code)
    response = client.receive_json(connection.tcp_socket)
    if response.get('type') == 'error':
        error_code = response.get('code', 'ERR_JOIN')
        connection.close()
        raise JoinError(error_code)
    return connection

def send_input(event):
    if agent is None:
        print('[input] ignored: no active agent')
        return
    payload = event.to_dict()
    payload['preview_size'] = tuple(host_client.preview_size)
    try:
        agent.send_json({'type': 'input', 'input': payload})
        print(f"[input] sent {payload}")
    except OSError as exc:
        print(f"[tcp] could not send input: {exc}")

def start_agent(root, code):
    global agent, last_error
    last_error = None
    try:
        agent = connect_to_agent(code)
    except JoinError as exc:
        print(f"[tcp] could not join room: {exc.code}")
        agent = None
        last_error = exc.code
        return agent
    except OSError as exc:
        print(f"[tcp] could not join room: {exc}")
        agent = None
        error_number = getattr(exc, 'errno', None)
        last_error = f'ERR_CONNECT ({error_number})' if error_number else 'ERR_CONNECT'
        return agent
    threading.Thread(target=client.collect_udp,
                     args=(received_packets,), daemon=True).start()
    threading.Thread(target=client.reassemble_frames,
                     args=(received_packets, complete_frames), daemon=True).start()
    return agent

def bind_input(root):
    player = getattr(root, 'player', None)
    widget = getattr(player, 'label', None)
    root.input_handler = input_handler.InputHandler(root, widget=widget,
                                                    send=send_input)

def add_preview(content, title, img_queue):
    return host_client.add_preview(content, title, img_queue)


def leave_room(root):
    global agent
    if agent is not None:
        agent.close()
        agent = None
    root.destroy()

def show_agent_controls(root, parent):
    leave_button = theme.button(parent, 'Leave Room',
                                lambda: leave_room(root), primary=True,
                                width=18, pady=6, padx=10)
    for column in range(3):
        parent.columnconfigure(column, weight=1)
    leave_button.grid(row=0, column=0, columnspan=3, sticky='ew',
                      padx=12, pady=6)

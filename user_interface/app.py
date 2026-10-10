import socket
import threading
import user_interface.video_player as video_player
import user_interface.screen_capture as screen_capture 
import numpy as np
import tkinter as tk
from PIL import ImageTk
import user_interface.input_handler as input_handler
from queue import Queue, Full, Empty

UDP_HOST = '127.0.0.1'
UDP_PORT = 7013

received_packets = Queue()
complete_frames = Queue(maxsize=1)

def put_newest(q, item):
    try:
        q.put_nowait(item)
    except Full:
        try:
            q.get_nowait()
        except Empty:
            pass
        q.put_nowait(item)

def collect_udp():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((UDP_HOST, UDP_PORT))
    while True:
        data, addr = sock.recvfrom(4096)
        received_packets.put(data)

def reassemble_frames():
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

if __name__ == '__main__':
    threading.Thread(target=collect_udp, daemon=True).start()
    threading.Thread(target=reassemble_frames, daemon=True).start()

    root = tk.Tk()
    root.geometry("960x720")
    player = video_player.VideoPlayer(root,complete_frames)
    input_handler = input_handler.InputHandler(root)
    root.mainloop()

    
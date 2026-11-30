import tkinter as tk
from PIL import Image, ImageTk
from collections import deque
from queue import Queue, Empty
import time

class VideoPlayer:
    def __init__(self, root, img_queue: Queue, width=720, height=500, target_fps=30,
                 max_size=None, fps_label=None):
        self.img_queue:Queue = img_queue
        self.root = root
        self.width = width
        self.height = height
        self.max_size = max_size
        self.target_fps = target_fps
        self.frame_delay = int(1000 / target_fps)
        self.fps_label = fps_label
        self.fps = 0.0
        self.frame_times = deque(maxlen=30)

        self.label = tk.Label(root)
        self.label.pack()

        self.play_video()

    def get_next_frame(self):
        try:
            return self.img_queue.get_nowait()
        except Empty:
            return None

    def play_video(self):
        frame = self.get_next_frame()
        if frame is not None:
            now = time.time()
            if self.frame_times and now - self.frame_times[-1] > 1:
                self.frame_times.clear()
            self.frame_times.append(now)
            if len(self.frame_times) > 1:
                span = self.frame_times[-1] - self.frame_times[0]
                if span > 0:
                    self.fps = (len(self.frame_times) - 1) / span
                    if self.fps_label is not None:
                        self.fps_label.configure(text=f'{self.fps:.0f} FPS')
            if self.max_size is not None:
                scale = min(self.max_size[0] / frame.width,
                            self.max_size[1] / frame.height)
                size = (max(1, int(frame.width * scale)),
                        max(1, int(frame.height * scale)))
                if size != frame.size:
                    frame = frame.resize(size, Image.Resampling.LANCZOS)
            # Convert PIL Image -> Tkinter-compatible image
            photo = ImageTk.PhotoImage(frame)

            # Display it
            self.label.configure(image=photo)

            # Keep a reference so Python doesn't garbage-collect it
            self.label.image = photo

        # Display next frame at target FPS
        self.root.after(self.frame_delay, self.play_video)
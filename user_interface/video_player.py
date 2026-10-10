import tkinter as tk
from PIL import ImageTk
from queue import Queue, Empty

class VideoPlayer:
    def __init__(self, root, img_queue: Queue, width=720, height=500, target_fps=30):
        self.img_queue:Queue = img_queue
        self.root = root
        self.width = width
        self.height = height
        self.target_fps = target_fps
        self.frame_delay = int(1000 / target_fps)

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
            frame = frame.resize((self.width, self.height))

            # Convert PIL Image -> Tkinter-compatible image
            photo = ImageTk.PhotoImage(frame)

            # Display it
            self.label.configure(image=photo)

            # Keep a reference so Python doesn't garbage-collect it
            self.label.image = photo

        # Display next frame at target FPS
        self.root.after(self.frame_delay, self.play_video)
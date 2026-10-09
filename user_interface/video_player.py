import user_interface.screen_capture as screen_capture
import tkinter as tk
from PIL import ImageTk

class VideoPlayer:
    def __init__(self, root, img_stream, width=720, height=500, target_fps=30):
        self.img_stream = img_stream
        self.root = root
        self.width = width
        self.height = height
        self.target_fps = target_fps
        self.frame_delay = int(1000 / target_fps)

        self.label = tk.Label(root)
        self.label.pack()

        self.play_video()

    def get_next_frame(self):
        return next(self.img_stream)
        
    def play_video(self):
        frame = self.get_next_frame()
        frame = frame.resize((self.width, self.height))

        # Convert PIL Image -> Tkinter-compatible image
        photo = ImageTk.PhotoImage(frame)

        # Display it
        self.label.configure(image=photo)

        # Keep a reference so Python doesn't garbage-collect it
        self.label.image = photo

        # Display next frame at target FPS
        self.root.after(self.frame_delay, self.play_video)
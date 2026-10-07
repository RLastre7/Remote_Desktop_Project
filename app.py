import video_player
import screen_capture 
import numpy as np
import tkinter as tk
from PIL import ImageTk

if __name__ == '__main__':
    root = tk.Tk()
    root.geometry("960x720")
    player = video_player.VideoPlayer(root,screen_capture.capture_frame(True))
    root.mainloop()
    
import user_interface.video_player as video_player
import user_interface.screen_capture as screen_capture 
import numpy as np
import tkinter as tk
from PIL import ImageTk
import user_interface.input_handler as input_handler

if __name__ == '__main__':
    root = tk.Tk()
    root.geometry("960x720")
    player = video_player.VideoPlayer(root,screen_capture.capture_frame(True))
    input_handler = input_handler.InputHandler(root)
    root.mainloop()

    
import mss
import time

def capture_frame(capturing:bool):
    with mss.mss() as sct:
        monitor = sct.monitors[1]
        while capturing:
            yield sct.grab(monitor)


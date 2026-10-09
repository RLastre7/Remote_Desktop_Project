import mss
from PIL import Image

def capture_frame(capturing:bool):
    with mss.MSS() as sct:
        monitor = sct.monitors[1]
        while capturing:
            img = sct.grab(monitor)
            yield Image.frombytes("RGB", img.size, img.rgb)

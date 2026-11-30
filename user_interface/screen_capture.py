import io
import struct

import mss
from PIL import Image

FRAME_HEADER = struct.Struct("!IHH")

def get_screen_size():
    with mss.MSS() as sct:
        monitor = sct.monitors[1]
        return monitor['width'], monitor['height']

def capture_frame(capturing:bool = True, size:tuple[int, int] | None = None):
    with mss.MSS() as sct:
        monitor = sct.monitors[1]
        while capturing:
            img = sct.grab(monitor)
            frame = Image.frombytes("RGB", img.size, img.rgb)
            if size is not None:
                frame = frame.resize(size, Image.Resampling.BILINEAR)
            yield frame

def split_frame(frame:Image.Image, max_size:int, frame_number:int) -> list[bytes]:
    buffer = io.BytesIO()
    frame.save(buffer, format="JPEG", quality=70)
    data = buffer.getvalue()

    payload_size = max_size - FRAME_HEADER.size
    if payload_size <= 0:
        raise ValueError("max_size must be larger than the chunk header")

    chunks = []
    for i in range(0,len(data), payload_size):
        chunks.append(data[i:i + payload_size])
        
    packets = []
    total = len(chunks)
    for index, chunk in enumerate(chunks):
        header = FRAME_HEADER.pack(frame_number, index, total)
        packets.append(header + chunk)
    return packets

def read_header(datagram:bytes) -> tuple[int, int, int]:
    return FRAME_HEADER.unpack(datagram[:FRAME_HEADER.size])

def join_frame(datagrams,frame_number:int) -> Image.Image | None:
    chunks = {}
    total = None
    for datagram in datagrams:
        if len(datagram) < FRAME_HEADER.size:
            continue
        frame_id, index, count = read_header(datagram)
        if frame_id != frame_number:
            continue
        chunks[index] = datagram[FRAME_HEADER.size:]
        total = count

    if total is None or len(chunks) != total:
        return None

    payload = b"".join(chunks[i] for i in range(total))
    return Image.open(io.BytesIO(payload))

def newest_complete_frame(datagrams) -> Image.Image | None:
    frames = {}
    for datagram in datagrams:
        if len(datagram) < FRAME_HEADER.size:
            continue
        frame_id, _, _ = read_header(datagram)
        frames[frame_id] = frame_id

    for frame_id in sorted(frames, reverse=True):
        frame = join_frame(datagrams, frame_id)
        if frame is not None:
            return frame
    return None

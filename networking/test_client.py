import io
import json
import os
import socket
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import networking.packets as packets

HOST = "127.0.0.1"
TCP_PORT = 7012
UDP_PORT = 7013
UDP_CHUNK_SIZE = 4096


def build_test_packets():
    return [
        {"type": "hello", "client": "test_client", "version": 1},
        {"type": "input", "event": "mousemove", "x": 640, "y": 360},
        {"type": "input", "event": "key", "key": "A", "down": True},
        {"type": "input", "event": "key", "key": "A", "down": False},
        {"type": "ping", "seq": 1},
    ]


def capture_screenshot_bytes(quality=70):
    try:
        import mss
        from PIL import Image

        with mss.mss() as sct:
            monitor = sct.monitors[1]
            shot = sct.grab(monitor)
            image = Image.frombytes("RGB", shot.size, shot.rgb)
            size = image.size

        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=quality)
        return buffer.getvalue(), size
    except Exception as exc:
        print(f"[warn] live capture failed ({exc}); using synthetic frame")
        return os.urandom(300 * 1024), (1920, 1080)


def send_tcp(test_packets):
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.connect((HOST, TCP_PORT))
            print(f"[tcp] connected to {HOST}:{TCP_PORT}")
            for packet in test_packets:
                packet.setdefault("timestamp", time.time())
                wire = packets.encode_json(json.dumps(packet))
                sock.sendall(wire)
                print(f"[tcp] sent {len(wire)}B -> {packet}")
                time.sleep(0.05)
            print("[tcp] done")
    except ConnectionRefusedError:
        print(f"[tcp] connection refused - is the server running on {HOST}:{TCP_PORT}?")


def send_udp(test_packets, frame_bytes):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        for packet in test_packets:
            packet.setdefault("timestamp", time.time())
            wire = packets.encode_json(json.dumps(packet))
            sock.sendto(wire, (HOST, UDP_PORT))
            print(f"[udp] sent {len(wire)}B -> {packet}")
            time.sleep(0.05)

        total = len(frame_bytes)
        chunks = [frame_bytes[i:i + UDP_CHUNK_SIZE] for i in range(0, total, UDP_CHUNK_SIZE)]
        meta = {
            "type": "frame_meta",
            "frame_id": 1,
            "encoding": "jpeg",
            "size": total,
            "chunks": len(chunks),
            "timestamp": time.time(),
        }
        sock.sendto(packets.encode_json(json.dumps(meta)), (HOST, UDP_PORT))
        print(f"[udp] sent frame_meta: {total}B in {len(chunks)} chunks")

        for index, chunk in enumerate(chunks):
            if len(chunk) > 65507:
                print(f"[warn] chunk {index} exceeds max UDP datagram, it will fail")
            sock.sendto(chunk, (HOST, UDP_PORT))
            time.sleep(0.005)

        print(f"[udp] sent screenshot frame ({total}B)")
    except OSError as exc:
        print(f"[udp] error: {exc}")
    finally:
        sock.close()


def main():
    test_packets = build_test_packets()
    send_tcp(test_packets)

    frame_bytes, frame_size = capture_screenshot_bytes()
    print(f"[frame] {frame_size[0]}x{frame_size[1]} screenshot -> {len(frame_bytes)}B jpeg")

    send_udp(test_packets, frame_bytes)


if __name__ == "__main__":
    main()

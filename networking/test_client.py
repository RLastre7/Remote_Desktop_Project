import socket
import time
import networking.packets as packets
import user_interface.screen_capture as screen_capture

HOST = "127.0.0.1"
TCP_PORT = 7012
UDP_PORT = 7013
UDP_CHUNK_SIZE = 4096
FRAME_SIZE = (720, 500)
TARGET_FPS = 30
FRAME_DELAY = 1 / TARGET_FPS

def send_udp(frame_chunks):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        for chunk in frame_chunks:
            sock.sendto(chunk, (HOST, UDP_PORT))
    except OSError as exc:
        print(f"[udp] error: {exc}")
    finally:
        sock.close()


def main():
    frame_stream = screen_capture.capture_frame(size=FRAME_SIZE)
    for frame_number, frame in enumerate(frame_stream):
        chunks = screen_capture.split_frame(frame,UDP_CHUNK_SIZE,frame_number)
        send_udp(chunks)
        time.sleep(FRAME_DELAY)


if __name__ == "__main__":
    main()

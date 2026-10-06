import screen_capture
import numpy as np
import time
import cv2

if __name__ == '__main__':
    window_name = "Name"
    new_size = (720,500)
    frame_stream = screen_capture.capture_frame(True)
    for frame in frame_stream:
        np_frame = cv2.resize(np.array(frame),(0,0),fx=0.5,fy=0.5)
        cv2.imshow(window_name,np_frame)

        if cv2.waitKey(1) & 0xFF == 27:   # ESC to quit
            break
        if cv2.getWindowProperty(window_name, cv2.WND_PROP_VISIBLE) < 1:
            frame_stream.close()
            break
    cv2.destroyAllWindows()        
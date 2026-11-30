import ctypes
import sys

if sys.platform == 'win32':
    user32 = ctypes.windll.user32
else:
    user32 = None

MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_WHEEL = 0x0800
KEYEVENTF_KEYUP = 0x0002

KEY_MAP = {
    'return': 0x0D,
    'enter': 0x0D,
    'tab': 0x09,
    'space': 0x20,
    'backspace': 0x08,
    'escape': 0x1B,
    'esc': 0x1B,
    'shift': 0x10,
    'control': 0x11,
    'alt': 0x12,
    'caps_lock': 0x14,
    'num_lock': 0x90,
    'scroll_lock': 0x91,
    'up': 0x26,
    'down': 0x28,
    'left': 0x25,
    'right': 0x27,
    'home': 0x24,
    'end': 0x23,
    'prior': 0x21,
    'next': 0x22,
    'insert': 0x2D,
    'delete': 0x2E,
    'f1': 0x70,
    'f2': 0x71,
    'f3': 0x72,
    'f4': 0x73,
    'f5': 0x74,
    'f6': 0x75,
    'f7': 0x76,
    'f8': 0x77,
    'f9': 0x78,
    'f10': 0x79,
    'f11': 0x7A,
    'f12': 0x7B,
}


def virtual_key(keysym):
    if not keysym:
        return None
    text = str(keysym)
    if len(text) == 1:
        if user32 is None:
            return None
        result = user32.VkKeyScanW(ord(text.upper()))
        if result == -1:
            return None
        return int(result) & 0xFF
    return KEY_MAP.get(text.lower())


def execute(event):
    if user32 is None:
        print('[input] execution unavailable on this platform')
        return
    if not isinstance(event, dict):
        return
    event_type = event.get('type')
    data = event.get('data')
    if event_type == 'click':
        try:
            x, y = data
            x, y = int(x), int(y)
        except (TypeError, ValueError):
            return
        user32.SetCursorPos(x, y)
        user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
        user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
        print(f'[input] executed click at ({x}, {y})')
    elif event_type == 'scroll':
        try:
            amount = int(data)
        except (TypeError, ValueError):
            return
        user32.mouse_event(MOUSEEVENTF_WHEEL, 0, 0, amount, 0)
        print(f'[input] executed scroll {amount}')
    elif event_type == 'key_press':
        key = virtual_key(data)
        if key is None:
            return
        user32.keybd_event(key, 0, 0, 0)
        user32.keybd_event(key, 0, KEYEVENTF_KEYUP, 0)
        print(f'[input] executed key 0x{key:02X}')

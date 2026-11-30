# Data Comm Project

A small LAN remote-desktop demo built with Python and Tkinter. A **host** shares its screen through a central server; a **viewer** watches the stream and can send mouse, keyboard, and scroll input back when the host enables remote control.

## How it works

```
Host screen capture -> server -> viewer preview
Viewer input        -> server -> host input execution
```

- Video uses UDP: the host captures frames with `mss`, compresses them as JPEG, splits them into chunks, and the server forwards them to viewers in the same room. The viewer reassembles chunks and displays them.
- Control uses TCP with length-prefixed JSON messages. The server tracks rooms, relays input, updates user lists, and powers the monitor UI.
- The host has a local preview, FPS display, room user list, share and control toggles, and an input log.
- The viewer has a remote preview and a Leave Room button.
- Click coordinates are scaled from the viewer's preview size to the host's screen resolution.

Default ports: TCP `7012`, server UDP `7013`, viewer UDP `7014`.

## Running it

Install dependencies:

```sh
pip install -r requirements.txt
```

Start each process from the project root:

1. Start the server: `python server.py`
2. Start the host: `python app.py`, then choose **Host a room**
3. Start a viewer: `python app.py`, then choose **Join a room** and enter the code

`python client.py` is an alias for `python app.py`.

The server binds to the machine's detected LAN IP and shows that address in its monitor UI. Client addresses are currently set by `SERVER_HOST` in `networking/client.py`; change that value if the server is not running at `192.168.1.131`.

## Project layout

- `app.py`, `server.py`, `client.py` - launchers
- `networking/` - server, client helpers, packet framing, TCP/UDP forwarding
- `user_interface/` - Tk UI, screen capture, video playback, and input handling
- `docs/SECURITY_PLAN.md` - brief security roadmap

## Current limitations

- Remote input execution is Windows-only because it uses Win32 `ctypes` calls.
- Rooms and codes are for a trusted LAN demo; there is no TLS, authentication, or consent flow yet.
- Input support covers left click, key presses, and scroll; drag, right/middle click, and modifier-aware keys are not implemented.
- Multiple viewers on the same machine can conflict on the viewer UDP port.
- Server shutdown closes the server; clients simply see the connection drop.

This project is intended only for machines and networks you are authorized to use.

## Security notes

Current traffic is unencrypted. See [docs/SECURITY_PLAN.md](docs/SECURITY_PLAN.md) for a short outline of planned TLS, room-code authentication, consent controls, and safer session handling.

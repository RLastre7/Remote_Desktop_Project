# Data Comm Project

Remote-desktop style screen sharing over TCP (control/input) and UDP (video/streaming),
built in Python.

## Architecture

- **Agent** — the machine being streamed/controlled. Captures the screen and sends it as
  MJPEG chunks over UDP; receives and applies input events over TCP.
- **Viewer / Controller** — receives the video over UDP, reassembles frames, displays
  them in Tk, and sends mouse/keyboard input back over TCP.

Video: Agent -> Viewer (UDP). Input: Viewer -> Agent (TCP).

## Project layout

```
networking/            packet framing, UDP reassembly, TCP input channel
user_interface/        screen capture, video player (Tk), input handler
docs/SECURITY_PLAN.md  security roadmap (not yet implemented)
```

## Status / roadmap

- [x] TCP framing + UDP datagram skeleton
- [x] Screen capture and Tk video player (local)
- [ ] Frame streaming: Agent captures -> JPEG -> UDP chunks -> Server reassembly -> Viewer
  - [ ] Chunk header (`frame_id`, `chunk_index`, `chunk_total`) per datagram
  - [ ] Drop incomplete/stale frames, keep the newest complete one
  - [ ] Make UDP buffer size 65535 (currently 4096 -> truncates datagrams)
- [ ] Input pipeline: Viewer captures input ->
  - [ ] Full event set (mousemove, down/up, scroll, keydown/up)
  - [ ] Coordinate mapping viewer-window -> Agent-resolution
  - [ ] Apply events on the Agent (e.g. `pynput` executor)
- [ ] Remote control actually controlling the desktop
- [ ] In-app safety & consent (ships with input control, not deferred)
  - [ ] Visible streaming indicator (non-hideable by the controller)
  - [ ] Explicit consent prompt before video/control
  - [ ] Revoke / kill-switch (button + global hotkey); invalidate code on revoke
  - [ ] View-only vs full-control permission modes (view-only default)
  - [ ] Idle/max-duration timeout and single-controller enforcement
  - [ ] Local session log (start/end, source, mode changes)
- [ ] Security (see [docs/SECURITY_PLAN.md](docs/SECURITY_PLAN.md)) — not yet implemented
  - [ ] TLS control channel + certificate pinning
  - [ ] Runtime join-code auth with rate limiting/expiry
  - [ ] Secrets management (private key gitignored, nothing hardcoded)
  - [ ] UDP video transport encryption or documented limitation
- [ ] Cloud relay (optional) so both peers dial out — no port forwarding

**Authorized-use notice:** this is a consent-based remote-desktop tool. It is intended
only to control machines you own or have explicit permission to access.
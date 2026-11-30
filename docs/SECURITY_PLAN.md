# Security Plan

The current build is a LAN/demo prototype. TCP control traffic and UDP video are plaintext, and the room code only matches clients to a session; it is not authentication. This is not suitable for use outside a trusted network.

Planned improvements:

- Add TLS to the TCP control channel, with certificate or fingerprint pinning so clients verify the server.
- Strengthen room codes with constant-time verification, expiry, and basic rate limiting.
- Treat UDP video as plaintext for now; recommend a trusted tunnel such as Tailscale/WireGuard, with DTLS/SRTP considered later.
- Add simple host-side safety controls: a visible active-session indicator, explicit consent before control, and an easy disconnect/revoke button.
- Add basic session policy later: view-only mode, timeouts, and a local session log.
- Keep private keys and other secrets out of the repository.

Until these items are implemented, use this project only with machines and users you are authorized to access.

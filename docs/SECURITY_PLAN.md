# Security Plan (Not Yet Implemented)

This document is the implementation plan for securing the remote-desktop application.
Nothing here is implemented yet.

For now the app is intended to run **localhost/demo only**. Treat everything below as
the prerequisite for any use beyond localhost.

---

## 1. Goals

- Prevent unauthorized control of the Agent (controlled) machine.
- Prevent eavesdroppers from reading screen contents, keystrokes, or the join code.
- Prevent an impostor from impersonating the Agent (MITM).
- Keep the Agent user informed and in control at all times (visible indicator, consent, instant revoke).
- Keep the repository safe to publish: no secrets committed, ever.

## 2. Threat model

| Threat | Impact | Mitigation |
|---|---|---|
| Passive network listener | Reads screen, keystrokes, join code | Encrypt the control channel (TLS); encrypt/protect video transport |
| Active impostor / MITM | Pretends to be the Agent, receives commands/data | Certificate verification + pinning on the Viewer |
| Anyone connecting to an open port | Sends valid input, takes over the machine | Room-code authentication + rate limiting before accepting input |
| Brute-forced join code | Attacker joins session | High-entropy code, lockout after N failures, expiring/single-use code |
| Leaked/old join code reused | Attacker rejoins later | Expire code after first successful join and after idle timeout |
| Secret committed to public repo | Anyone impersonates server / joins | `.gitignore` private key + runtime-generated code; never hardcode secrets |
| Agent user unaware of an active session | Privacy breach; cannot intervene | Visible streaming indicator; explicit consent before a session |
| Authorized controller overstays / misuses access | Unwanted actions on the Agent | One-click revoke / kill-switch; session timeout; view-only vs control permission |
| Unauthorized viewing (shoulder/over-share) | Screen seen by someone not permitted | Per-session consent; view-only default; single-controller enforcement |
| Malicious/abusive use of the tool | Repo flagged as malware, legal risk | Visible consent indicator; no stealth/persistence; documented authorized-use only |

## 3. Roles recap

- **Agent** = controlled machine. Captures screen (UDP video out) + listens for input (TCP in) + applies input.
- **Viewer / Controller** = machine the human sits at. Receives video (UDP) + sends input (TCP).

Input goes Viewer -> Agent. Video goes Agent -> Viewer.

## 4. Design principles for the join code

The join code is **authentication** (authorization to control), separate from TLS
**encryption/identity**. It must be:

- Generated at runtime by the Agent with `secrets.token_urlsafe(8)` (high entropy, not a counter/timestamp).
- Displayed by the Agent and shared **out-of-band** (spoken, texted, typed by the controller). Never stored in a file or committed.
- Sent only **inside the TLS channel** (or via a challenge-response/HMAC), never plaintext.
- Compared with `hmac.compare_digest`.
- Rate-limited: lock out / delay after N failed attempts per source IP.
- Single-use and/or expiring (invalidate after first successful join and after an idle timeout).

## 5. TLS on the control channel (TCP only)

TLS applies to the TCP input channel. **UDP video cannot use TLS**; see section 8.

### 5.1 Certificate model

Server-authenticated TLS. **Only the Agent generates a key pair.** The Viewer has no
key pair; it authenticates the server via the pinned certificate and authenticates the
user via the join code.

- The Agent generates a key pair + self-signed certificate once (commands in 5.4).
- The **private key** stays on the Agent, is never transmitted, and is gitignored.
- The **certificate** (contains the public key) is public and safe to share/commit.
- The Viewer **pins** the Agent certificate (ships a copy or hardcodes its SHA-256 fingerprint) and refuses to connect to anything that does not match.
- The Agent proves possession of the private key by signing during the handshake; the Viewer verifies with the pinned public key.

### 5.2 Agent code (TCP listener)

```python
import ssl

ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain("certs/agent_cert.pem", "certs/agent_key.pem")
ctx.minimum_version = ssl.TLSVersion.TLSv1_2

# after accept():
try:
    conn = ctx.wrap_socket(raw_conn, server_side=True)
except ssl.SSLError:
    raw_conn.close()   # scanners/garbage: drop cleanly
    return

# then run the existing encode_json / recieve_packet input loop unchanged,
# but BEFORE applying any input, require and verify the join code.
```

### 5.3 Viewer code (TCP client)

```python
import ssl

ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
ctx.load_verify_locations("certs/agent_cert.pem")   # pin the Agent cert
ctx.verify_mode = ssl.CERT_REQUIRED
ctx.check_hostname = True

raw = socket.create_connection((host, port))
conn = ctx.wrap_socket(raw, server_hostname="agent.local")
conn.send(packets.encode_json(json.dumps({"type": "auth", "code": room_code})))
```

Hostname verification note: with a self-signed cert, `check_hostname=True` requires the
cert's SAN to match the name the client uses. Either generate the cert with the correct
`subjectAltName` (DNS and/or IP), or switch to **fingerprint pinning** and set
`check_hostname=False` with a manual fingerprint comparison.

### 5.4 Certificate generation (development)

```sh
mkdir -p certs
openssl req -x509 -newkey rsa:2048 -days 365 -nodes \
  -keyout certs/agent_key.pem \
  -out certs/agent_cert.pem \
  -subj "/CN=agent.local" \
  -addext "subjectAltName=DNS:agent.local,IP:127.0.0.1"

chmod 600 certs/agent_key.pem
```

Commit `certs/agent_cert.pem` (public). Never commit `certs/agent_key.pem`.

## 6. Auth handshake (application layer, on top of TLS)

Small protocol added before the input loop starts:

1. Viewer connects over TLS and sends `{"type": "auth", "code": "<join code>"}`.
2. Agent compares with `hmac.compare_digest` against the current runtime code.
3. On success: Agent marks the connection authorized and begins applying input; code is invalidated (single-use) or kept until expiry.
4. On failure: increment a per-IP failure counter, delay, and close. Lock out after N failures for a cooldown window.
5. Agent should send its screen resolution back after auth (needed for coordinate mapping).

## 7. Secrets management

| Item | Public? | Committed? |
|---|---|---|
| Private key (`certs/agent_key.pem`) | No | Never — gitignored, `chmod 600` |
| Certificate (`certs/agent_cert.pem`) | Yes | Yes, safe |
| Viewer pinned fingerprint | Yes | Yes, safe |
| Join code | No | Never — generated at runtime, shared out-of-band |
| Any config with secrets | No | Use env vars / `.env` (already gitignored) |

## 8. UDP video limitation

TLS does not cover UDP. Options, in increasing effort:

1. **Document as plaintext** for localhost/demo (current assumption). Screen contents are visible on the wire.
2. **Run inside WireGuard or Tailscale** — encrypts all traffic for free; recommended for personal use.
3. **DTLS / SRTP** — real work; Python's stdlib has no DTLS. Only attempt if strongly desired (e.g. PyOpenSSL DTLS, aiortc, or SRTP).

## 9. In-app safety, consent & anti-RAT features

These are the on-machine safeguards the Agent user relies on. They are as much a part of
the security model as TLS and the join code, and they are what keeps the public repo
clearly legitimate.

### 9.1 Visible streaming indicator

- While the Agent is streaming or being controlled, show an always-visible indicator
  (on-screen badge/overlay and/or window title + taskbar entry).
- The indicator must clearly state the current mode ("Screen is being viewed" /
  "Screen is being controlled").
- The indicator cannot be hidden by the remote controller.

### 9.2 Explicit consent flow

- A session does not start until the Agent user accepts an incoming join request.
- Consent is shown before video is sent and again (or gated) before control is granted.
- The Agent can deny a request, which the Viewer sees as "rejected."
- The join code alone does not bypass consent; both are required.

### 9.3 Revoke / kill-switch

- One-click "Disconnect" button on the Agent that immediately tears down the session
  (both UDP video and the TCP input channel).
- A global hotkey (configurable) performs the same instant revoke even if the Agent UI
  is not focused.
- After revoke, the current join code is invalidated and the Viewer must be re-authorized.

### 9.4 Permission modes

- Let the Agent grant **view-only** or **full control** per session (view-only is the
  recommended default).
- The Agent can downgrade from control to view-only or revoke mid-session.

### 9.5 Session limits

- Idle timeout and/or max session duration that auto-disconnects.
- Single-controller enforcement: only one authorized controller at a time; new joins
  require a fresh code/consent.

### 9.6 Session logging (transparency)

- Record session start/end, connected source, and mode changes to a local log.
- Useful for the Agent to audit access and a resume-friendly demonstration of
  responsible design.

### 9.7 Never do (anti-RAT)

- No stealth/hidden operation, no running without the Agent user's knowledge.
- No persistence / auto-start / watchdog respawn.
- No credential capture, no keylogging outside an active consented control session.
- No evasion or anti-analysis behavior.
- README states authorized/consented use only.

### 9.8 Milestone ordering

- The **consent prompt, visible indicator, and revoke/kill-switch belong in the first
  input milestone** (before remote control is considered usable), because they are
  safety-critical, not optional hardening.
- Permission modes, session limits, and logging can follow in the security milestone.
- TLS, certificate pinning, and the join-code auth layer remain the later security
  milestone (required before any non-localhost use), but a **simple consent prompt +
  indicator + kill-switch should exist as soon as input control exists**.

## 10. File-by-file implementation checklist

- [ ] `networking/tls.py` — build SSL contexts for Agent/Viewer; fingerprint-pinning helper.
- [ ] `networking/auth.py` — runtime join-code generation, constant-time verify, per-IP rate limiting/lockout, expiry.
- [ ] `networking/agent.py` — wrap TCP listener in TLS, run auth handshake, then input executor; send resolution after auth.
- [ ] `networking/controller.py` — connect with TLS + pinning, send join code, then input capture.
- [ ] `config.py` — cert paths, hostnames, ports (no secrets).
- [ ] `certs/` — generated cert (committed) + key (gitignored).
- [ ] `.gitignore` — ignore `certs/*_key.pem` and any secret files.
- [ ] `user_interface/` — visible streaming indicator (badge/taskbar, non-hideable by controller).
- [ ] `user_interface/` — consent prompt gating video + control; deny path.
- [ ] `user_interface/` — revoke/kill-switch button + global hotkey; invalidate code on revoke.
- [ ] `user_interface/` — view-only vs full-control permission toggle (view-only default).
- [ ] `user_interface/` — idle/max-duration session timeout and single-controller enforcement.
- [ ] `networking/` or `user_interface/` — local session log (start/end, source, mode changes).
- [ ] `user_interface/` — Viewer-side status (connected/rejected, current mode, disconnected reason).
- [ ] `README.md` — security roadmap + authorized-use notice.

## 11. Testing plan

- [ ] Agent rejects TLS handshakes from clients without the pinned cert.
- [ ] Wrong join code is rejected; N wrong codes trigger lockout.
- [ ] Correct code authorizes exactly one session; code is invalidated/expired afterwards.
- [ ] Input is not applied before successful auth.
- [ ] A valid join code alone does not start a session without explicit Agent consent.
- [ ] The streaming indicator is visible in both view-only and control modes and cannot be hidden remotely.
- [ ] Kill-switch (button and hotkey) tears down video + input immediately and invalidates the code.
- [ ] View-only sessions cannot send input; control can be downgraded mid-session.
- [ ] Idle timeout and max-duration disconnect automatically.
- [ ] Only one controller can hold a session at a time.
- [ ] Private key is not present in `git status` / `git ls-files`.
- [ ] (If applicable) capture traffic with a sniffer and confirm the control channel is unreadable.

## 12. Open decisions

- Self-signed cert + fingerprint pinning, or a CA-signed cert (needs a domain)?
- Direct connection or cloud relay (relay is the natural place to enforce the join code)?
- Encrypt UDP video (WireGuard/Tailscale recommended) or document it as plaintext?
- Join code single-use, time-expiring, or both?
- Default permission mode on the Agent: view-only or full control on accept?
- Consent required once per session, or re-confirmed when the controller switches to control?
- Default idle timeout and maximum session duration values?

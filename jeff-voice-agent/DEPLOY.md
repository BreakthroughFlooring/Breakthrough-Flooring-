# Jeff self-hosted stack — deployment runbook

Status Dec 27, 2026: deploy package built (Dockerfile + render.yaml +
requirements.txt). Code verified: `import agent` passes, service boots on
the `PORT` env var bound to 0.0.0.0, GET /health answers
{"ok":true,"agent":"jeff-overflow"}. NOT yet deployed anywhere.

Chosen path: **Channel A — cloud PaaS (Render)**, owner pastes the API keys
into the host dashboard himself. The local/systemd path is kept below as the
alternative.

---

## Channel A — Render cloud deploy (owner does the account + keys)

### (a) Create the host account and service — owner
1. Create a Render account (render.com) if you don't have one.
2. Get this folder (`~/workspace/tools/voice-agent/`) into a Git repo Render
   can reach, or use Render's "New → Web Service → deploy from repo" flow.
   The repo includes `render.yaml`, so "New → Blueprint" will create the
   service exactly as specified: Docker runtime from the Dockerfile,
   Starter plan (a phone agent can't use Free — it spins down when idle),
   Virginia region, health check on /health.
3. First deploy will boot and pass the health check with NO keys set —
   /health doesn't need them. Calls will fail until step (b) is done.

### (b) Paste the keys into the host dashboard — owner, personally
In Render: open the `jeff-voice-agent` service → **Environment** → fill each
variable (they are declared `sync: false` in render.yaml, so they exist as
empty slots and are never stored in the repo). Where each value comes from:

| Variable | Get it from |
|---|---|
| `DEEPGRAM_API_KEY` | Deepgram Console (console.deepgram.com) → API Keys → create/copy a key. NOTE: the key previously entered via Muse's secure page failed verification (401) — create a FRESH key here. |
| `TWILIO_ACCOUNT_SID` | Twilio Console (console.twilio.com) home page — shown under Account Info. (Known: account "My First Twilio Account", SID on file in the Dec 27 recon.) |
| `TWILIO_AUTH_TOKEN` | Twilio Console → Settings → API keys → Auth tokens → Show. |
| `GEMINI_API_KEY` | Google AI Studio (aistudio.google.com) → API keys. |
| `ELEVENLABS_API_KEY` | ElevenLabs (elevenlabs.io) → API keys (profile/settings). Required — the code reads it unconditionally; without it every call errors. |

Save → Render redeploys automatically with the keys in place.

### (c) Set PUBLIC_WS_URL
After the first deploy, Render shows the service URL
(e.g. `https://jeff-voice-agent.onrender.com`). In the same Environment
page, replace the `PUBLIC_WS_URL` placeholder with that **https** URL
(no trailing path). outbound.py converts it to `wss://` itself when it
builds the Twilio stream URL — do not enter a wss:// value.

### (d) Point Twilio at the service
- **Inbound (762 line answers through this stack):** in Twilio Console →
  Phone Numbers → +1 762-251-5155 → Voice webhook, return TwiML that opens
  the media stream:
  `<Response><Connect><Stream url="wss://jeff-voice-agent.onrender.com/ws"/></Connect></Response>`
  (a TwiML Bin holding that XML is the simplest way). Until this is done,
  inbound on the 762 still goes to ElevenLabs Jeff — only switch it when
  this stack is proven.
- **Outbound:** run `outbound.py` from any machine whose environment holds
  the same values (TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, PUBLIC_WS_URL):
  `.venv/bin/python outbound.py +1XXXXXXXXXX`
  It dials from +1 762-251-5155 and connects the answered call to the
  service's /ws.

### (e) Test call — one number only
Place exactly ONE test call, to the owner's cell **+1 678-886-4023**:
`.venv/bin/python outbound.py +16788864023`
Verify: Jeff answers in his voice, holds the booking conversation (offers a
free in-home estimate, never quotes a price, offers a team-member transfer
to 770-230-5091), and the call shows in Render's logs. Never test on a
customer number.

### Known gap to know about before real traffic
`agent.py` reads Jeff's full prompt from `~/workspace/ai-voice/AGENT-PROMPT.md`
— a path that does NOT exist inside the container, so the cloud Jeff falls
back to the short built-in prompt (book the estimate, never quote prices,
offer the 770-230-5091 transfer). That is safe but thinner than the
ElevenLabs Jeff. Before wiring real lead traffic, either copy
AGENT-PROMPT.md into the image next to agent.py and point PROMPT_PATH at it,
or accept the short prompt for the overflow role.

### Cost shape
~$0.02–0.04/min all-in (Twilio + Deepgram + Gemini + ElevenLabs TTS),
no monthly minute ceiling, plus the Render Starter plan (~$7/mo).

---

## Alternative — local / systemd on this VM (previous plan, kept for reference)

1. Keys in `~/workspace/tools/voice-agent/.env` (owner enters via secure
   card, never chat) — same five variables as above, plus PUBLIC_WS_URL.
2. Public endpoint: Twilio needs a public wss:// URL for /ws. Options:
   Tailscale Funnel on this VM, or a small VPS + domain/reverse proxy.
   PUBLIC_WS_URL in .env is the **https** base URL (outbound.py converts
   it to wss:// — the old version of this doc said "wss URL"; the code
   expects https).
3. Install as a service:
   cp jeff-voice-agent.service ~/.config/systemd/user/
   systemctl --user daemon-reload && systemctl --user enable --now jeff-voice-agent
   Verify: curl http://127.0.0.1:8080/health
4. Test call: `.venv/bin/python outbound.py +16788864023` (owner's cell
   only). Verify Jeff answers and holds the booking conversation.
5. Wire the speed-to-lead sweep fallback: ElevenLabs first; when its
   minutes are exhausted or the agent is down at init, route to this stack.

---

## Tailscale route (this VM, $0) — prepped Dec 28, 2026

Goal: run the stack on this VM and reach it over the owner's Tailscale
network instead of paying for a cloud host.

### What's ready
- systemd user unit **installed on disk**:
  `~/.config/systemd/user/jeff-voice-agent.service` (copied Dec 28, 2026;
  passes `systemd-analyze verify`). It is **NOT enabled or started** —
  there is no `.env` yet, and starting it would crash-loop.
- The stack itself is unchanged and boot-verified (see top of this doc).

### Verified state / blockers (checked Dec 28, 2026 — read before proceeding)
- **This VM is NOT on the tailnet yet.** `tailscale status` reports
  "Not connected"; login server is the default
  controlplane.tailscale.com (no Headscale configured).
- **No user-systemd bus was reachable** from Muse's shell session, so
  `systemctl --user daemon-reload` could not be run yet, and **linger is
  not enabled** (no `/var/lib/systemd/linger/` record exists). Without
  linger (or an active login session), a user service does not survive
  logout/reboot. daemon-reload + linger must be sorted in a session that
  can reach the user manager before this route can be called always-on.
- **Tailscale Funnel is NOT available on this VM.** Muse's built-in
  Tailscale client is outbound-only: it accepts no inbound connections,
  hosts nothing, and has no `serve`/`funnel` commands (and Muse must not
  install the upstream client to work around that). Consequences:
  - Twilio still cannot reach the agent over Tailscale — the public
    wss:// endpoint for /ws must come from somewhere else (the Render
    route above, or a VPS/reverse proxy the owner controls).
  - The owner likewise cannot SSH *into* this VM over this client, so
    the ".env by owner's own SSH session" step below needs a different
    channel on this VM (e.g. the secure-card flow in the local path
    above) unless the owner's own setup provides one.

### Owner-only steps, in order
1. **Approve the Tailscale join.** Muse runs
   `/opt/hatch/bin/tailscale up` and shows the approval link; only the
   owner can approve the device (it joins as `muse`) in his Tailscale
   admin console. The link lasts five days. (If he uses Headscale
   instead, the join needs his server's URL and its own approval.)
2. **Create the keys file** `~/workspace/tools/voice-agent/.env` with the
   same five variables as the table in step (b) above, plus
   PUBLIC_WS_URL once a public endpoint exists — entered by the owner
   personally, never through chat. (See the blocker note above: on this
   VM the SSH-over-Tailscale hand-off is not currently possible, so use
   the secure-card flow or another owner-controlled channel.)
3. Tell Muse **"keys are in."**

### What Muse runs after "keys are in"
    systemctl --user daemon-reload
    systemctl --user enable --now jeff-voice-agent
    curl http://127.0.0.1:8080/health
then the single test call to the owner's cell only:
    .venv/bin/python outbound.py +16788864023
and, once a public wss:// endpoint exists, the Twilio wiring from
step (d) above pointed at this VM instead of Render.

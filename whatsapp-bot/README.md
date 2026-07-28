# whatsapp-bot

Webhook server for the Meta WhatsApp Business Cloud API. Handles the
verification handshake and inbound messages.

## What's real vs. a stub

- Webhook verification (`GET /webhook`) — fully implemented.
- Inbound message receipt (`POST /webhook`) — fully implemented, logs the
  message and sends back a plain acknowledgement.
- The reply logic is a placeholder (`Got it: "<message>"`). It is **not**
  wired up to Claude or any real conversation/command handling yet — that's
  the next piece to design once the basic round trip is confirmed working
  against a real WhatsApp number.
- Outbound daily briefing lives in `../automations/daily-briefing/`, not
  here — it doesn't need this server running, since it's sent by a scheduled
  script rather than in response to an inbound webhook call.

## Setup

1. Complete `../docs/SETUP-WHATSAPP.md` to get a Meta app, test number,
   access token, and verify token.
2. `cp .env.example .env` and fill in the values.
3. `npm install`
4. `npm start` — runs on `PORT` (default 3000).
5. Expose it publicly over HTTPS (e.g. `ngrok http 3000` while testing, or a
   real deploy target later) and paste that HTTPS URL + your verify token
   into the Meta App Dashboard's webhook configuration.
6. Send a WhatsApp message to your test number — you should see it logged
   and get an ack reply back.

## Deploying for real

Not deployed anywhere yet — this only runs locally today. Meta requires a
public HTTPS endpoint, so before this is "live" you'll need to pick a host
(Render, Railway, Fly.io, a VPS, etc.) and point the webhook URL at it. That
requires creating an account there, which needs to be your call.

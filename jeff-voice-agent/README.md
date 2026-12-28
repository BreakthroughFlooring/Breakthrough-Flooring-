# Jeff — Self-Hosted Voice Agent (overflow caller)

Open-source voice stack (Pipecat + Twilio Media Streams) so Breakthrough Flooring
is never capped by ElevenLabs plan minutes again. ElevenLabs Jeff stays primary;
this agent is the overflow/backup caller and can also answer inbound on the 762.

## Hosting (cloud, NOT the owner's laptop)
- Runs as a small Python service. Hosts fine on:
  - This Muse VM (guest systemd service, survives restarts), or
  - Any ~$6/mo cloud VPS (Hetzner / DigitalOcean / Vultr), or
  - Fly.io / Render / Railway.
- Needs a public HTTPS/WSS URL for Twilio to reach it (Tailscale Funnel or a
  domain + reverse proxy). No laptop involved; runs 24/7.

## Cost per minute (pay only for what we use)
- Twilio voice: ~$0.014/min + number $1.15/mo (already owned: +1 762-251-5155)
- Deepgram speech-to-text: ~$0.004/min
- Gemini LLM (already connected): ~$0.001/min of talk
- Text-to-speech: ElevenLabs per-character, or Cartesia/Deepgram TTS ~$0.01/min
- Total realistic: ~$0.02–0.04/min vs ElevenLabs plan minutes.

## Keys needed in .env (owner enters via secure card, never chat)
- TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN (existing Twilio account, $20 added Dec 19)
- DEEPGRAM_API_KEY (free tier to start)
- GEMINI_API_KEY (already in use by the Gemini connector)
- ELEVENLABS_API_KEY (optional — only if we keep Jeff's exact voice; else Deepgram/Cartesia TTS)

## Files
- `agent.py` — the Pipecat pipeline: Twilio stream → Deepgram STT → Gemini LLM
  (Jeff's prompt from ~/workspace/ai-voice/AGENT-PROMPT.md) → TTS → Twilio.
- `outbound.py` — places one outbound call via Twilio REST and points it at the
  agent's TwiML URL. The speed-to-lead sweep can call this when ElevenLabs
  minutes run out.
- `.env.example` — key template.

## Status
- Scaffold written Dec 23, 2026. Next: owner drops the keys in, one test call to
  the owner's cell, then the sweep gets a fallback flag (ElevenLabs first,
  self-hosted when minutes are gone).

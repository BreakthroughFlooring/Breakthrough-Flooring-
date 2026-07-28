# Breakthrough Flooring

Main repo for Breakthrough Flooring's internal automation: the WhatsApp
daily-briefing bot and supporting automations (meeting notes, Drive sync).

## Layout

```
whatsapp-bot/          WhatsApp Cloud API webhook server (inbound messages)
automations/
  daily-briefing/       Script that sends the daily briefing over WhatsApp
  meeting-notes/         Meeting transcript -> Google Doc -> Drive pipeline
docs/
  SETUP-WHATSAPP.md      Step-by-step Meta WhatsApp Business API setup
```

## Status

This is an initial scaffold. See each subfolder's README for what's wired up
vs. what's still a stub waiting on credentials or decisions.

Known open items:
- WhatsApp Cloud API credentials not yet created (see `docs/SETUP-WHATSAPP.md`).
- Notion integration is blocked: the currently-connected Notion workspace is
  not Breakthrough Flooring's — needs to be reconnected to the right account
  before any Notion automation is built.
- Otter.ai transcript export: no Otter connector is available here; the
  simplest path is Otter's own native "auto-export to Google Drive" setting.

# daily-briefing

Sends a daily WhatsApp message summarizing the day, pulled from whatever
Claude has connected (Google Calendar, Drive, Gmail today; Notion once the
correct workspace is reconnected).

## Why this isn't inside whatsapp-bot/

The webhook server only handles *inbound* messages and needs to run
somewhere persistently, 24/7. The briefing is *outbound*, sent once a day —
it doesn't need a server at all, just a scheduled job that runs, gathers
data, and sends one message. Keeping it separate means the briefing doesn't
depend on the bot being deployed anywhere yet.

## How it's meant to work

1. A scheduled Claude Code task (see below) runs once a day.
2. That task uses Claude's already-connected Google Calendar, Drive, and
   Gmail tools to pull together what matters for the day — no separate
   Google API credentials needed, since it rides on the same connections
   already authorized in this workspace.
3. It composes a short briefing message.
4. It runs `node send.js "<briefing text>"`, which POSTs straight to the
   WhatsApp Cloud API (same credentials as `whatsapp-bot/`).

`send.js` itself is complete and testable today — the missing piece is
just the credentials (see `../../docs/SETUP-WHATSAPP.md`) and, once those
exist, actually creating the recurring schedule.

## Setting up the recurring schedule (do this once credentials exist)

Once `.env` is filled in and you've confirmed `node send.js "test message"`
successfully delivers a WhatsApp message, ask Claude to set up a daily
scheduled task (the `/schedule` skill, or "schedule my daily briefing for
7am") with instructions along these lines:

> Every morning at 7am: check today's Google Calendar events, any new
> files added to the Breakthrough Flooring Drive folder in the last day,
> and unread/important Gmail — compose a short WhatsApp-friendly summary,
> then run `node automations/daily-briefing/send.js "<summary>"` in this
> repo.

Not activated yet on purpose — a live cron job that fires before
credentials exist would just fail daily with no one watching.

## Manual test

```
cd automations/daily-briefing
cp .env.example .env   # fill in values
npm install dotenv     # only dependency
node send.js "Test briefing message"
```

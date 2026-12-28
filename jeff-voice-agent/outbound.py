"""Place one outbound call through the self-hosted Jeff agent.

Usage: .venv/bin/python outbound.py +1XXXXXXXXXX
Twilio dials the number from our 762 line; when the person answers, Twilio
connects the call to the agent websocket at PUBLIC_WS_URL.
"""
import os
import sys

from dotenv import load_dotenv
from twilio.rest import Client

load_dotenv()

FROM_NUMBER = "+17622515155"  # Jeff's Twilio line


def place_call(to_number: str) -> str:
    client = Client(os.environ["TWILIO_ACCOUNT_SID"], os.environ["TWILIO_AUTH_TOKEN"])
    public = os.environ["PUBLIC_WS_URL"].rstrip("/")  # https://host
    twiml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<Response><Connect>"
        f'<Stream url="{public.replace("https://", "wss://")}/ws" />'
        "</Connect></Response>"
    )
    call = client.calls.create(to=to_number, from_=FROM_NUMBER, twiml=twiml)
    print(f"call_sid={call.sid}")
    return call.sid


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: outbound.py +1XXXXXXXXXX")
    place_call(sys.argv[1])

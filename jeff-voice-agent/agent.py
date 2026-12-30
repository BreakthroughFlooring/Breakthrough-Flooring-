"""Jeff — self-hosted overflow voice agent (Pipecat + Twilio Media Streams).

Pipeline: Twilio phone audio -> Deepgram STT -> Gemini LLM (Jeff's prompt)
-> TTS -> Twilio. TTS provider is switchable via the TTS_PROVIDER env var:
"deepgram" (default, Deepgram Aura-2 voice) or "elevenlabs" (Jeff's
ElevenLabs voice, kept as fallback). The Deepgram voice itself is chosen
by DEEPGRAM_TTS_VOICE (default "aura-2-arcas-en"). Runs as a FastAPI service that Twilio
connects to over a websocket for both inbound and outbound calls.

Start:  .venv/bin/python agent.py        (listens on :8080, path /ws)
Twilio voice webhook should return TwiML pointing at wss://<host>/ws.
"""
import os
from xml.sax.saxutils import escape as xml_escape

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, WebSocket
from loguru import logger
from twilio.rest import Client

from pipecat.frames.frames import LLMTextFrame, TranscriptionFrame, TTSSpeakFrame
from pipecat.processors.frame_processor import FrameProcessor

from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.runner import PipelineRunner
from pipecat.pipeline.task import PipelineParams, PipelineTask
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import (
    LLMContextAggregatorPair,
)
from pipecat.serializers.twilio import TwilioFrameSerializer
from pipecat.services.deepgram.stt import DeepgramSTTService
from pipecat.services.deepgram.tts import DeepgramTTSService
from pipecat.services.elevenlabs.tts import ElevenLabsTTSService
from pipecat.services.google.llm import GoogleLLMService
from pipecat.transports.websocket.fastapi import (
    FastAPIWebsocketParams,
    FastAPIWebsocketTransport,
)

load_dotenv()

PROMPT_PATH = os.getenv(
    "PROMPT_PATH", os.path.expanduser("~/workspace/ai-voice/AGENT-PROMPT.md")
)


def jeff_prompt() -> str:
    try:
        with open(PROMPT_PATH) as f:
            return f.read()
    except OSError:
        return (
            "You are Jeff with Breakthrough Flooring. Your only goal is to book "
            "a free in-home flooring estimate. Never quote prices. If asked for "
            "a team member, offer to transfer to 770-230-5091."
        )


app = FastAPI()


class TranscriptLogger(FrameProcessor):
    """Pass-through processor that logs spoken text to the service log,
    so every call leaves a transcript we can file afterwards."""

    def __init__(self, role, frame_type):
        super().__init__()
        self._role = role
        self._frame_type = frame_type

    async def process_frame(self, frame, direction):
        await super().process_frame(frame, direction)
        if isinstance(frame, self._frame_type):
            text = getattr(frame, "text", "").strip()
            if text:
                logger.info(f"TRANSCRIPT {self._role}: {text}")
        await self.push_frame(frame, direction)


@app.get("/health")
async def health():
    return {"ok": True, "agent": "jeff-overflow"}


@app.post("/call")
async def call(request: Request):
    """Place one outbound call from the 762 line through this agent.

    Gated by the CALL_TRIGGER_TOKEN env var (header x-call-token).
    """
    token = os.environ.get("CALL_TRIGGER_TOKEN", "")
    if not token or request.headers.get("x-call-token") != token:
        raise HTTPException(status_code=403, detail="forbidden")
    body = await request.json()
    to_number = str(body.get("to", "")).strip()
    if not to_number.startswith("+"):
        raise HTTPException(status_code=400, detail="to must be E.164 (+...)")
    # Optional callee name: forwarded to the websocket session as a Stream
    # parameter so Jeff's scripted greeting can use it.
    caller_name = str(body.get("name", "")).strip()
    param_xml = ""
    if caller_name:
        param_xml = (
            f'<Parameter name="caller_name" '
            f'value="{xml_escape(caller_name, {'"': "&quot;"})}" />'
        )
    public = os.environ["PUBLIC_WS_URL"].rstrip("/")
    twiml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<Response><Connect>"
        f'<Stream url="{public.replace("https://", "wss://")}/ws">'
        f"{param_xml}</Stream>"
        "</Connect></Response>"
    )
    client = Client(
        os.environ["TWILIO_ACCOUNT_SID"], os.environ["TWILIO_AUTH_TOKEN"]
    )
    placed = client.calls.create(
        to=to_number, from_="+17622515155", twiml=twiml
    )
    logger.info(f"Outbound call {placed.sid} to {to_number}")
    return {"ok": True, "call_sid": placed.sid}


@app.websocket("/ws")
async def ws(websocket: WebSocket):
    await websocket.accept()
    # Twilio sends a "connected" frame first, then the "start" frame with
    # streamSid + callSid. Read frames until the start frame arrives.
    stream_sid = None
    call_sid = None
    custom_parameters = {}
    while stream_sid is None:
        message = await websocket.receive_json()
        if message.get("event") == "start":
            stream_sid = message["start"]["streamSid"]
            call_sid = message["start"]["callSid"]
            custom_parameters = message["start"].get("customParameters") or {}
    logger.info(f"Call {call_sid} stream {stream_sid}")

    transport = FastAPIWebsocketTransport(
        websocket=websocket,
        params=FastAPIWebsocketParams(
            audio_in_enabled=True,
            audio_out_enabled=True,
            vad_analyzer=SileroVADAnalyzer(),
            serializer=TwilioFrameSerializer(
                stream_sid=stream_sid,
                call_sid=call_sid,
                account_sid=os.environ["TWILIO_ACCOUNT_SID"],
                auth_token=os.environ["TWILIO_AUTH_TOKEN"],
            ),
        ),
    )

    stt = DeepgramSTTService(api_key=os.environ["DEEPGRAM_API_KEY"])
    llm = GoogleLLMService(
        api_key=os.environ["GEMINI_API_KEY"], model="gemini-3.5-flash-lite"
    )
    # TTS provider switch: TTS_PROVIDER=deepgram (default) uses Deepgram
    # Aura-2; TTS_PROVIDER=elevenlabs restores Jeff's ElevenLabs voice.
    tts_provider = os.getenv("TTS_PROVIDER", "deepgram").strip().lower()
    if tts_provider == "elevenlabs":
        tts = ElevenLabsTTSService(
            api_key=os.environ["ELEVENLABS_API_KEY"],
            voice_id="cjVigY5qzO86Huf0OWal",  # Jeff's voice
        )
    else:
        # Deepgram voice, env-driven (DEEPGRAM_TTS_VOICE) so a voice swap
        # is a Render dashboard edit, not a code push. In pipecat 1.19 the
        # Deepgram TTS service treats the voice AS its model:
        # _connect_websocket() builds the speak URL from settings.voice,
        # _update_settings() syncs settings.model from voice, and metrics
        # read settings.model. Passing only Settings(voice=...) leaves
        # settings.model unset (None) — an incomplete store; the deprecated
        # voice= constructor arg sets BOTH model and voice. Set both here
        # through the canonical Settings API so the resolved model/voice
        # are the chosen voice.
        tts_voice = (
            os.getenv("DEEPGRAM_TTS_VOICE", "aura-2-arcas-en").strip()
            or "aura-2-arcas-en"
        )
        tts = DeepgramTTSService(
            api_key=os.environ["DEEPGRAM_API_KEY"],
            settings=DeepgramTTSService.Settings(
                model=tts_voice, voice=tts_voice
            ),
        )
        logger.info(
            f"Deepgram TTS resolved: model={tts.settings.model} "
            f"voice={tts.settings.voice}"
        )
    logger.info(f"TTS provider: {tts_provider}")

    context = LLMContext(
        messages=[{"role": "system", "content": jeff_prompt()}]
    )
    aggregator = LLMContextAggregatorPair(context)

    pipeline = Pipeline(
        [
            transport.input(),
            stt,
            TranscriptLogger("caller", TranscriptionFrame),
            aggregator.user(),
            llm,
            TranscriptLogger("jeff", LLMTextFrame),
            tts,
            transport.output(),
            aggregator.assistant(),
        ]
    )
    task = PipelineTask(
        pipeline,
        params=PipelineParams(allow_interruptions=True),
    )

    # Scripted greeting: spoken verbatim as Jeff's first words on every
    # call, before any LLM generation (the LLM once improvised the company
    # name when left to greet on its own). Outbound /call requests may pass
    # a "name", forwarded by Twilio as the caller_name stream parameter.
    greeting_name = str(custom_parameters.get("caller_name", "")).strip()
    if greeting_name:
        greeting = (
            f"Hi {greeting_name}, I'm Jeff from Breakthrough Flooring. "
            "How are you doing today?"
        )
    else:
        greeting = (
            "Hi, I'm Jeff from Breakthrough Flooring. "
            "How are you doing today?"
        )

    # Queue the greeting at the earliest reliable point in the lifecycle.
    # The Twilio "start" frame has already been processed above and the
    # pipeline is built, so the greeting text is final. Frames queued on
    # the task before runner.run() wait in the worker's push queue, which
    # only drains after the StartFrame has crossed the whole pipeline —
    # so this cannot overtake startup, and it removes the old trigger's
    # extra round trip: on_client_connected fires inside the transport
    # input's StartFrame handling, after which the frame still had to be
    # queued and travel the pipeline (seconds of dead air on the Dec 30
    # proof call). The handler stays as a guarded fallback.
    greeting_queued = False

    async def _queue_greeting(source: str):
        nonlocal greeting_queued
        if greeting_queued:
            return
        await task.queue_frames([TTSSpeakFrame(greeting)])
        greeting_queued = True
        logger.info(f"GREETING queued (via {source}): {greeting}")

    @transport.event_handler("on_client_connected")
    async def _greet_on_connect(transport_, websocket_):
        await _queue_greeting("on_client_connected fallback")

    try:
        await _queue_greeting("pre-run, pipeline built")
    except Exception as e:
        logger.error(
            f"Early greeting queue failed ({e}); "
            "the on_client_connected fallback will deliver it"
        )

    runner = PipelineRunner()
    logger.info("Pipeline starting")
    await runner.run(task)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8080")))

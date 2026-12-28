"""Jeff — self-hosted overflow voice agent (Pipecat + Twilio Media Streams).

Pipeline: Twilio phone audio -> Deepgram STT -> Gemini LLM (Jeff's prompt)
-> ElevenLabs TTS (Jeff's voice) -> Twilio. Runs as a FastAPI service that
Twilio connects to over a websocket for both inbound and outbound calls.

Start:  .venv/bin/python agent.py        (listens on :8080, path /ws)
Twilio voice webhook should return TwiML pointing at wss://<host>/ws.
"""
import os

from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket
from loguru import logger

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


@app.get("/health")
async def health():
    return {"ok": True, "agent": "jeff-overflow"}


@app.websocket("/ws")
async def ws(websocket: WebSocket):
    await websocket.accept()
    # Twilio sends a start frame with streamSid + callSid; the serializer
    # handshake helper extracts them.
    start = await websocket.receive_json()
    stream_sid = start["start"]["streamSid"]
    call_sid = start["start"]["callSid"]
    logger.info(f"Call {call_sid} stream {stream_sid}")

    transport = FastAPIWebsocketTransport(
        websocket=websocket,
        params=FastAPIWebsocketParams(
            audio_in_enabled=True,
            audio_out_enabled=True,
            vad_analyzer=SileroVADAnalyzer(),
            serializer=TwilioFrameSerializer(stream_sid=stream_sid),
        ),
    )

    stt = DeepgramSTTService(api_key=os.environ["DEEPGRAM_API_KEY"])
    llm = GoogleLLMService(
        api_key=os.environ["GEMINI_API_KEY"], model="gemini-2.5-flash"
    )
    tts = ElevenLabsTTSService(
        api_key=os.environ["ELEVENLABS_API_KEY"],
        voice_id="cjVigY5qzO86Huf0OWal",  # Jeff's voice
    )

    context = LLMContext(
        messages=[{"role": "system", "content": jeff_prompt()}]
    )
    aggregator = LLMContextAggregatorPair(context)

    pipeline = Pipeline(
        [
            transport.input(),
            stt,
            aggregator.user(),
            llm,
            tts,
            transport.output(),
            aggregator.assistant(),
        ]
    )
    task = PipelineTask(
        pipeline,
        params=PipelineParams(allow_interruptions=True),
    )
    runner = PipelineRunner()
    await runner.run(task)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8080")))

# Jeff — self-hosted voice agent (Pipecat + FastAPI)
# Base matches the local venv (Python 3.12.3).
FROM python:3.12-slim

# libsndfile1: runtime lib for the soundfile package (pipecat audio dep).
RUN apt-get update \
    && apt-get install -y --no-install-recommends libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Dependencies first (layer caching). requirements.txt is a full pip freeze
# of the tested local .venv — same versions that boot and answer /health.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY agent.py outbound.py AGENT-PROMPT.md ./

# The PaaS assigns the port via $PORT; agent.py reads it (default 8080)
# and binds 0.0.0.0. EXPOSE is documentation only.
EXPOSE 8080
CMD ["python", "agent.py"]

# Dropbox Vision Bridge

A FastAPI service that receives a Dropbox shared-image URL, downloads the image in memory, and sends it to the OpenAI Responses API for visual analysis.

## Repository contents

- `app/main.py`: Persian web interface, Dropbox download validation, and OpenAI image analysis.
- `requirements.txt`: Python dependencies.
- `Dockerfile`: container build and run configuration.
- `.env.example`: configuration template (copy values into environment variables; the app does not load this file automatically).
- `README.fa.md`: setup and usage guide in Persian.

## Quick start

Set `OPENAI_API_KEY` in your environment, then run:

```bash
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`. See [the Persian guide](README.fa.md) for Windows, Linux, and Docker instructions.

## Security notes

The service accepts HTTPS Dropbox hosts only, validates redirect destinations, limits supported image types and image size, and does not write image bytes to disk. Keep API keys in environment variables or deployment secrets. Before exposing the service publicly, add authentication and rate limiting.

## ChatGPT integration status

This repository is a standalone service. It is not yet deployed and is not connected to ChatGPT. Using it from ChatGPT conversations requires a reachable deployment and a compatible MCP/Connector integration.

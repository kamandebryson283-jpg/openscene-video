# OpenScene Video

No-account image-to-video studio. Cloud inference, free FIFO queue, temporary media storage.

> MVP scaffold: the web/API/queue contract is implemented as a runnable starter. GPU inference is intentionally an adapter stub until sponsored GPU capacity and a licensed model checkpoint are provisioned.

## Quick start (API + Redis + PostgreSQL)

```bash
cp .env.example .env
docker compose up --build
```

API: http://localhost:8000/docs  
Health: http://localhost:8000/api/v1/health

The API accepts uploads and queues jobs. Without a configured GPU worker, jobs remain queued and the API reports `worker_unavailable`; it does not pretend to generate videos.

## Architecture

- `apps/web`: minimal responsive browser UI (static MVP shell)
- `services/api`: FastAPI upload/job/status API
- `services/worker`: GPU worker contract and placeholder
- `models`: model adapter interface
- Redis: FIFO queue
- PostgreSQL: job metadata
- Local object storage directory for development; replace with S3-compatible storage in production

## Privacy and limits

No user accounts or email collection. A random anonymous session cookie is used for per-session limits. Development storage is local. Production must use private object storage and short-lived signed URLs. Uploaded images and results require scheduled cleanup.

## Current limitations

1. No GPU is bundled; inference requires a separately provisioned GPU worker.
2. Wan/LTX weights are not bundled. Review each checkpoint's licence and hardware requirements before deployment.
3. Browser UI is a minimal MVP shell; upload/job API is the first working vertical slice.
4. Queue position is approximate under concurrent submissions; production should use a Redis sorted queue or Lua-atomic enqueue/position operations.

## Tests

```bash
cd services/api
python -m pip install -r requirements.txt
pytest -q
```

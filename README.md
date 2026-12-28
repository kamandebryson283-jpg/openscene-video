# OpenScene Video

Anonymous image-to-video studio. The local Docker profile provides a complete upload → FIFO queue → worker → MP4 smoke test. **The default local renderer is a demo animation, not AI generation.** Real inference requires a separately provisioned GPU worker and licensed, pinned model checkpoint.

## Run locally
Requirements: Docker Engine and Docker Compose plugin.

```bash
docker compose up --build
```

Open http://localhost:8080. Upload an image, enter a motion prompt and click **Create demo video**. The worker uses FFmpeg to gently animate the still image. This validates the full pipeline without downloading model weights or requiring a GPU.

Stop: `docker compose down`. Remove local data: `docker compose down -v`.

## Architecture
Nginx UI → FastAPI → Redis FIFO → isolated worker → FFmpeg → private media volume. Current MVP job state is Redis-backed; PostgreSQL persistence and production atomic quota controls remain backlog items.

## GPU inference
Set `INFERENCE_BACKEND=comfyui` and `COMFYUI_URL` to enable the remote ComfyUI adapter. The worker keeps the existing Redis FIFO contract; the browser never calls ComfyUI directly. See `docs/remote-gpu-validation.md` and `docs/gpu-deployment.md`. The public API must not expose the GPU worker. The worker image must pin CUDA/PyTorch, inference code, model revision and checkpoint hashes. Model licensing must be verified before deployment.

## Privacy
No account or email collection. Anonymous session cookie, image validation and re-encoding. Before public deployment add private object storage, signed downloads, automatic retention cleanup, stronger atomic quotas, CSRF/origin protections and monitoring.

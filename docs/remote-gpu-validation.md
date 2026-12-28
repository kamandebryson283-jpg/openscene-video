# First remote GPU validation

## Deployment topology

Use a **dedicated, persistent NVIDIA GPU instance** for the first validation, not a serverless endpoint. ComfyUI must stay warm with the model loaded/cached, expose its HTTP API only to the OpenScene worker, and support long-running requests. A persistent GPU Pod/VM makes failures and cold-start costs easier to diagnose.

```text
Browser
  |
  v
OpenScene Web + FastAPI ---- Redis FIFO
                                |
                                v
                         OpenScene worker
                                |
                     private authenticated link
                                |
                                v
                   Remote GPU instance / ComfyUI
                                |
                         Wan 2.2 TI2V-5B
                                |
                              MP4
```

The worker is the only component that calls ComfyUI. Do not publish port 8188 to the public internet. Prefer a private VPC network or authenticated tunnel. The current adapter supports Cloudflare Access service-token headers and a bearer-token header; use only one gateway method and store credentials as deployment secrets.

## Configuration

Keep local Docker for the control plane and run the ComfyUI service on the remote GPU instance. Configure the OpenScene worker with:

```dotenv
INFERENCE_BACKEND=comfyui
COMFYUI_URL=https://<private-comfyui-gateway>
COMFYUI_ACCESS_CLIENT_ID=<secret>
COMFYUI_ACCESS_CLIENT_SECRET=<secret>
# Or, if the gateway uses bearer auth:
# COMFYUI_BEARER_TOKEN=<secret>
COMFYUI_TIMEOUT_SECONDS=1800
COMFYUI_POLL_SECONDS=2
```

Do not commit real credentials. Do not use a public unauthenticated ComfyUI URL. Set the same values in the worker service environment in the deployment platform. API and web do not need ComfyUI credentials.

## GPU image requirements

- Linux NVIDIA GPU instance with a supported driver.
- Pinned ComfyUI commit and matching PyTorch/CUDA build.
- Wan 2.2 TI2V-5B workflow nodes and the exact model files named in `services/worker/workflows/wan22_i2v.json`.
- Persistent model volume/cache.
- ComfyUI bound to a private interface or loopback behind the private gateway.
- Output directory writable by ComfyUI; output is retrieved through ComfyUI's `/view` endpoint.
- Record GPU model, VRAM, driver, CUDA, PyTorch, ComfyUI commit and model file hashes.

The adapter currently uses the Wan 2.2 TI2V-5B workflow and conservative 480p-class settings. It intentionally rejects 720p until measured on the selected GPU. The graph must be manually run once in ComfyUI before connecting OpenScene.

## First validation run

1. Start Redis and OpenScene API/worker/web with `INFERENCE_BACKEND=comfyui`.
2. From the GPU host, verify ComfyUI is healthy and the workflow's nodes are available.
3. From the worker network, verify the authenticated gateway can reach `/system_stats`.
4. Submit one image-to-video request through the normal OpenScene browser UI.
5. Confirm Redis job state transitions from queued to running to completed.
6. Confirm the worker records the ComfyUI `prompt_id`, retrieves the MP4 and stores it in the shared media volume.
7. Open the result using the session-protected OpenScene result endpoint.
8. Repeat with portrait and square aspect ratios.
9. Capture generation duration, cold/warm start, peak VRAM (from provider telemetry), output dimensions, frame count, file size and errors.

## Current adapter behaviour and known limitations

- The Redis FIFO payload and browser API remain unchanged.
- Job progress is indeterminate while ComfyUI runs. This is intentional; no fake percentage is shown.
- The worker polls ComfyUI history. WebSocket sampler-step progress is a follow-up improvement.
- The first workflow is a Wan 2.2 I2V graph. Text-to-video and LTX are not wired yet.
- 720p is rejected. 480p-class dimensions are provisional, not a performance guarantee.
- A worker crash after Redis BLPOP can strand a job. Lease/ack and retry handling are required before public use.
- Cancellation currently applies only to queued jobs.
- The ComfyUI workflow JSON and node identifiers must be validated against the exact pinned ComfyUI image and custom-node set.
- API and worker share a local media volume in the current Compose setup. For separately deployed API and worker containers, replace this with shared object storage or a secure upload/download handoff; a local named Docker volume is not shared across independent hosts.

## Provider selection gate

Do not choose a provider solely on advertised GPU price. Compare:
- VRAM capacity against the pinned Wan workflow;
- hourly price plus storage, egress and idle time;
- availability of persistent disk/model cache;
- region and network latency to the OpenScene control plane;
- private networking or service-to-service authentication;
- instance startup/recovery time and preemption policy;
- ability to export logs and GPU telemetry.

Start with one persistent GPU instance and one worker. Consider serverless only after measuring cold starts, model download/cache behaviour and maximum request duration.

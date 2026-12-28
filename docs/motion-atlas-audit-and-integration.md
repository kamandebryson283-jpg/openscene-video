# Motion Atlas audit and OpenScene integration notes

## Scope and evidence
Reviewed the public Motion Atlas repository files on its default branch: README, API application lifecycle, ComfyUI provider, architecture guide, ComfyUI setup guide, Docker Compose and Wan 2.2 image-to-video workflow. Reviewed the corresponding OpenScene API, worker, Docker Compose, Nginx configuration and browser UI.

This is a code-level design audit, not a claim that either repository was executed in this environment.

## What Motion Atlas does well
- Keeps ComfyUI behind FastAPI; the browser never connects to port 8188.
- Defines a provider seam so demo and real inference share the same queue/application contract.
- Uses ComfyUI's `/system_stats`, `/upload/image`, `/prompt`, `/ws`, `/history`, `/view` and `/interrupt` endpoints.
- Tracks execution by ComfyUI `prompt_id`; its WebSocket filters events by that ID.
- Exposes actual sampler step progress, rather than inventing percentages for model-loading and other phases.
- Keeps workflows as exported API-format JSON, separate from Python orchestration.
- Includes conservative GPU limits, OOM handling, reproducible run metadata and explicit warnings about demo telemetry.
- Documents a low-VRAM setup and verifies a specific Wan 2.2 configuration on its stated hardware. Those benchmark claims belong to Motion Atlas and are not assumed to transfer to OpenScene or another provider.

## Important limitations / caveats found
- Its provider source says it is not live-verified in that file, while the README and setup guide report later end-to-end verification. Treat the README/setup guide as the project’s stated validation record, not independent reproduction.
- The checked-in I2V graph is tied to specific ComfyUI node names and checkpoint filenames. It must be validated against the exact ComfyUI build and installed nodes on the GPU image.
- The sample workflow outputs via `SaveVideo`; consumers must handle the output groups and file types ComfyUI returns.
- Its local Compose example uses host networking and a host-local ComfyUI URL. That is not a remote-provider deployment pattern.
- Its stated RTX 3070 low-VRAM setup is not a general capacity guarantee for other GPU SKUs or cloud images.

## OpenScene findings before changes
- OpenScene already has a durable-enough first integration seam: API creates a Redis FIFO job; a separate worker consumes it. This contract can stay unchanged.
- The existing worker was an FFmpeg demo renderer and did not call a model server.
- The UI expected `GET /api/v1/jobs/{id}/result`, but the API did not implement that route. Added a session-protected MP4 endpoint.
- The API health response did not identify the configured inference backend. Added `inference_backend`.
- The queue has no distributed lease/recovery mechanism. A worker crash after BLPOP can strand a job; this remains a known MVP limitation.
- Per-session admission counters are not atomic and remain a production hardening item.
- Job progress from the new polling adapter is deliberately indeterminate until completion. Do not display fabricated sampler progress.
- The current UI is intentionally kept independent of ComfyUI; only the worker talks to it.

## Integration implemented
- Added `INFERENCE_BACKEND=demo|comfyui` to the worker configuration.
- Added an HTTP ComfyUI adapter using the existing Redis FIFO job payload.
- Adapter sequence: health check → upload image → fill workflow JSON → POST `/prompt` → poll `/history/{prompt_id}` → fetch output via `/view` → store MP4 in shared media volume.
- Added a Wan 2.2 TI2V-5B I2V workflow template based on the public Motion Atlas graph structure.
- Added optional Cloudflare Access service-token headers or bearer-token header for a private ComfyUI gateway. Keep the ComfyUI origin private; do not publish port 8188.
- Added a session-protected result route and backend identification in health.
- Initial remote profile disables 720p pending GPU benchmarking. The initial aspect presets and frame count are provisional and must be validated against the chosen workflow/GPU.

## Risks to resolve before production
1. Validate the workflow node schema against the pinned ComfyUI build. In particular confirm Wan node availability, video output field naming and the output file type.
2. Add ComfyUI WebSocket tracking for true sampler-step progress and execution errors; the first adapter uses history polling and indeterminate progress.
3. Add job lease/ack semantics, retry policy, dead-letter handling and worker heartbeat.
4. Make quota admission atomic and add retention cleanup for uploads/results.
5. Add request authentication between API and GPU worker if the deployment has multiple tenants; keep provider credentials out of source control.
6. Add explicit cancellation semantics; current API only cancels queued jobs.
7. Pin ComfyUI commit, Python/PyTorch/CUDA versions, model hashes and workflow hash in the deployment manifest.
8. Review GPL-3.0 obligations for ComfyUI distribution separately from the Wan model licence. A remote service arrangement does not itself settle every licence question.

## Remote GPU architecture
OpenScene API + Redis remain in the control plane. The worker container runs in the same private network as the GPU ComfyUI service, or reaches it through a private authenticated tunnel. The public web/API tier must not expose ComfyUI directly. A provider-agnostic URL and optional access headers allow the first deployment to use a dedicated GPU Pod or equivalent persistent GPU instance. Serverless GPU is a later option only after cold-start, model-cache and execution-time behaviour are measured.

## Validation checklist
- [ ] Build API and worker images.
- [ ] Run local demo mode and verify upload → Redis FIFO → FFmpeg → authenticated MP4 result.
- [ ] Start pinned ComfyUI + model on remote GPU and manually execute the checked-in workflow.
- [ ] Verify worker-to-ComfyUI network path and authentication.
- [ ] Run one 480p I2V job; confirm prompt_id, output file, MP4 playback and model metadata.
- [ ] Repeat with portrait and square aspect presets.
- [ ] Record cold/warm generation time, peak VRAM, GPU type, workflow hash and failure reason.
- [ ] Test ComfyUI unavailable, OOM, timeout, malformed output and worker restart.
- [ ] Keep ComfyUI port private throughout.


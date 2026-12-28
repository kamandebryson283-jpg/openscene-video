# Reproducible GPU deployment

## Architecture
Keep public web/API/Redis separate from the private GPU worker. Never expose Redis or worker control ports publicly. Production should use private S3-compatible object storage and signed, short-lived download URLs rather than a shared local volume.

## Host prerequisites
- Linux x86_64, compatible NVIDIA driver, Docker Engine + Compose plugin
- NVIDIA Container Toolkit
- GPU memory sized for the exact pinned model/checkpoint and resolution
- Persistent model cache with sufficient disk

## Reproducibility
1. Pin worker base image by immutable digest.
2. Pin CUDA, PyTorch, Python dependencies and inference code commit.
3. Pin model repository revision and SHA-256 each checkpoint.
4. Record licence and permitted usage in model_manifest.yaml.
5. Run fixed benchmark pairs; save prompt, seed, parameters, model revision, latency, peak VRAM and output hash.
6. Promote the same tested container digest from staging to production.

## GPU smoke test
`docker run --rm --gpus all nvidia/cuda:12.4.1-base-ubuntu22.04 nvidia-smi`

## Model evaluation
Compare Wan 2.2 TI2V-5B and LTX-2.5 on the same 20 image/prompt pairs. Score source-image fidelity, identity drift, motion coherence, prompt adherence, time, peak VRAM and failures. Choose by measured results.

## Current limitation
The local Docker profile ships an explicit FFmpeg demo renderer to validate upload → queue → worker → MP4 delivery without GPU. It is not AI inference. A production Wan/LTX worker image is not yet included; it requires a sponsored GPU, a verified model licence and pinned inference workflow.

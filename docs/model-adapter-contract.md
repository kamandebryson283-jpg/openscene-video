# Model adapter contract

Every model adapter implements `VideoModelAdapter.generate(request, output_path)`.

Required production checks:
- checkpoint and dependency licence recorded in `model_registry`;
- model revision pinned by immutable commit/hash;
- input/output shape and supported duration validated before scheduling;
- no external network access from inference container unless explicitly required;
- GPU memory preflight and graceful OOM handling;
- deterministic seed recorded where supported;
- generated MP4 validated by `ffprobe` before marking completed.

Initial evaluation: Wan 2.2 TI2V-5B vs LTX-2.5 on a fixed test set of 20 images/prompts. Compare identity preservation, motion quality, failure rate, VRAM, generation time and cost per successful clip. Do not select a production checkpoint solely by model name.

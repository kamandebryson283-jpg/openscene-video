# GPU worker contract

The worker is intentionally not enabled until sponsored GPU capacity is available. A production worker must:

1. Claim one job atomically from `openscene:jobs:fifo`.
2. Mark it `preparing` / `running` with a lease and heartbeat.
3. Validate the image path and load the approved model adapter.
4. Generate frames with the selected checkpoint and approved settings.
5. Encode and validate MP4 with FFmpeg.
6. Store result privately, update job state and decrement session counters.
7. Retry transient failures safely; never retry invalid prompts/uploads indefinitely.

Do not expose this worker to the public network. See `docs/model-adapter-contract.md`.

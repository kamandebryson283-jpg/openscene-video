# OpenScene Video — implementation backlog

Priority legend: P0 launch blocker, P1 important, P2 later.

## Epic A — product and UX
- [ ] P0 Single-page image-to-video workflow
- [ ] P0 Responsive mobile/desktop layout
- [ ] P0 Prompt editor with examples and validation
- [ ] P0 Upload progress and clear error states
- [ ] P0 Queue status, cancel queued job, preview and download
- [ ] P1 Scene sequence workspace
- [ ] P1 Local browser project persistence
- [ ] P1 Reusable character reference profile

## Epic B — API and anonymous sessions
- [x] P0 FastAPI service scaffold
- [x] P0 Image validation and re-encoding
- [x] P0 Anonymous session cookie
- [x] P0 Job submission/status/cancellation contract
- [ ] P0 Atomic per-session limits and enqueue/position operations
- [ ] P0 PostgreSQL migrations and durable job metadata
- [ ] P0 Signed download URL endpoint
- [ ] P1 SSE/WebSocket progress events
- [ ] P1 Abuse controls and adaptive CAPTCHA

## Epic C — queue and workers
- [x] P0 Redis FIFO integration scaffold
- [ ] P0 Atomic claim and lease renewal
- [ ] P0 Worker heartbeat and health-based scheduling
- [ ] P0 Retry policy, dead-letter queue and idempotency
- [ ] P0 Worker cancellation and crash recovery
- [ ] P0 GPU memory preflight and model warm-up
- [ ] P1 Multi-GPU worker pool

## Epic D — inference and media
- [x] P0 Model adapter interface
- [ ] P0 Verify model/checkpoint licence
- [ ] P0 Deploy first sponsored GPU worker
- [ ] P0 Integrate Wan 2.2 TI2V-5B
- [ ] P0 FFmpeg H.264 MP4 pipeline and ffprobe validation
- [ ] P0 20-case quality and performance benchmark
- [ ] P1 LTX-2.5 adapter and comparison
- [ ] P1 Character consistency evaluation
- [ ] P2 First/last-frame conditioning and multi-scene continuity

## Epic E — operations and privacy
- [ ] P0 Object storage lifecycle deletion
- [ ] P0 Privacy notice and retention disclosure
- [ ] P0 Structured logs, metrics and alerting
- [ ] P0 Backups and restore test for metadata
- [ ] P0 Security tests for cross-session access
- [ ] P1 Public status page and capacity indicator
- [ ] P1 GPU sponsorship / research compute application pack

## Release gates
1. Local API + queue integration tests pass.
2. A provisioned GPU worker generates and validates one MP4 end-to-end.
3. Two independent anonymous sessions cannot access each other's uploads/jobs/results.
4. Worker restart does not lose queued jobs.
5. Expired media is deleted automatically.
6. Public deployment has documented GPU funding/capacity and model licence approval.

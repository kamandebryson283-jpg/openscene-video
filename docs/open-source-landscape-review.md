# Open-source landscape review (2026-12-28)

This is a lightweight architecture review, not a security audit or full code audit. Public repository metadata and project documentation were checked.

## Closest projects

| Project | What it demonstrates | OpenScene takeaway |
|---|---|---|
| [motion-atlas](https://github.com/OsamaAnsar/motion-atlas) | Wan 2.2 TI2V-5B, ComfyUI, Next.js + FastAPI, FIFO queue, progress/telemetry, GPU-less demo mode | Closest architectural match. Study its honest demo mode, real progress telemetry and GPU metrics before building those features independently. |
| [nifty-vid](https://github.com/IgorCSIS/nifty-vid) | No-signup image-to-video front end, static Astro app, Cloudflare Worker proxy, public Hugging Face Space inference, MIT app licence | Demonstrates the simplest no-account UX. Weakness: public shared Space availability/queue is an external dependency and not controlled by OpenScene. |
| [openvideo-studio](https://github.com/melayyoub/openvideo-studio) | Reproducible local ComfyUI bundle, pinned custom nodes, Wan/LTX model manifest, OS/GPU-specific install paths | Borrow version pinning, model manifests, reproducible installer and GPU backend detection. |
| [open-canvas](https://github.com/neoKode1/open-canvas) | Visual scene graph over ComfyUI API; prompts, references and model nodes; JSON project state | Future multi-scene editor inspiration. Keep the first OpenScene workflow much simpler than a node canvas. |
| [ComfyUI](https://github.com/Comfy-Org/ComfyUI) | Modular inference engine with broad video model/workflow support and API | Prefer integrating through a pinned ComfyUI workflow initially rather than implementing model internals ourselves. Check GPL-3.0 obligations before bundling/distributing ComfyUI. |
| [Loomance releases](https://github.com/loomance/loomance-releases) | Free local Wan 2.2 desktop UX, stable-scene and first/last-frame modes | First/last-frame conditioning and easy setup are strong UX ideas; source code is not public, so not a code base to reuse. |

## Hugging Face model findings

### Wan-AI/Wan2.2-TI2V-5B
- Model card declares Apache-2.0.
- Unified text+image-to-video model; 720p/24fps supported.
- Official inference instructions show single-GPU generation and identify 24 GB VRAM (e.g. RTX 4090) for the documented 720p path with CPU offload options.
- Repository is large (about 34.2 GB on the Hub at time of review); do not download model weights into the web/API image.
- Good baseline candidate for a sponsored GPU worker, subject to a reproducible benchmark.

### Wan-AI/Wan2.2-I2V-A14B
- Dedicated image-to-video model; higher-capacity alternative.
- More demanding deployment. Do not make this the MVP default.

### Lightricks/LTX-2.5
- Model card describes open weights, self-hosting and native multishot generation.
- Community licence is conditional: the public model card describes free production use under $10M annual revenue and paid commercial terms above that threshold; read the full licence and any fine-tune transfer terms before use.
- Evaluate against Wan on identical reference-image prompts. LTX multishot may be especially relevant to consistent multi-scene films.

## Recommended product differentiation

Do not compete on “yet another prompt box”. Build around:
1. Character bible: reusable identity reference, wardrobe, palette and negative constraints.
2. Scene continuity: reuse character and style references across numbered scenes.
3. First/last frame chaining and optional extraction of previous clip's final frame.
4. Honest queue and GPU telemetry: real state, no fabricated percentage or ETA.
5. One-click simplicity for non-technical users; advanced model settings hidden by default.
6. Model-agnostic adapter with benchmarked workflows, not a model-name dropdown.
7. Transparent free capacity policy and graceful queue throttling.

## Licensing and reuse

- Wan TI2V-5B model card states Apache-2.0; retain notices and verify exact repository files.
- LTX-2.5 has a separate community licence; review the complete terms.
- ComfyUI repository is GPL-3.0; if distributing a combined/modified ComfyUI product, obtain legal review of obligations. Calling a separately deployed ComfyUI API is architecturally different from copying its code, but deployment details still matter.
- NiftyVid MIT and open-canvas MIT app code may be studied/reused under their notices; inspect dependency and model licences separately.
- This review does not establish that every dependency, workflow node or checkpoint is commercially unrestricted.

## Next technical actions

- [ ] Inspect motion-atlas workflow, job schema and ComfyUI integration in depth.
- [ ] Add explicit worker adapter that submits a pinned ComfyUI API workflow and maps actual progress events to OpenScene job states.
- [ ] Add model manifest with repo ID, immutable revision, licence URL, file hashes, VRAM target and benchmark score.
- [ ] Run 20-prompt benchmark for Wan TI2V-5B and LTX-2.5 on sponsored GPU.
- [ ] Build character-reference and scene-chain workflow only after the baseline pipeline is stable.

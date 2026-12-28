from __future__ import annotations

import hashlib
import io
import json
import os
import secrets
import time
import uuid
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, Field
from redis import Redis
from redis.exceptions import RedisError

APP_ENV = os.getenv("APP_ENV", "development")
STORAGE = Path(os.getenv("STORAGE_DIR", "/tmp/openscene-media"))
STORAGE.mkdir(parents=True, exist_ok=True)
MAX_UPLOAD = int(os.getenv("MAX_UPLOAD_MB", "15")) * 1024 * 1024
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
QUEUE_KEY = "openscene:jobs:fifo"
INFERENCE_BACKEND = os.getenv("INFERENCE_BACKEND", "demo")

app = FastAPI(title="OpenScene Video API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:3000").split(","),
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "X-Session-Token"],
)


def redis_client() -> Redis:
    return Redis.from_url(REDIS_URL, decode_responses=True, socket_connect_timeout=1)


def session_id(request: Request, response: Response) -> str:
    token = request.cookies.get("openscene_session")
    if not token or len(token) < 32:
        token = secrets.token_urlsafe(32)
        response.set_cookie(
            "openscene_session", token, httponly=True, secure=APP_ENV == "production",
            samesite="lax", max_age=7 * 24 * 3600, path="/"
        )
    return hashlib.sha256(token.encode()).hexdigest()[:32]


class JobRequest(BaseModel):
    image_id: str = Field(pattern=r"^upload_[a-f0-9]{32}$")
    prompt: str = Field(min_length=5, max_length=1500)
    model: Literal["auto", "wan22-ti2v-5b", "ltx"] = "auto"
    duration_seconds: int = Field(default=5, ge=3, le=5)
    aspect_ratio: Literal["16:9", "9:16", "1:1"] = "16:9"
    resolution: Literal["480p", "720p"] = "480p"
    seed: int = -1


@app.get("/api/v1/health")
def health():
    redis_ok = False
    try:
        redis_ok = bool(redis_client().ping())
    except RedisError:
        pass
    return {"status": "ok" if redis_ok else "degraded", "redis": redis_ok, "gpu_workers": 0, "inference_backend": INFERENCE_BACKEND}


@app.post("/api/v1/uploads")
async def upload_image(request: Request, response: Response, file: UploadFile = File(...)):
    sid = session_id(request, response)
    raw = await file.read(MAX_UPLOAD + 1)
    if len(raw) > MAX_UPLOAD:
        raise HTTPException(413, "Image exceeds the 15 MB upload limit")
    try:
        image = Image.open(io.BytesIO(raw))
        image.verify()
        image = Image.open(io.BytesIO(raw)).convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError):
        raise HTTPException(415, "Upload must be a valid PNG, JPEG or WEBP image")
    if image.width > 4096 or image.height > 4096:
        raise HTTPException(413, "Image dimensions must not exceed 4096 × 4096")
    upload_id = "upload_" + uuid.uuid4().hex
    path = STORAGE / f"{upload_id}.jpg"
    image.save(path, format="JPEG", quality=92, optimize=True)
    meta = {"id": upload_id, "session": sid, "path": str(path), "width": image.width, "height": image.height, "created": time.time()}
    (STORAGE / f"{upload_id}.json").write_text(json.dumps(meta))
    return {"image_id": upload_id, "width": image.width, "height": image.height, "status": "uploaded"}


@app.post("/api/v1/jobs", status_code=202)
def create_job(payload: JobRequest, request: Request, response: Response):
    sid = session_id(request, response)
    meta_path = STORAGE / f"{payload.image_id}.json"
    if not meta_path.exists():
        raise HTTPException(404, "Uploaded image not found or expired")
    meta = json.loads(meta_path.read_text())
    if meta["session"] != sid:
        raise HTTPException(403, "Upload belongs to another anonymous session")
    try:
        r = redis_client()
        active = int(r.get(f"openscene:session:{sid}:active") or 0)
        queued = int(r.get(f"openscene:session:{sid}:queued") or 0)
        if active >= 1 or queued >= 2:
            raise HTTPException(429, "Session queue limit reached. Please wait for an existing job.")
        job_id = "job_" + uuid.uuid4().hex
        job = {"job_id": job_id, "session": sid, "image_id": payload.image_id, **payload.model_dump(), "status": "queued", "created": time.time()}
        r.hset(f"openscene:job:{job_id}", mapping={k: json.dumps(v) if isinstance(v, (dict, list)) else str(v) for k, v in job.items()})
        r.rpush(QUEUE_KEY, job_id)
        r.incr(f"openscene:session:{sid}:queued")
        position = r.llen(QUEUE_KEY)
        return {"job_id": job_id, "status": "queued", "queue_position": position, "estimated_wait_seconds": None}
    except RedisError:
        raise HTTPException(503, "Queue is temporarily unavailable. Please retry shortly.")


@app.get("/api/v1/jobs/{job_id}")
def get_job(job_id: str, request: Request):
    sid_token = request.cookies.get("openscene_session", "")
    sid = hashlib.sha256(sid_token.encode()).hexdigest()[:32] if sid_token else ""
    try:
        data = redis_client().hgetall(f"openscene:job:{job_id}")
    except RedisError:
        raise HTTPException(503, "Queue is temporarily unavailable")
    if not data or data.get("session") != sid:
        raise HTTPException(404, "Job not found")
    return {k: v for k, v in data.items() if k not in {"session", "prompt", "image_id"}}


@app.get("/api/v1/jobs/{job_id}/result")
def get_job_result(job_id: str, request: Request):
    sid_token = request.cookies.get("openscene_session", "")
    sid = hashlib.sha256(sid_token.encode()).hexdigest()[:32] if sid_token else ""
    try:
        data = redis_client().hgetall(f"openscene:job:{job_id}")
    except RedisError:
        raise HTTPException(503, "Queue is temporarily unavailable")
    if not data or data.get("session") != sid:
        raise HTTPException(404, "Job not found")
    if data.get("status") != "completed":
        raise HTTPException(409, "Video is not ready")
    path = STORAGE / f"{job_id}.mp4"
    if not path.is_file():
        raise HTTPException(404, "Result file is unavailable")
    return FileResponse(path, media_type="video/mp4", filename=f"{job_id}.mp4")


@app.delete("/api/v1/jobs/{job_id}", status_code=202)
def cancel_job(job_id: str, request: Request):
    sid_token = request.cookies.get("openscene_session", "")
    sid = hashlib.sha256(sid_token.encode()).hexdigest()[:32] if sid_token else ""
    try:
        r = redis_client()
        key = f"openscene:job:{job_id}"
        data = r.hgetall(key)
        if not data or data.get("session") != sid:
            raise HTTPException(404, "Job not found")
        if data.get("status") != "queued":
            raise HTTPException(409, "Only queued jobs can be cancelled")
        r.lrem(QUEUE_KEY, 1, job_id)
        r.hset(key, "status", "cancelled")
        r.decrby(f"openscene:session:{sid}:queued", 1)
        return {"job_id": job_id, "status": "cancelled"}
    except RedisError:
        raise HTTPException(503, "Queue is temporarily unavailable")

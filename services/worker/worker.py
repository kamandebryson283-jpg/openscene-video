"""OpenScene FIFO worker with demo and remote ComfyUI inference backends."""
from __future__ import annotations
import json, os, subprocess, time, uuid
from pathlib import Path
import httpx
from redis import Redis
REDIS_URL=os.getenv("REDIS_URL","redis://redis:6379/0"); STORAGE=Path(os.getenv("STORAGE_DIR","/data/media"))
BACKEND=os.getenv("INFERENCE_BACKEND","demo").lower(); COMFYUI_URL=os.getenv("COMFYUI_URL","").rstrip("/")
WORKFLOW_PATH=Path(os.getenv("COMFYUI_WORKFLOW","/app/workflows/wan22_i2v.json"))
POLL_SECONDS=float(os.getenv("COMFYUI_POLL_SECONDS","2")); TIMEOUT_SECONDS=int(os.getenv("COMFYUI_TIMEOUT_SECONDS","1800"))
r=Redis.from_url(REDIS_URL,decode_responses=True); STORAGE.mkdir(parents=True,exist_ok=True)
def update(key,**values): r.hset(key,mapping={k:str(v) for k,v in values.items()})
def headers():
 h={}; cid=os.getenv("COMFYUI_ACCESS_CLIENT_ID"); secret=os.getenv("COMFYUI_ACCESS_CLIENT_SECRET")
 if cid and secret: h.update({"CF-Access-Client-Id":cid,"CF-Access-Client-Secret":secret})
 token=os.getenv("COMFYUI_BEARER_TOKEN")
 if token: h["Authorization"]=f"Bearer {token}"
 return h
def demo_render(job,key):
 meta=json.loads((STORAGE/f"{job['image_id']}.json").read_text()); output=STORAGE/f"{job['job_id']}.mp4"
 vf="scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,zoompan=z='min(zoom+0.0008,1.08)':d=125:s=1280x720:fps=25,format=yuv420p"
 update(key,status="encoding",progress="indeterminate",worker_mode="demo")
 subprocess.run(["ffmpeg","-y","-loop","1","-i",meta["path"],"-vf",vf,"-t",str(int(job.get("duration_seconds",5))),"-an","-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p",str(output)],check=True,capture_output=True,timeout=180)
 update(key,status="completed",progress="100",result=f"/api/v1/jobs/{job['job_id']}/result",result_mode="demo")
def build_workflow(job,image_name):
 if not WORKFLOW_PATH.is_file(): raise RuntimeError(f"Workflow missing: {WORKFLOW_PATH}")
 graph=json.loads(WORKFLOW_PATH.read_text()); graph["56"]["inputs"]["image"]=image_name; graph["6"]["inputs"]["text"]=job["prompt"]
 graph["7"]["inputs"]["text"]=os.getenv("COMFYUI_NEGATIVE_PROMPT","low quality, blurry, jpeg artifacts, watermark, text, distorted, deformed")
 seed=int(job.get("seed",-1)); graph["3"]["inputs"]["seed"]=seed if seed>=0 else int.from_bytes(os.urandom(4),"big")
 ratio=job.get("aspect_ratio","16:9")
 if job.get("resolution","480p")=="720p": raise RuntimeError("720p is disabled for first remote-GPU validation.")
 width,height={"16:9":(832,480),"9:16":(480,832),"1:1":(640,640)}[ratio]
 graph["55"]["inputs"].update({"width":width,"height":height,"length":max(49,min(81,int(job.get("duration_seconds",5))*16+1))})
 return graph
def comfy_render(job,key):
 if not COMFYUI_URL: raise RuntimeError("COMFYUI_URL is required for ComfyUI backend.")
 meta=json.loads((STORAGE/f"{job['image_id']}.json").read_text()); source=Path(meta["path"])
 with httpx.Client(base_url=COMFYUI_URL,headers=headers(),timeout=httpx.Timeout(connect=15,read=60,write=60,pool=15)) as client:
  client.get("/system_stats").raise_for_status(); update(key,status="preparing",progress="indeterminate",worker_mode="comfyui")
  with source.open("rb") as stream: up=client.post("/upload/image",files={"image":(source.name,stream,"image/jpeg")},data={"overwrite":"true"})
  up.raise_for_status(); image_name=up.json().get("name")
  if not image_name: raise RuntimeError("ComfyUI upload response omitted image name.")
  queued=client.post("/prompt",json={"prompt":build_workflow(job,image_name),"client_id":f"openscene-{uuid.uuid4().hex}"})
  queued.raise_for_status(); prompt_id=queued.json().get("prompt_id")
  if not prompt_id: raise RuntimeError(f"ComfyUI omitted prompt_id: {queued.text[:300]}")
  update(key,status="running",progress="indeterminate",provider_job_id=prompt_id,result_mode="ai",model="wan22-ti2v-5b")
  deadline=time.monotonic()+TIMEOUT_SECONDS
  while time.monotonic()<deadline:
   res=client.get(f"/history/{prompt_id}"); res.raise_for_status(); entry=res.json().get(prompt_id)
   if entry:
    status=entry.get("status",{})
    if status.get("status_str")=="error": raise RuntimeError(f"ComfyUI execution failed: {str(status.get('messages'))[:500]}")
    found=None
    for node in entry.get("outputs",{}).values():
     for group in ("videos","gifs","images"):
      items=node.get(group,[]) if isinstance(node,dict) else []
      if items: found=items[0]; break
     if found: break
    if found:
     media=client.get("/view",params={"filename":found["filename"],"subfolder":found.get("subfolder",""),"type":found.get("type","output")}); media.raise_for_status()
     output=STORAGE/f"{job['job_id']}.mp4"; output.write_bytes(media.content)
     if output.stat().st_size<1024: raise RuntimeError("ComfyUI returned an unexpectedly small result.")
     update(key,status="completed",progress="100",result=f"/api/v1/jobs/{job['job_id']}/result",result_mode="ai",model="wan22-ti2v-5b"); return
   time.sleep(POLL_SECONDS)
  raise TimeoutError(f"ComfyUI job {prompt_id} exceeded {TIMEOUT_SECONDS}s.")
print(f"OpenScene worker online; inference_backend={BACKEND}",flush=True)
while True:
 item=r.blpop("openscene:jobs:fifo",timeout=5)
 if not item: continue
 jid=item[1]; key=f"openscene:job:{jid}"; job=r.hgetall(key)
 if not job: continue
 sid=job["session"]; update(key,status="running",progress="indeterminate",worker_mode=BACKEND)
 r.decrby(f"openscene:session:{sid}:queued",1); r.incr(f"openscene:session:{sid}:active",1)
 try:
  if BACKEND=="comfyui": comfy_render(job,key)
  elif BACKEND=="demo": demo_render(job,key)
  else: raise RuntimeError(f"Unsupported inference backend: {BACKEND}")
 except Exception as exc: update(key,status="failed",error=str(exc)[:500],progress="0"); print(f"Job {jid} failed: {exc}",flush=True)
 finally: r.decrby(f"openscene:session:{sid}:active",1)

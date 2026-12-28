import json, os, subprocess
from pathlib import Path
from redis import Redis
r=Redis.from_url(os.getenv("REDIS_URL","redis://redis:6379/0"),decode_responses=True)
root=Path(os.getenv("STORAGE_DIR","/data/media")); root.mkdir(parents=True,exist_ok=True)
print("OpenScene demo worker online",flush=True)
while True:
 item=r.blpop("openscene:jobs:fifo",timeout=5)
 if not item: continue
 jid=item[1]; key=f"openscene:job:{jid}"; job=r.hgetall(key)
 if not job: continue
 sid=job["session"]; r.hset(key,mapping={"status":"running","progress":"5","worker_mode":"demo"})
 r.decrby(f"openscene:session:{sid}:queued",1); r.incr(f"openscene:session:{sid}:active")
 try:
  meta=json.loads((root/f"{job['image_id']}.json").read_text()); source=Path(meta["path"]); out=root/f"{jid}.mp4"
  vf="scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,zoompan=z='min(zoom+0.0008,1.08)':d=125:s=1280x720:fps=25,format=yuv420p"
  r.hset(key,mapping={"status":"encoding","progress":"25"})
  subprocess.run(["ffmpeg","-y","-loop","1","-i",str(source),"-vf",vf,"-t",str(int(job.get("duration_seconds",5))),"-an","-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p",str(out)],check=True,capture_output=True)
  r.hset(key,mapping={"status":"completed","progress":"100","result":f"/media/{jid}.mp4","result_mode":"demo"})
 except Exception as e: r.hset(key,mapping={"status":"failed","error":str(e)[:500],"progress":"0"})
 finally: r.decrby(f"openscene:session:{sid}:active",1)

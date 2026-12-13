"""Run --once to drain queued jobs, or poll continually with bounded source refresh."""
from pathlib import Path
import argparse,json,sys,time
from datetime import timedelta
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select
from app.db import prepare,ROOT,RUNTIME,Session
from app.models import Job,now
from app.pipeline import run_one,enqueue


def main():
    p=argparse.ArgumentParser();p.add_argument('--once',action='store_true');p.add_argument('--interval',type=int,default=10)
    args=p.parse_args();prepare();last_refresh=0
    while True:
        # Interrupted workers leave a durable job; reclaim after a 15-minute lease.
        with Session.begin() as s:
            for j in s.scalars(select(Job).where(Job.status=='running',Job.started_at<now()-timedelta(minutes=15)).with_for_update(skip_locked=True)):
                j.status='queued';j.error='Previous worker lease expired; safe idempotent retry.'
        if not args.once and time.monotonic()-last_refresh>=600:
            config=ROOT/'public_sources.json'
            if config.exists():
                with Session.begin() as s:
                    for url in json.loads(config.read_text()):
                        if not s.scalar(select(Job).where(Job.kind=='collect',Job.status.in_(['queued','running']),Job.payload['url'].as_string()==url)):
                            enqueue(s,'collect',{'url':url})
            last_refresh=time.monotonic()
        if run_one():continue
        if args.once:break
        time.sleep(max(1,min(args.interval,60)))


if __name__=='__main__':main()

"""Enqueue configured allowlisted sources, then process them with the same durable worker."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.db import prepare,ROOT,Session
from app.pipeline import enqueue,run_one
from app.models import Job

prepare();ids=[]
with Session.begin() as s:
    for url in json.loads((ROOT/'public_sources.json').read_text()):ids.append(enqueue(s,'collect',{'url':url}).id)
while run_one():pass
with Session() as s:
    results=[{'job_id':i,'status':s.get(Job,i).status,'result':s.get(Job,i).result,'error':s.get(Job,i).error} for i in ids]
print(json.dumps(results,indent=2))
record=ROOT/'evidence/verification.json'
existing=json.loads(record.read_text()) if record.exists() else {}
existing['live_source_refresh']=results
record.write_text(json.dumps(existing,indent=2))

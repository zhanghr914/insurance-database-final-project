"""Acquire bounded public CDC article corpus; preserve bytes and extraction lineage."""
from pathlib import Path
import json,hashlib,re,time,sys
from datetime import datetime,timezone
from urllib.parse import urljoin,urlsplit,urlunsplit
from concurrent.futures import ThreadPoolExecutor
import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader

BASE=Path(__file__).resolve().parents[1]
ROOT=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else BASE/'fresh_collection'
if ROOT.exists() and any(ROOT.iterdir()):raise SystemExit('Destination must be new or empty; frozen submission is never overwritten')
for rel in ['lake/raw/web','lake/curated','lake/metadata']:(ROOT/rel).mkdir(parents=True,exist_ok=True)
seeds={
 'diabetes':['https://www.cdc.gov/diabetes/about/index.html','https://www.cdc.gov/diabetes/signs-symptoms/index.html','https://www.cdc.gov/diabetes/risk-factors/index.html'],
 'respiratory':['https://www.cdc.gov/asthma/about/index.html','https://www.cdc.gov/copd/about/index.html','https://www.cdc.gov/asthma/triggers/index.html'],
 'lifestyle':['https://www.cdc.gov/physical-activity-basics/about/index.html','https://www.cdc.gov/obesity/about/index.html','https://www.cdc.gov/tobacco/about/index.html']}
prefixes={'diabetes':('/diabetes/',),'respiratory':('/asthma/','/copd/'),'lifestyle':('/physical-activity-basics/','/obesity/','/tobacco/')}
def canonical(u):
 p=urlsplit(u); return urlunsplit((p.scheme,p.netloc,p.path,'',''))
def fetch(u):
 try:
  r=requests.get(u,timeout=35)
  r.raise_for_status();s=BeautifulSoup(r.content,'html.parser')
  main=s.select_one('main') or s.select_one('article')
  if not main:return None
  links=[canonical(urljoin(r.url,a['href'])) for a in s.select('a[href]')]
  title=s.find('h1'); title=title.get_text(' ',strip=True) if title else ''
  content=s.select_one('.cdc-dfe-body') or main
  for x in content.select('script,style,nav,footer,header,.cdc-page-options,.cdc-dfe-body__right,.cdc-dfe-body__left,.cdc-dfe-body__bottom,.cdc-dfe-body__right-rail,.cdc-dfe-body__left-rail,.cdc-dfe-body__related,.cdc-dfe-body__sources'):
   x.decompose()
  # Paragraphs/list items/headings preserve article substance without site navigation.
  parts=[]
  for x in content.select('h2,h3,p,li'):
   if x.find_parent('li') is not None:continue
   t=re.sub(r'\s+',' ',x.get_text(' ',strip=True))
   if len(t)>25 and not re.match(r'^(Keep Reading|For Everyone|Read more|Learn more|Related pages|Content Source|Page last)',t):parts.append(t)
  txt='\n\n'.join(dict.fromkeys(parts))
  if len(txt.split())<100:return None
  return {'url':canonical(r.url),'title':title,'html':r.content,'text':txt,'links':links,'http_last_modified':r.headers.get('Last-Modified')}
 except Exception as e:
  return {'failed_url':u,'error':str(e)}
manifest=[];docs=[];fails=[];seen=set();hashes=set()
for topic,initial in seeds.items():
 queue=list(initial);count=0
 while queue and count<14:
  batch=[u for u in queue[:12] if u not in seen];queue=queue[12:]
  if not batch:continue
  seen.update(batch)
  with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(fetch,batch))
  for obj in results:
   if obj is None:continue
   if 'error' in obj:fails.append(obj);continue
   for u in obj['links']:
    p=urlsplit(u)
    if p.netloc=='www.cdc.gov' and p.path.startswith(prefixes[topic]) and p.path.endswith('.html') and not any(v in p.path for v in ['/es/','/media/','/data/','/statistics/','/site.html','/hcp/']):
     if u not in seen and u not in queue:queue.append(u)
   digest=hashlib.sha256(obj['text'].encode()).hexdigest()
   if digest in hashes or count>=14:continue
   hashes.add(digest);i=f'CDC-{len(docs)+1:03d}';rel=f'lake/raw/web/{i}.html'
   (ROOT/rel).write_bytes(obj['html']); textpath=f'lake/curated/{i}.txt';(ROOT/textpath).write_text(obj['text'])
   rec={'document_id':i,'topic_label':topic,'label_basis':'publisher URL family; weak editorial routing label, not clinical truth','title':obj['title'],'url':obj['url'],'raw_path':rel,'text_path':textpath,'sha256':hashlib.sha256(obj['html']).hexdigest(),'text_sha256':digest,'bytes':len(obj['html']),'words':len(obj['text'].split()),'retrieved_at':datetime.now(timezone.utc).isoformat(),'http_last_modified':obj['http_last_modified']}
   manifest.append(rec);docs.append({**rec,'text':obj['text']});count+=1
 print(topic,count,flush=True)
import shutil
for rel in ['inherited/lake/documents/svi2022_documentation.pdf','inherited/lake/curated/svi_document_text.txt']:
 target=ROOT/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(BASE/rel,target)
pdf=ROOT/'inherited/lake/documents/svi2022_documentation.pdf'
for i,p in enumerate(PdfReader(pdf).pages,1):
 t=p.extract_text()
 if len(t.split())>=60:
  docs.append({'document_id':f'SVI-P{i:02d}','topic_label':'methodology','label_basis':'Part II methodology; unsupervised analysis only','title':f'SVI 2022 methodology page {i}','url':'https://svi.cdc.gov/map/data/docs/SVI2022Documentation_5.17.2024.pdf','raw_path':'inherited/lake/documents/svi2022_documentation.pdf','text_path':'inherited/lake/curated/svi_document_text.txt','text':t,'words':len(t.split()),'source_group':'SVI2022'})
(ROOT/'lake/metadata/corpus_manifest.json').write_text(json.dumps(manifest,indent=2))
(ROOT/'lake/metadata/acquisition_failures.json').write_text(json.dumps(fails,indent=2))
(ROOT/'lake/curated/documents.json').write_text(json.dumps(docs,indent=2))
print('Total',len(docs),'CDC',len(manifest),flush=True)

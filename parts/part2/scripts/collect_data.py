from pathlib import Path
import urllib.request, urllib.parse, json, csv, io, hashlib
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor

import sys
ROOT=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'fresh_collection'
for d in ['sql','model','lake/raw','lake/curated','lake/documents','lake/metadata','scripts','evidence','report']:
    (ROOT/d).mkdir(parents=True,exist_ok=True)
where="locationabbr in ('NY','GA','AL') AND yearstart between '2019' and '2022' AND questionid in ('DIA01','COPD01','AST02','NPW14','NPW06','TOB04','MEN02') AND stratificationid1='OVR' AND datavaluetypeid in ('CRDPREV','AGEADJPREV')"
url='https://data.cdc.gov/resource/hksd-2xuw.json?'+urllib.parse.urlencode({'$where':where,'$order':'locationid,yearstart,questionid,datavaluetypeid','$limit':'5000'})
jobs=[('raw/cdi_2019_2022.json',url,'CDC CDI','Structured observations in JSON','Selected states and seven chronic disease or risk indicators; overall adult estimates; crude and age adjusted retained separately.'),
('metadata/cdi_source_metadata.json','https://data.cdc.gov/api/views/hksd-2xuw.json','CDC CDI','JSON metadata','Source definitions and dataset metadata.')]
for state in ['Alabama','Georgia','NewYork']:
    jobs.append((f'raw/svi2022_{state}_county.csv',f'https://svi.cdc.gov/Documents/Data/2022/csv/states_counties/{state}_county.csv','CDC ATSDR SVI','Structured CSV','All counties in this state; nationally contextualized interpretation must follow the source ranking universe.'))
jobs += [('documents/svi2022_documentation.pdf','https://svi.cdc.gov/map/data/docs/SVI2022Documentation_5.17.2024.pdf','CDC ATSDR SVI','Unstructured PDF documentation','SVI variable definitions, missing values, ranking and ACS period.')]
def get(job):
    rel,url,source,kind,scope=job
    req=urllib.request.Request(url,headers={'User-Agent':'InsuranceEnterpriseCourseProject/2.0'})
    with urllib.request.urlopen(req,timeout=60) as r:
        b=r.read(); ct=r.headers.get('Content-Type',''); last=r.headers.get('Last-Modified','')
    if rel.endswith('.pdf'): assert b.startswith(b'%PDF'),rel
    elif rel.endswith('.json'): json.loads(b)
    elif rel.endswith('.csv'): assert b'FIPS' in b[:5000],rel
    (ROOT/'lake'/rel).write_bytes(b)
    return dict(path=rel,url=url,source=source,format=kind,scope=scope,retrieved_at=datetime.now(timezone.utc).isoformat(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),content_type=ct,http_last_modified=last)
with ThreadPoolExecutor(max_workers=4) as pool: manifest=list(pool.map(get,jobs))
(ROOT/'lake/metadata/source_manifest.json').write_text(json.dumps(manifest,indent=2))
r=json.loads((ROOT/'lake/raw/cdi_2019_2022.json').read_text())
assert len(r)<5000
fields=['locationid','locationabbr','locationdesc','yearstart','yearend','questionid','question','topic','datasource','datavaluetypeid','datavaluetype','datavalueunit','datavalue','lowconfidencelimit','highconfidencelimit','datavaluefootnote','stratificationcategoryid1','stratificationid1']
with (ROOT/'lake/curated/cdi_observations.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(r)
svi=[]
for state in ['Alabama','Georgia','NewYork']:
    for i,row in enumerate(csv.DictReader(io.StringIO((ROOT/f'lake/raw/svi2022_{state}_county.csv').read_text(encoding='utf-8-sig'))),2):
        if row['FIPS'].zfill(5) in ['01073','13121','36001']:
            row['_source_file']=f'raw/svi2022_{state}_county.csv';row['_source_line']=i;svi.append(row)
assert len(svi)==3
sf=['FIPS','ST','STATE','ST_ABBR','COUNTY','LOCATION','E_TOTPOP','EP_POV150','EP_UNEMP','EP_AGE65','RPL_THEMES','_source_file','_source_line']
with (ROOT/'lake/curated/svi_selected_counties.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=sf,extrasaction='ignore');w.writeheader();w.writerows(svi)
summary={'cdi_rows':len(r),'cdi_questions':sorted({x['questionid'] for x in r}),'cdi_missing_values':sum('datavalue' not in x for x in r),'svi_counties':[{k:x.get(k) for k in sf} for x in svi], 'scope':'Small demonstrator; no disease prediction or individual health inference. SVI uses ACS 2018-2022; CDI years are retained separately. County context and state prevalence are not interchangeable.'}
(ROOT/'evidence/data_profile.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
print('Files downloaded',len(manifest),'bytes',sum(x['bytes'] for x in manifest))

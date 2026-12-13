from pathlib import Path
import re,json,csv,html
ROOT=Path(__file__).resolve().parents[1]
def parts(s):
    arr=[];start=0;depth=0;quoted=False;i=0
    while i<len(s):
        c=s[i]
        if c=="'":
            if quoted and i+1<len(s) and s[i+1]=="'":i+=2;continue
            quoted=not quoted
        elif not quoted:
            if c=='(':depth+=1
            if c==')':depth-=1
            if c==',' and depth==0:arr.append(s[start:i].strip());start=i+1
        i+=1
    arr.append(s[start:].strip());return arr
tables=[]
for path in [ROOT/'sql/01_insurance_core.sql',ROOT/'sql/02_hybrid_extension.sql']:
 for schema,name,body in re.findall(r'CREATE TABLE (\w+)\.(\w+) \((.*?)\n\);',path.read_text(),re.S):
    cols=[];fks=[];keys=[]
    for p in parts(body):
        p=re.sub(r'--[^\n]*','',p).strip()
        if not p:continue
        if p.startswith(('CONSTRAINT','PRIMARY','UNIQUE','FOREIGN','CHECK')):
            keys.append(p)
            m=re.search(r'FOREIGN KEY\s*\(([^)]+)\)\s*REFERENCES\s+(\w+\.\w+)\s*\(([^)]+)\)',p,re.I)
            if m:fks.append(dict(columns=m[1].replace(' ','').split(','),target=m[2],target_columns=m[3].replace(' ','').split(',')))
            continue
        m=re.match(r'(\w+)\s+(.+)',p,re.S)
        if not m:continue
        col,rest=m.groups();typ=re.split(r'\s+(?:NOT NULL|NULL|PRIMARY|REFERENCES|UNIQUE|DEFAULT|CHECK)\b',rest,1,flags=re.I)[0].strip()
        nullable=not ('NOT NULL' in rest or 'PRIMARY KEY' in rest)
        ispk='PRIMARY KEY' in rest
        if ispk:keys.append('PRIMARY KEY ('+col+')')
        m=re.search(r'REFERENCES\s+(\w+\.\w+)(?:\s*\(([^)]+)\))?',rest)
        if m:
            target=m[1];targetcol=m[2] if m[2] else {'lake.data_source':'source_id','lake.dataset':'dataset_id','lake.data_asset':'asset_id','lake.geography':'geo_id','lake.indicator':'indicator_id','insurance.product_plan':'product_plan_id','insurance.account':'account_id','insurance.claim_document':'claim_document_id'}[target]
            fks.append(dict(columns=[col],target=target,target_columns=[targetcol]))
        cols.append(dict(name=col,type=typ,nullable=nullable,definition=p))
    pk=set()
    for k in keys:
        m=re.search(r'PRIMARY KEY\s*\(([^)]+)\)',k)
        if m:pk.update(x.strip() for x in m[1].split(','))
    for c in cols:
        c['pk']=c['name'] in pk
        if c['pk']:c['nullable']=False
    tables.append(dict(schema=schema,name=name,qualified=schema+'.'+name,columns=cols,foreign_keys=fks,constraints=keys))
assert len(tables)==63
(ROOT/'model/logical_model.json').write_text(json.dumps(tables,indent=2))
with (ROOT/'model/data_dictionary.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['schema','table','column','PostgreSQL type','nullable','primary key','definition'])
    for t in tables:
        for c in t['columns']:w.writerow([t['schema'],t['name'],c['name'],c['type'],c['nullable'],c['pk'],c['definition']])
dbml=['Project insurance_project2 {','  database_type: \'PostgreSQL\'','  Note: \'51 inherited business tables and 12 hybrid extensions. Authoritative executable constraints are in sql files.\'','}']
for t in tables:
    dbml.append('Table '+t['qualified']+' {')
    for c in t['columns']:
        typ=c['type'].lower().replace(' without time zone','')
        attrs=[]
        if c['pk'] and sum(x['pk'] for x in t['columns'])==1:attrs.append('pk')
        if re.search(r'\bUNIQUE\b',c['definition']):attrs.append('unique')
        if not c['nullable']:attrs.append('not null')
        dbml.append('  '+c['name']+' '+typ+(' ['+', '.join(attrs)+']' if attrs else ''))
    indexes=[]
    for k in t['constraints']:
        m=re.search(r'(PRIMARY KEY|UNIQUE)\s*\(([^)]+)\)',k)
        if m and (m[1]=='UNIQUE' or ',' in m[2]):indexes.append('    ('+m[2]+') ['+('pk' if m[1]=='PRIMARY KEY' else 'unique')+']')
    if indexes:dbml.extend(['  indexes {']+indexes+['  }'])
    dbml.append('}')
for t in tables:
    for k in t['foreign_keys']:
        def field(cs):return cs[0] if len(cs)==1 else '('+', '.join(cs)+')'
        dbml.append(f"Ref: {t['qualified']}.{field(k['columns'])} > {k['target']}.{field(k['target_columns'])}")
(ROOT/'model/Insurance_Hybrid_Model.dbml').write_text('\n'.join(dbml))
def dot(subset,title,detail=True):
    names={t['qualified'] for t in subset};ls=['digraph G {','graph [rankdir=LR,bgcolor="white",nodesep=0.3,ranksep=0.8,pad=0.3,label="'+title+'",labelloc=t,fontname="Arial",fontsize=20];','node [shape=plain,fontname="Arial"];','edge [color="#64748b",arrowsize=0.65,fontname="Arial",fontsize=9];']
    for t in subset:
        color='#dbeafe' if t['schema']=='lake' else '#dcfce7'
        body='<TR><TD BGCOLOR="'+color+'"><B>'+t['qualified']+'</B></TD></TR>'
        if detail:
            for c in t['columns']:body+='<TR><TD ALIGN="LEFT">'+html.escape(('PK ' if c['pk'] else '')+c['name']+' : '+c['type'].lower()+(' ?' if c['nullable'] else ''))+'</TD></TR>'
        ls.append('"'+t['qualified']+'" [label=<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="5">'+body+'</TABLE>>];')
    for t in subset:
        for k in t['foreign_keys']:
            if k['target'] in names:ls.append('"'+k['target']+'" -> "'+t['qualified']+'" [label="'+','.join(k['columns'])+'",arrowhead=crow,arrowtail=tee,dir=both];')
    return '\n'.join(ls+['}'])
(ROOT/'model/full_model.dot').write_text(dot(tables,'Insurance enterprise hybrid logical model'))
ext=[t for t in tables if t['schema']=='lake' or t['name'] in ['product_plan','account','claim','claim_document']]
(ROOT/'model/hybrid_extension.dot').write_text(dot(ext,'Hybrid data extension and insurance integration'))
htmlout=['<!doctype html><html lang="en"><meta charset="utf-8"><title>Insurance enterprise logical model</title><style>body{font:16px system-ui;max-width:1100px;margin:40px auto;padding:20px;color:#172033}table{border-collapse:collapse;width:100%;margin-bottom:16px}td,th{border:1px solid #cbd5e1;padding:8px;text-align:left}th{background:#e2e8f0}section{margin:40px 0}a{color:#164e9b}code{font-size:14px}nav{columns:3}h1,h2{color:#000}</style><h1>Insurance enterprise hybrid logical model</h1><p>PostgreSQL on Supabase. 51 insurance business tables and 12 hybrid data tables. PK and FK relationships are listed explicitly. Question marks in diagrams indicate nullable attributes. Crow endpoints indicate many children; actual minimum participation is governed by constraints and business rules. See SQL for exclusion constraints, triggers and access control.</p><p><a href="hybrid_extension.svg">Hybrid extension ER diagram</a> | <a href="full_model.svg">Complete ER diagram</a> | <a href="architecture.svg">Reference architecture</a></p><nav>']
for t in tables:htmlout.append(f'<a href="#{t["qualified"]}">{t["qualified"]}</a><br>')
htmlout.append('</nav>')
for t in tables:
    htmlout.append(f'<section id="{t["qualified"]}"><h2>{t["qualified"]}</h2><table><tr><th>Column</th><th>Type</th><th>Nullable</th><th>Key</th></tr>')
    for c in t['columns']:htmlout.append('<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in [c['name'],c['type'],c['nullable'],'PK' if c['pk'] else ''])+'</tr>')
    htmlout.append('</table><p>Foreign keys</p><ul>')
    for k in t['foreign_keys']:htmlout.append('<li>'+html.escape(', '.join(k['columns']))+' → <a href="#'+k['target']+'">'+k['target']+'</a> ('+html.escape(', '.join(k['target_columns']))+')</li>')
    htmlout.append('</ul><p>Table constraints</p><pre style="white-space:pre-wrap">'+html.escape('\n'.join(t['constraints']))+'</pre></section>')
htmlout.append('</html>');(ROOT/'model/Logical_Model.html').write_text('\n'.join(htmlout))
architecture='''digraph G {
 graph [rankdir=TB,bgcolor=white,pad=0.25,nodesep=0.35,ranksep=0.5,fontname=Arial];
 node [shape=box,style="rounded,filled",fillcolor="#edf2f7",fontname=Arial,fontsize=13,margin="0.18,0.14",color="#94a3b8"];
 edge [color="#64748b",arrowsize=0.7,fontname=Arial,fontsize=10];
 sources [label="Public sources\nCDC CDI and CDC ATSDR SVI\nStatistics and PDF methodology"];
 ingest [label="Versioned collection and processing\nDownload, validate, hash, select and record lineage"];
 store [label="Supabase Storage\nPrivate insurance-lake bucket\nraw | curated | documents | metadata",fillcolor="#dbeafe"];
 db [label="Supabase PostgreSQL\ninsurance: 51 business tables\nlake: 12 catalog and integration tables\nanalytics: 2 contextual views",fillcolor="#dcfce7"];
 use [label="Future insurance uses\nClaims capacity planning and product research\nHuman review before actuarial or underwriting use"];
 governance [label="Governance across all layers\nProvenance, units, temporal and geographic grain\nRLS, private files, quality controls and retention review"];
 sources -> ingest; ingest -> store [label="files"]; ingest -> db [label="metadata and observations"];
 store -> db [dir=both,label="bucket and object path"];
 db -> use [style=dashed,label="future analysis"];
 governance -> ingest [style=dotted,arrowhead=none];governance -> db [style=dotted,arrowhead=none];
}'''
(ROOT/'model/architecture.dot').write_text(architecture)
print(len(tables),'tables',sum(len(t['columns']) for t in tables),'dictionary columns')

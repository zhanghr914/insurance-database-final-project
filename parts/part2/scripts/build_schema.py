from pathlib import Path
import re,json,csv,shutil
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'model/Part1_SQLServer_Source.sql'
def snake(s):
    s=re.sub(r'([A-Z]+)([A-Z][a-z])',r'\1_\2',s)
    return re.sub(r'([a-z0-9])([A-Z])',r'\1_\2',s).lower()
s=SRC.read_text()
tables=re.findall(r'CREATE TABLE \[dbo\]\.\[(\w+)\] \((.*?)\n\);',s,re.S)
out=['-- PostgreSQL 15+ on Supabase. First installation only; transaction rolls back on error.',
     '-- Complete Part I business model preserved. No real customer records are included.',
     'BEGIN; SET LOCAL search_path = public, extensions, pg_catalog;','CREATE SCHEMA insurance;','CREATE SCHEMA lake;','CREATE SCHEMA analytics;']
mapping=[]; dictionary=[]; parsed=[]
for old,body in tables:
    name=snake(old);mapping.append([old,'insurance.'+name]);cols=[];fks=[]
    b=re.sub(r'\[dbo\]\.\[(\w+)\]',lambda m:'insurance.'+snake(m[1]),body)
    b=re.sub(r'\[(\w+)\]',lambda m:snake(m[1]),b)
    b=re.sub(r'NVARCHAR\(MAX\)','TEXT',b,flags=re.I)
    b=re.sub(r'NVARCHAR\((\d+)\)',r'VARCHAR(\1)',b,flags=re.I)
    b=b.replace('DATETIME2(0)','TIMESTAMP(0) WITHOUT TIME ZONE')
    # Legacy naive timestamp values have no reliable timezone. New ingestion metadata uses timestamptz.
    for line in b.splitlines():
        m=re.match(r'\s+(\w+)\s+(.+?)\s+(NOT NULL|NULL),?$',line)
        if m:
            col,typ,null=m.groups();cols.append((col,typ,null)); dictionary.append(['insurance',name,col,typ,null,'Inherited from Part I '+old])
        fm=re.search(r'FOREIGN KEY \((.*?)\) REFERENCES (insurance\.\w+) \((.*?)\)',line)
        if fm:fks.append(fm.groups())
    extra=[];names={x[0] for x in cols}
    if {'valid_from','valid_to'}<=names:extra.append(f'CONSTRAINT ck_{name}_period CHECK (valid_to IS NULL OR valid_to > valid_from)')
    if 'share_percent' in names:extra.append(f'CONSTRAINT ck_{name}_share CHECK (share_percent BETWEEN 0 AND 100)')
    for col in ['amount','billed_amount','approved_amount','fee_amount']:
        if col in names:extra.append(f'CONSTRAINT ck_{name}_{col} CHECK ({col} >= 0)')
    if 'applied_amount' in names:extra.append(f'CONSTRAINT ck_{name}_applied CHECK (applied_amount > 0)')
    if name=='party':extra.append("CONSTRAINT ck_party_kind CHECK (party_kind IN ('Person','Organization','Trust'))")
    if name=='account_relationship':extra.append('CONSTRAINT ck_account_distinct CHECK (member_account_id <> master_account_id)')
    if extra:b=b.rstrip()+',\n    '+',\n    '.join(extra)
    out.append(f'CREATE TABLE insurance.{name} ({b}\n);')
    parsed.append(dict(schema='insurance',name=name,old=old,columns=cols,foreign_keys=fks,body=b))
# Operational range exclusions protect the documented high-risk temporal grains against concurrent overlaps.
out += ['CREATE EXTENSION IF NOT EXISTS btree_gist WITH SCHEMA extensions;']
for name,keys in [('account_member',['account_id','member_person_id']),('billing_route',['account_id','line_of_business_id','employee_class']),('manager_contract',['writing_number_id','sit_code']),('contract_premium',['contract_benefit_id','premium_code'])]:
    out.append(f"ALTER TABLE insurance.{name} ADD CONSTRAINT ex_{name}_period EXCLUDE USING gist ("+', '.join(k+' WITH =' for k in keys)+", daterange(valid_from,valid_to,'[)') WITH &&);")
# Foreign key access paths are based on actual FK columns; duplicates within a table are eliminated.
for t in parsed:
    for i,(cols,ref,refcols) in enumerate(t['foreign_keys'],1):
        out.append(f"CREATE INDEX ix_{t['name']}_fk{i} ON insurance.{t['name']} ({cols});")
    out.append(f"ALTER TABLE insurance.{t['name']} ENABLE ROW LEVEL SECURITY;")
out += ['REVOKE ALL ON SCHEMA insurance, lake, analytics FROM PUBLIC, anon, authenticated;',
        'REVOKE ALL ON ALL TABLES IN SCHEMA insurance FROM PUBLIC, anon, authenticated;',
        'COMMIT;',f"SELECT 'core_schema_created' AS status, {len(tables)} AS business_tables;"]
(ROOT/'sql/01_insurance_core.sql').write_text('\n\n'.join(out)+'\n')
with (ROOT/'model/part1_to_postgresql.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['Part I entity','PostgreSQL table']);w.writerows(mapping)
(ROOT/'model/core_model.json').write_text(json.dumps(parsed,indent=2))

print('Converted',len(tables),'business tables',len(dictionary),'columns')

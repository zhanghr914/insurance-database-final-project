"""Verify the frozen submission without connecting to any cloud account."""
from pathlib import Path
import json,hashlib,csv
ROOT=Path(__file__).resolve().parents[1]
assets=json.loads((ROOT/'lake/metadata/asset_catalog.json').read_text())
assert len(assets)==10
for a in assets:
    p=ROOT/'lake'/a['object_path'];b=p.read_bytes()
    assert len(b)==a['byte_size'],p
    assert hashlib.sha256(b).hexdigest()==a['sha256'],p
observations=json.loads((ROOT/'lake/metadata/normalized_observations.json').read_text())
assert len(observations)==180
grain=['dataset_id','indicator_id','geo_id','period_start','period_end','estimate_type','population_group']
assert len({tuple(r[k] for k in grain) for r in observations})==180
tables=json.loads((ROOT/'model/logical_model.json').read_text())
assert len(tables)==63
columns={t['qualified']:{c['name'] for c in t['columns']} for t in tables}
for t in tables:
    for fk in t['foreign_keys']:
        assert fk['target'] in columns
        assert set(fk['columns'])<=columns[t['qualified']]
        assert set(fk['target_columns'])<=columns[fk['target']]
tests=json.loads((ROOT/'evidence/database_validation.json').read_text())
assert len(tests)==16 and all(t['passed'] for t in tests)
cloud=json.loads((ROOT/'evidence/cloud_verification.json').read_text())
assert cloud['bucket_private'] and cloud['cataloged_cloud_objects']==10
assert not cloud['anonymous_lake_schema_access'] and not cloud['anonymous_insurance_schema_access']
assert all(r['cloud_bytes']==r['expected_bytes'] for r in cloud['files'])
assert {a['object_path'] for a in assets}=={x['path'] for x in cloud['files']}
download=json.loads((ROOT/'evidence/download_verification.json').read_text())
assert download['matches_packaged_original']
print('PASS: 10 local file hashes; 180 unique observation grains; 63 model tables and FK targets; 16 live test results; 10 verified cloud paths and sizes; private access; sampled download hash.')

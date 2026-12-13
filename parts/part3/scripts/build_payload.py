from pathlib import Path
import json,hashlib,csv
from datetime import datetime,timezone

R=Path(__file__).resolve().parents[1]
def lit(s):return "'"+s.replace("'","''")+"'"
model=json.loads((R/'ml/portable_model.json').read_text());metrics=json.loads((R/'ml/metrics.json').read_text());docs=json.loads((R/'lake/curated/documents.json').read_text());manifest=json.loads((R/'lake/metadata/corpus_manifest.json').read_text());byid={x['document_id']:x for x in manifest}
pdf_meta=next(x for x in json.loads((R/'inherited/lake/metadata/source_manifest.json').read_text()) if x['path'].endswith('.pdf'))
rows=[]
for d in docs:
 meta=byid.get(d['document_id']);raw=R/d['raw_path'];rows.append([d['document_id'],d['url'],d['title'],d['text'],hashlib.sha256(raw.read_bytes()).hexdigest(),'cdc_article' if meta else 'part2_pdf_page',d['topic_label'] if meta else None,d['document_id'] if meta else 'SVI2022',meta['retrieved_at'] if meta else pdf_meta['retrieved_at'],d['raw_path']])
modelhash=hashlib.sha256((R/'ml/portable_model.json').read_bytes()).hexdigest()
# Compact JSON seed preserves numeric precision and makes frozen inputs inspectable.
sql=['-- Frozen public text, trained coefficients and locally transformed features. No credentials.','BEGIN;',f"INSERT INTO p3.model_run(model_id,algorithm,fit_scope,parameters,evaluation,artifact_sha256) VALUES ('{model['model_id']}','TF-IDF + multinomial logistic regression',{lit(model['fit_scope'])},{lit(json.dumps(model['preprocessing']))}::jsonb,{lit(json.dumps(metrics))}::jsonb,'{modelhash}') ON CONFLICT DO NOTHING;"]
sql.append('INSERT INTO p3.document SELECT v->>0,v->>1,v->>2,v->>3,v->>4,v->>5,v->>6,v->>7,(v->>8)::timestamptz,v->>9 FROM jsonb_array_elements('+lit(json.dumps(rows,separators=(',',':')))+"::jsonb) v ON CONFLICT DO NOTHING;")
for i,c in enumerate(model['classes']):
 sql.append(f"INSERT INTO p3.model_class VALUES ('{model['model_id']}','{c}',{model['intercepts'][i]}) ON CONFLICT DO NOTHING;")
 sql.append(f"INSERT INTO p3.model_coefficient SELECT '{model['model_id']}',(ordinality-1)::int,'{c}',value::text::double precision FROM jsonb_array_elements({lit(json.dumps(model['coefficients'][i],separators=(',',':')))}::jsonb) WITH ORDINALITY ON CONFLICT DO NOTHING;")
features=[]
for d in csv.DictReader((R/'ml/document_features.csv').open()):features.append([d['document_id'],int(d['term_id']),float(d['tfidf'])])
sql.append(f"INSERT INTO p3.document_feature SELECT '{model['model_id']}',v->>0,(v->>1)::int,(v->>2)::double precision FROM jsonb_array_elements({lit(json.dumps(features,separators=(',',':')))}::jsonb) v ON CONFLICT DO NOTHING;")
sql.append('COMMIT;');(R/'physical/08_frozen_model_inputs.sql').write_text('\n'.join(sql))
print('Input SQL generated:',R/'physical/08_frozen_model_inputs.sql')

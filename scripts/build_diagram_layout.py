"""Compact SVG layouts for the report; editable Graphviz sources are also supplied."""
from pathlib import Path
from html import escape
ROOT=Path(__file__).resolve().parents[1]

def svg(name,height,sections,arrows,footer):
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{height}" viewBox="0 0 1200 {height}">',
         '<rect width="1200" height="100%" fill="white"/><defs><marker id="a" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0L8 4L0 8" fill="#527a6d"/></marker></defs>']
    for y,title,boxes in sections:
        out.append(f'<text x="30" y="{y}" font-family="Arial,sans-serif" font-size="24" font-weight="700" fill="#183f37">{escape(title)}</text>')
        for i,lines in enumerate(boxes):
            x=30+i*390;by=y+20
            out.append(f'<rect x="{x}" y="{by}" width="360" height="128" rx="10" fill="#edf4ef" stroke="#94b1a1"/>')
            for j,line in enumerate(lines):
                out.append(f'<text x="{x+18}" y="{by+30+j*27}" font-family="Arial,sans-serif" font-size="{22 if j==0 else 20}" font-weight="{700 if j==0 else 400}" fill="#213c36">{escape(line)}</text>')
    for x1,y1,x2,y2 in arrows:
        out.append(f'<path d="M{x1} {y1}L{x2} {y2}" stroke="#527a6d" stroke-width="2.5" marker-end="url(#a)"/>')
    y=height-85
    out.append(f'<rect x="30" y="{y}" width="1140" height="65" rx="8" fill="#e1eada"/>')
    for i,line in enumerate(footer):out.append(f'<text x="50" y="{y+26+i*23}" font-family="Arial,sans-serif" font-size="19" fill="#294738">{escape(line)}</text>')
    out.append('</svg>');(ROOT/'docs'/f'{name}.svg').write_text('\n'.join(out))

svg('reference_architecture',1050,[
 (40,'BUSINESS — people, capabilities and accountable decisions',[
  ['Research and product teams','Analyst verifies source/topic','Approver publishes guidance'],['Customer / employer','Select product and request quote','Accept exact offer version'],['Insurance operations','Underwriter reviews and issues','Operator simulates payment']]),
 (270,'APPLICATION — interfaces, services and lifecycle automation',[
  ['Authenticated Flask UI','Role and owner checks; CSRF','Desktop and mobile layouts'],['SQLAlchemy business services','Versioned quotes and approvals','Atomic, idempotent issuance'],['Durable background worker','Periodic bounded source refresh','Classify / train / gate / activate']]),
 (500,'DIKW — traceable sources, information and reviewed decisions',[
  ['Source and model evidence','Raw bytes, text, URLs and hashes','Frozen data and model versions'],['Part IV workflow information','Predictions and review tasks','Guidance and quote snapshots'],['Inherited insurance OLTP/ODS','ProductGuideline and Contract','Roles, benefits and premiums']]),
 (730,'INFRASTRUCTURE — verified deployment and recovery boundaries',[
  ['Local PostgreSQL 17.12','51 insurance + 12 lake tables','7 p3 + 14 p4 tables'],['Private runtime files','Content-addressed source files','Model hashes; tested restore'],['Prior Supabase deployment','Part II/III artifacts retained','No Part IV cloud redeployment']])],
 [(210,188,210,245),(600,188,600,245),(990,188,990,245),(210,418,210,475),(600,418,600,475),(990,418,990,475),(210,648,210,705),(600,648,600,705),(990,648,990,705)],
 ['Governance: source attribution, restricted backend role, immutable evidence, human publication approval.',
  'Model topics support research; synthetic rates are separate. No individual medical or actuarial claims.'])

svg('workflows',650,[
 (40,'RESEARCH — external evidence becomes an approved business record',[
  ['Worker','Collect / version / classify','Queue reviewed source evidence'],['Research analyst','Confirm topic and product','Submit educational proposal'],['Product approver','Approve or return to analyst','Publish ProductGuideline']]),
 (315,'POLICY — current guidance is frozen with an accepted offer',[
  ['Customer','Select / revise / accept quote','Retain ratebook and release'],['Underwriter + operator','Review / request info / decline','Simulate payment confirmation'],['Application service','Check issue conditions','Write policy atomically']])],
 [(390,124,420,124),(780,124,810,124),(990,188,210,280),(390,399,420,399),(780,399,810,399)],
 ['Background: eligible text/label change → train → frozen regression gate → activate or keep old model.',
  'Exceptions: reject → revise; expired quote → requote; decline/payment failure → no issuance.'])

svg('data_model',850,[
 (40,'SOURCE AND ANALYSIS VERSIONS',[
  ['SourceDocument','Stable source identity','One source → many versions'],['Document / model versions','Immutable text and model hash','Current eligible training snapshot'],['Prediction','Document-version + model pair','Topic, score and review flag']]),
 (290,'REVIEWED BUSINESS PUBLICATION',[
  ['ResearchTask','Article + model evidence','Analyst proposal and status'],['GuidelineRelease','Approver, full content and source','Immutable publication version'],['insurance.ProductGuideline','Existing business table','Product link and effective date']]),
 (540,'CUSTOMER TRANSACTION SNAPSHOTS',[
  ['Quote snapshots + coverage','Owner, payer and employer','Ratebook + guidance snapshots'],['PolicyApplication','Exact accepted quote version','Review, payment and idempotency'],['insurance.Contract + children','Policy, roles and benefits','Insured parties, premiums, status']])],
 [(390,124,420,124),(780,124,810,124),(390,374,420,374),(780,374,810,374),(390,624,420,624),(780,624,810,624)],
 ['Control records: AppUser, PipelineJob and append-only AuditEvent connect actors and execution history.',
  'Complete physical DDL, keys, checks and indexes are supplied in migrations/01_part4_schema.sql.'])
print('Built three compact report SVG layouts.')

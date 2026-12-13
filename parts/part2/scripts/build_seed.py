from pathlib import Path
import csv,json,hashlib,shutil
from datetime import datetime,timezone
from pypdf import PdfReader
ROOT=Path(__file__).resolve().parents[1];L=ROOT/'lake'
manifest=json.loads((L/'metadata/source_manifest.json').read_text())
retrieved=manifest[0]['retrieved_at']
text='SVI 2022 documentation text extraction\nSource '+next(x['url'] for x in manifest if x['path'].endswith('.pdf'))+'\n\n'
for n,p in enumerate(PdfReader(L/'documents/svi2022_documentation.pdf').pages,1):text+=f'PAGE {n}\n{p.extract_text()}\n\n'
(L/'curated/svi_document_text.txt').write_text(text)
(L/'documents/synthetic_claim_note.txt').write_text('SYNTHETIC COURSE DEMONSTRATION ONLY\nClaim DEMO-CLM-001\nPolicy DEMO-POL-001\nThis invented attachment demonstrates a typed link between an insurance claim and a cloud object. It contains no real patient information, diagnosis, medical evidence, or benefit decision.\n')
def q(v):
    if v is None:return 'NULL'
    if isinstance(v,bool):return str(v).lower()
    if isinstance(v,(int,float)):return str(v)
    return "'"+str(v).replace("'","''")+"'"
sql=['-- Public aggregate data and explicitly synthetic insurance examples. Rerunnable seed.','BEGIN;']
def ins(t,**row):sql.append(f"INSERT INTO {t} ({','.join(row)}) VALUES ({','.join(q(v) for v in row.values())}) ON CONFLICT DO NOTHING;")
ins('lake.data_source',source_id=1,source_code='CDC_CDI',publisher='Centers for Disease Control and Prevention',landing_url='https://www.cdc.gov/cdi/',usage_notes='Public aggregate surveillance data. Retain question, estimation method, population and period. Not individual medical evidence.')
ins('lake.data_source',source_id=2,source_code='CDC_ATSDR_SVI',publisher='CDC ATSDR GRASP',landing_url='https://svi.cdc.gov/dataDownloads/data-download.html',usage_notes='ACS-based contextual data. Documentation retained. State ranks are not compared across states; -999 means missing.')
ins('lake.data_source',source_id=3,source_code='COURSE_SYNTHETIC',publisher='Course project authors',landing_url='urn:insurance-project2:synthetic',usage_notes='Invented demonstration records only. No real customer, medical or banking data.')
for did,sid,code,title,grain,temporal,limit in [
 (1,1,'CDI_SELECTED','Chronic disease and risk indicators in AL GA NY','State x year x question x estimate type x overall adult population','2019 through 2022 annual estimates; yearstart and yearend retained.','168 observations. Seven indicators. State-level associations do not establish individual risk or causality; crude and age-adjusted estimates differ.'),
 (2,2,'SVI_COUNTIES','SVI county socioeconomic context','County x ACS period x variable; state-specific source files','SVI 2022 is based on ACS 2018-2022 five-year estimates.','Raw files contain 288 counties; curated observations cover Jefferson AL, Fulton GA and Albany NY only. SVI is designed for vulnerability context, not clinical prediction. Rank values retained raw but not loaded or compared.'),
 (3,3,'INSURANCE_DEMO','Synthetic insurance attachment and integration fixture','One explicitly synthetic attachment and linked policy and claim','Demonstration dates only','No empirical insurance portfolio or claims outcomes; supports linkage tests only.')]:
 ins('lake.dataset',dataset_id=did,source_id=sid,dataset_code=code,version_label='2026-11-18-snapshot' if did==1 else ('2022-state-county' if did==2 else 'v1'),title=title,grain_description=grain,temporal_notes=temporal,limitations=limit)
paths=[x['path'] for x in manifest]+['curated/cdi_observations.csv','curated/svi_selected_counties.csv','curated/svi_document_text.txt','documents/synthetic_claim_note.txt']
assets=[]; ids={}
for aid,path in enumerate(paths,1):
    ids[path]=aid;b=(L/path).read_bytes();src=next((x for x in manifest if x['path']==path),None)
    did=3 if 'synthetic' in path else (1 if 'cdi_' in path else 2)
    media='application/pdf' if path.endswith('.pdf') else ('application/json' if path.endswith('.json') else ('text/csv' if path.endswith('.csv') else 'text/plain'))
    row=dict(asset_id=aid,dataset_id=did,bucket_name='insurance-lake',object_path=path,zone=path.split('/')[0],media_type=media,sha256=hashlib.sha256(b).hexdigest(),byte_size=len(b),retrieved_at=src['retrieved_at'] if src else retrieved,source_url=src['url'] if src else None,is_synthetic=did==3,upload_status='local_only')
    assets.append(row);ins('lake.data_asset',**row)
    (ROOT/'evidence').mkdir(exist_ok=True)
(L/'metadata/asset_catalog.json').write_text(json.dumps(assets,indent=2))
for parent,child,desc in [('raw/cdi_2019_2022.json','curated/cdi_observations.csv','Select documented columns; preserve source values, estimate types and suppression notes.'),('documents/svi2022_documentation.pdf','curated/svi_document_text.txt','Extract each PDF page to text with pypdf, retaining page markers.')]+[(f'raw/svi2022_{s}_county.csv','curated/svi_selected_counties.csv','Select one named county by exact FIPS, preserve leading zeros and source line number.') for s in ['Alabama','Georgia','NewYork']]:
 ins('lake.asset_lineage',parent_asset_id=ids[parent],child_asset_id=ids[child],transformation=desc)
ins('lake.dataset_document',dataset_id=2,asset_id=ids['documents/svi2022_documentation.pdf'],document_role='Official definitions and methodology; relates to dataset, not a patient.')
ins('lake.dataset_document',dataset_id=2,asset_id=ids['curated/svi_document_text.txt'],document_role='Searchable derivative with source page markers.')
for fips,abbr,name in [('01','AL','Alabama'),('13','GA','Georgia'),('36','NY','New York')]:ins('lake.geography',geo_id=fips,geo_level='state',state_fips=fips,county_fips=None,state_abbr=abbr,geo_name=name,parent_geo_id=None)
svi=list(csv.DictReader((L/'curated/svi_selected_counties.csv').open()))
for r in svi:ins('lake.geography',geo_id=r['FIPS'],geo_level='county',state_fips=r['ST'],county_fips=r['FIPS'][2:],state_abbr=r['ST_ABBR'],geo_name=r['LOCATION'],parent_geo_id=r['ST'])
cdi=json.loads((L/'raw/cdi_2019_2022.json').read_text());seen=set()
for r in cdi:
    k=r['questionid']
    if k not in seen:
        ins('lake.indicator',indicator_id='CDI_'+k,source_id=1,source_code=k,label=r['question'],topic=r['topic'],unit='percent',definition_notes='CDC CDI source question. Overall adult population; crude and age-adjusted prevalence are separate estimate types. Underlying data source: '+r['datasource']);seen.add(k)
svim=[('EP_POV150','Persons below 150 percent of poverty threshold','percent','All persons in the source poverty universe; not the below-100-percent poverty measure.'),('EP_UNEMP','Civilian unemployed age 16 and older','percent','Denominator is the civilian labor force age 16 and older.'),('EP_AGE65','Persons age 65 and older','percent','Denominator is total population.'),('E_TOTPOP','Total population','number','ACS population estimate; not a sample count.')]
for code,label,unit,note in svim:ins('lake.indicator',indicator_id='SVI_'+code,source_id=2,source_code=code,label=label,topic='Socioeconomic and demographic context',unit=unit,definition_notes=note+' ACS 2018-2022 estimate.')
obs=[]
for i,r in enumerate(cdi,1):
    key='|'.join(r.get(k,'') for k in ['locationid','yearstart','yearend','questionid','datavaluetypeid','stratificationcategoryid1','stratificationid1'])
    row=dict(observation_id=i,dataset_id=1,asset_id=ids['raw/cdi_2019_2022.json'],source_row_key=key,indicator_id='CDI_'+r['questionid'],geo_id=r['locationid'].zfill(2),period_start=int(r['yearstart']),period_end=int(r['yearend']),estimate_type=r['datavaluetypeid'],population_group='Overall adults',value=float(r['datavalue']) if r.get('datavalue') else None,lower_ci=float(r['lowconfidencelimit']) if r.get('lowconfidencelimit') else None,upper_ci=float(r['highconfidencelimit']) if r.get('highconfidencelimit') else None,quality_note=r.get('datavaluefootnote'))
    obs.append(row);ins('lake.observation',**row)
for r in svi:
    for code,label,unit,note in svim:
        val=float(r[code]);missing=val==-999
        row=dict(observation_id=len(obs)+1,dataset_id=2,asset_id=ids[r['_source_file']],source_row_key=r['FIPS']+'|2018|2022|'+code,indicator_id='SVI_'+code,geo_id=r['FIPS'],period_start=2018,period_end=2022,estimate_type='ACS_5_YEAR_ESTIMATE',population_group=note,value=None if missing else val,lower_ci=None,upper_ci=None,quality_note='Source -999 means missing' if missing else 'Margins of error are available in raw source but not loaded; do not infer precision from decimal places.')
        obs.append(row);ins('lake.observation',**row)
# A complete but small operational insurance fixture, explicitly synthetic.
ins('insurance.company',company_id=1,company_code='DEMO',company_name='Synthetic Insurance Company')
for aid,state,city,zipc,geo in [(1,'AL','Birmingham','35203','01073'),(2,'GA','Atlanta','30303','13121'),(3,'NY','Albany','12207','36001')]:
    ins('insurance.address',address_id=aid,address_key='DEMO-'+state,line1='Synthetic location '+str(aid),line2=None,city=city,state_code=state,postal_code=zipc,country_code='US')
    ins('insurance.account',account_id=aid,company_id=1,location_address_id=aid,account_name='Synthetic Employer '+state,normalized_name='synthetic employer '+state.lower(),established_on=None,status='Active')
    for g in [geo,geo[:2]]:ins('lake.account_geography',account_id=aid,geo_id=g,valid_from='2018-01-01',valid_to=None,mapping_basis='Synthetic explicit county and state mapping; no geocoding or individual inference.')
for pid,given,fam in [(1,'Demo','Insured'),(2,'Demo','Agent')]:
    ins('insurance.party',party_id=pid,party_kind='Person',display_name=given+' '+fam+' SYNTHETIC')
    ins('insurance.person',party_id=pid,given_name=given,family_name=fam,birth_date='1980-01-01',preferred_language='en')
ins('insurance.line_of_business',line_of_business_id=1,line_code='AH',name='Accident and Health')
ins('insurance.product_series',product_series_id=1,line_of_business_id=1,series_code='DEMO_AH',name='Synthetic health series')
ins('insurance.product_plan',product_plan_id=1,product_series_id=1,plan_code='DEMO_PLAN',plan_name='Synthetic health plan',ratebook_ref=None,valid_from='2018-01-01',valid_to=None)
for did in [1,2]:ins('lake.product_dataset',product_plan_id=1,dataset_id=did,intended_use='Future aggregate claims planning and product research subject to population, period and actuarial review; no automatic pricing or coverage decision.')
ins('insurance.associate',associate_id=1,person_id=2,associate_code='DEMO_AGENT',tenure_date='2018-01-01')
ins('insurance.license',license_id=1,associate_id=1,line_of_business_id=1,state_code='NY',license_number='SYNTHETIC',issued_on='2018-01-01',expires_on=None)
ins('insurance.writing_number',writing_number_id=1,associate_id=1,company_id=1,number_code='DEMO_WN',issued_on='2018-01-01',terminated_on=None)
ins('insurance.writing_authorization',writing_authorization_id=1,writing_number_id=1,license_id=1,valid_from='2018-01-01',valid_to=None)
ins('insurance.manager_contract',manager_contract_id=1,writing_number_id=1,sit_code='0',jurisdiction_state='NY',valid_from='2018-01-01',valid_to=None)
ins('insurance.account_member',account_member_id=1,account_id=3,member_person_id=1,member_class='ALL',valid_from='2018-01-01',valid_to=None)
ins('insurance.contract',contract_id=1,company_id=1,product_plan_id=1,origin_account_id=3,contract_number='DEMO-POL-001',issued_on='2022-01-01',status='Active',billing_method='Invoice')
for rid,role in [(1,'Owner'),(2,'Payer')]:ins('insurance.contract_party_role',contract_party_role_id=rid,contract_id=1,party_id=1,role_code=role,valid_from='2022-01-01',valid_to=None)
ins('insurance.contract_benefit',contract_benefit_id=1,contract_id=1,product_rider_id=None,benefit_sequence=1,benefit_kind='Base',valid_from='2022-01-01',valid_to=None)
ins('insurance.benefit_party_role',benefit_party_role_id=1,contract_benefit_id=1,party_id=1,role_code='Insured',valid_from='2022-01-01',valid_to=None)
ins('insurance.contract_premium',contract_premium_id=1,contract_benefit_id=1,writer_manager_contract_id=1,premium_code='BASE',amount=100,currency_code='USD',valid_from='2022-01-01',valid_to=None)
ins('insurance.claim',claim_id=1,contract_id=1,claimant_party_id=1,claim_number='DEMO-CLM-001',filed_on='2022-06-02',loss_date='2022-06-01',status_code='Demo')
ins('insurance.claim_document',claim_document_id=1,claim_id=1,document_ref='DEMO-DOC-001',document_type='Synthetic linkage note',received_on='2022-06-02')
ins('lake.claim_document_asset',claim_document_id=1,asset_id=ids['documents/synthetic_claim_note.txt'],relation_notes='Invented attachment used only to verify file linkage; no real medical evidence.')
for run_id,path,nread,nload,notes in [(1,'raw/cdi_2019_2022.json',len(cdi),len(cdi),'Validate tuple uniqueness and numeric values; preserve crude and age-adjusted records; no imputation.'),(2,'raw/svi2022_Alabama_county.csv',67,4,'Select Jefferson County by exact FIPS; expand four fields into observations; -999 maps to NULL.'),(3,'raw/svi2022_Georgia_county.csv',159,4,'Select Fulton County by exact FIPS; expand four fields into observations; -999 maps to NULL.'),(4,'raw/svi2022_NewYork_county.csv',62,4,'Select Albany County by exact FIPS; expand four fields into observations; -999 maps to NULL.')]:
    ins('lake.ingestion_run',run_id=run_id,asset_id=ids[path],started_at=retrieved,completed_at=retrieved,status='succeeded',rows_read=nread,rows_loaded=nload,processing_notes=notes)
# rows_loaded counts output observations, unlike source rows: SVI 4 <= all source county rows.
sql+=['COMMIT;',"SELECT 'seed_loaded' AS status,(SELECT count(*) FROM lake.observation) AS observations,(SELECT count(*) FROM lake.data_asset) AS assets;"]
(ROOT/'sql/03_load_data.sql').write_text('\n'.join(sql)+'\n')
(ROOT/'lake/metadata/normalized_observations.json').write_text(json.dumps(obs,indent=2))

print('Observations',len(obs),'assets',len(assets),'SQL bytes',(ROOT/'sql/03_load_data.sql').stat().st_size)

"""Build a reviewable submission archive; exclude live runtime, secrets and caches."""
from pathlib import Path
import hashlib,json,re,zipfile
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT.parent
EXCLUDED={'.git','__pycache__','.pytest_cache','.venv','node_modules'}

def included(p):
    rel=p.relative_to(ROOT)
    return p.is_file() and not rel.parts[0].startswith('runtime') and not any(x in EXCLUDED for x in rel.parts) and p.name not in {'.DS_Store','.env','file_manifest.json','delivery_audit.json'}

files=sorted(p for p in ROOT.rglob('*') if included(p))
secrets=re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|\bgh[pousr]_[A-Za-z0-9]{25,}|\bsb_secret_[A-Za-z0-9]{20,}')
for p in files:
    if p.suffix.lower() in {'.py','.md','.txt','.json','.sql','.yml','.yaml','.html','.js','.mjs'}:
        assert not secrets.search(p.read_text(errors='replace')),f'Possible credential in {p.relative_to(ROOT)}'
tree=ET.parse(ROOT/'evidence/tests.xml').getroot()
suites=list(tree.iter('testsuite'))
tests=sum(int(t.attrib.get('tests',0)) for t in suites)
assert tests==23 and sum(int(t.attrib.get('failures',0))+int(t.attrib.get('errors',0)) for t in suites)==0
manifest=[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in files]
(ROOT/'evidence/file_manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False))
status=json.loads((ROOT/'docs/submission_status.json').read_text())
published=bool(status.get('github_publication_verified'))
readiness={'local_application_verified':True,'tests_passed':tests,'word_report_visually_reviewed_pages':12,
           'github_published':published,'github_url':status.get('github_url'),'brightspace_submitted':False,'sensitive_pattern_scan':'passed',
           'excluded':['live runtime','session signing secret','real .env','Git internal files','caches'],
           'remaining':None if published else 'GitHub account/repository publication and real report URL.'}
(ROOT/'evidence/delivery_audit.json').write_text(json.dumps(readiness,indent=2))
archive=OUT/'zhang_wang_final-project_fa26.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
    z.write(ROOT/'docs/Insurance_Final_Project_Report.docx','Insurance_Final_Project_Report.docx')
    if (OUT/'启动Part4.command').exists():z.write(OUT/'启动Part4.command','启动Part4.command')
    message=('公开 GitHub 已发布并验证：'+status['github_url']+' 。Word 报告已补入真实链接。' if published else '老师要求的 GitHub 链接仍需发布并补入报告。')
    z.writestr('提交前请读.txt','本地应用、源码、Word报告和验证材料已完成。'+message+'没有自动提交 Brightspace。完整内容在 insurance-final-project 目录；中文运行说明在 docs 中。')
    for p in files+[ROOT/'evidence/file_manifest.json',ROOT/'evidence/delivery_audit.json']:
        z.write(p,'insurance-final-project/'+str(p.relative_to(ROOT)))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    names=z.namelist()
    assert not any('/runtime/.session_secret' in n or '/.git/' in n or '__pycache__' in n for n in names)
    referenced=json.loads((ROOT/'evidence/backup_restore.json').read_text())['artifacts']
    assert all('insurance-final-project/demo_snapshot/runtime/'+a['path'] in names for a in referenced)
print(json.dumps({'archive':str(archive),'files':len(names),'bytes':archive.stat().st_size,'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'tests_passed':tests},indent=2))

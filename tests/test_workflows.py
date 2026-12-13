"""Real PostgreSQL integration tests; never run against a non-test database."""
from datetime import date, timedelta
from concurrent.futures import ThreadPoolExecutor
import uuid
import pytest
from sqlalchemy import select, func, text
from sqlalchemy.exc import DBAPIError
from app import create_app
from app.db import engine, Session, prepare, Legacy
from app.models import *
from app import services
from app.pipeline import ingest, score, retrain, enqueue, run_one, digest, checked_model, latest_documents

assert engine.url.database.endswith('_test'), 'Tests require a disposable database ending in _test.'
prepare()


@pytest.fixture
def s():
    with Session() as session:
        yield session
        session.rollback()


def user(s, name):
    return s.scalar(select(User).where(User.username == name))


def offer(s, rider=None):
    return services.create_quote(s,user(s,'customer'),1,date.today(),rider)


def approved(s):
    v=offer(s,100000)
    a=services.accept_quote(s,user(s,'customer'),v.id,'test-'+uuid.uuid4().hex)
    services.review_application(s,user(s,'underwriter'),a.id,'approved','Synthetic demonstration criteria complete')
    services.confirm_payment(s,user(s,'operator'),a.id,'confirmed')
    s.flush()
    return a


def test_inherited_contract_and_model_are_preserved(s):
    assert s.scalar(text("SELECT count(*) FROM information_schema.tables WHERE table_schema='insurance' AND table_type='BASE TABLE'"))==51
    assert s.scalar(text("SELECT count(*) FROM pg_tables WHERE schemaname='lake'"))==12
    assert s.scalar(select(func.count()).select_from(Document))>=53
    model=s.scalar(select(Model).where(Model.active));assert checked_model(model)
    assert not s.scalar(text("SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname=current_user"))


def test_source_idempotency_and_changed_versions(s):
    rec={'source_key':'urn:test:'+uuid.uuid4().hex,'title':'Test-only narrative','text':'An explicitly synthetic test document about exercise and healthy habits. '*8}
    first,created=ingest(s,rec);assert created
    same,created=ingest(s,rec);assert not created and same.id==first.id
    second,created=ingest(s,{**rec,'text':rec['text']+' Additional revised source paragraph.'})
    assert created and second.source_id==first.source_id and second.id!=first.id
    assert first.id not in {d.id for d in latest_documents(s)}
    reverted,created=ingest(s,rec)
    assert created and reverted.id!=first.id and reverted.text_hash==first.text_hash
    assert reverted.id in {d.id for d in latest_documents(s)}


def test_unknown_vocabulary_requires_review(s):
    d,_=ingest(s,{'source_key':'urn:test:'+uuid.uuid4().hex,'text':('qzxvplmn '*40),'title':'Unknown vocabulary'})
    score(s);s.flush()
    p=s.scalar(select(Prediction).where(Prediction.document_id==d.id))
    assert p.recognized_features==0 and p.review_required and p.topic=='methodology_or_unknown'


def test_review_publish_updates_original_business_table(s):
    task=s.scalar(select(Research).join(Document,Document.id==Research.document_id).where(Document.source_kind=='cdc_article',Research.status=='pending'))
    services.propose(s,user(s,'analyst'),task.id,1,'diabetes','Reviewed public diabetes education resources are available for product research; no personal risk inference.')
    release=services.publish(s,user(s,'approver'),task.id,'approve','Source and intended educational use checked')
    s.flush();guideline=s.get(Legacy.classes.product_guideline,release.guideline_id)
    assert guideline.product_plan_id==1 and guideline.description.startswith('Reviewed public')
    assert services.publish(s,user(s,'approver'),task.id,'approve','Retry same approval').id==release.id
    v=offer(s);assert v.release_id==release.id


def test_role_boundary_on_research_and_out_of_domain(s):
    task=s.scalar(select(Research))
    with pytest.raises(PermissionError):services.propose(s,user(s,'customer'),task.id,1,'diabetes','A sufficiently detailed proposal for testing.')
    task=s.scalar(select(Research).join(Document,Document.id==Research.document_id).where(Document.source_kind=='part2_pdf_page'))
    with pytest.raises(ValueError):services.propose(s,user(s,'analyst'),task.id,1,'diabetes','A sufficiently detailed proposal for testing.')


def test_quote_versions_are_immutable_and_superseded_offer_rejected(s):
    customer=user(s,'customer');v1=offer(s)
    v2=services.create_quote(s,customer,1,date.today(),100000,v1.quote_id)
    assert v2.version_no==2 and v2.total_premium==125 and v1.total_premium==100
    with pytest.raises(ValueError):services.accept_quote(s,customer,v1.id,'superseded-key-123')
    a=services.accept_quote(s,customer,v2.id,'valid-version-key-123')
    assert services.accept_quote(s,customer,v2.id,'valid-version-key-123').id==a.id
    with pytest.raises(ValueError):services.create_quote(s,customer,1,date.today(),None,v1.quote_id)


def test_invalid_dates_riders_and_payment_gate(s):
    with pytest.raises(ValueError):services.create_quote(s,user(s,'customer'),1,date.today()-timedelta(days=1))
    with pytest.raises(ValueError):offer(s,999999)
    v=offer(s);a=services.accept_quote(s,user(s,'customer'),v.id,'payment-gate-'+uuid.uuid4().hex)
    with pytest.raises(ValueError):services.issue(s,user(s,'underwriter'),a.id)
    services.review_application(s,user(s,'underwriter'),a.id,'approved','Synthetic review completed')
    services.confirm_payment(s,user(s,'operator'),a.id,'failed')
    with pytest.raises(ValueError):services.issue(s,user(s,'underwriter'),a.id)


def test_information_and_decline_branches(s):
    v=offer(s);a=services.accept_quote(s,user(s,'customer'),v.id,'decline-'+uuid.uuid4().hex)
    services.review_application(s,user(s,'underwriter'),a.id,'needs_information','Missing synthetic evidence')
    services.review_application(s,user(s,'underwriter'),a.id,'declined','Demonstration decline branch')
    with pytest.raises(ValueError):services.confirm_payment(s,user(s,'operator'),a.id,'confirmed')
    assert a.contract_id is None


def test_expired_offer_cannot_be_accepted(s):
    v=offer(s)
    # Create an immutable, already-expired offer fixture; never mutate an offered snapshot.
    expired=QuoteVersion(quote_id=v.quote_id,version_no=2,product_plan_id=1,ratebook_id=v.ratebook_id,
          release_id=v.release_id,total_premium=100,currency='USD',effective_on=date.today(),
          valid_until=now()-timedelta(seconds=1))
    s.add(expired);s.flush()
    with pytest.raises(ValueError,match='expired'):services.accept_quote(s,user(s,'customer'),expired.id,'expired-offer-'+uuid.uuid4().hex)


def test_customer_cannot_access_another_customers_offer(s):
    v=offer(s)
    other=User(username='test-customer-'+uuid.uuid4().hex,password_hash='not-a-login-fixture',role='customer',party_id=1)
    s.add(other);s.flush()
    with pytest.raises(PermissionError):services.accept_quote(s,other,v.id,'other-user-key-'+uuid.uuid4().hex)


def test_guideline_release_and_offered_price_cannot_be_mutated(s):
    v=offer(s)
    with pytest.raises(DBAPIError):
        with s.begin_nested():s.execute(text('UPDATE p4.quote_version SET total_premium=1 WHERE id=:id'),{'id':v.id})


def test_rejected_retraining_keeps_active_model(s):
    before=s.scalar(select(Model.id).where(Model.active))
    mapping={'diabetes':'lifestyle','lifestyle':'respiratory','respiratory':'diabetes'}
    for d in latest_documents(s):
        if d.label in mapping:d.label=mapping[d.label]
    s.flush()
    result=retrain(s)
    assert result['retrained'] and not result['accepted']
    assert s.scalar(select(Model.id).where(Model.active))==before


def test_model_rollback_restores_accepted_version(s):
    prior=s.scalar(select(Model).where(Model.status=='retired').order_by(Model.created_at))
    if not prior:
        result=retrain(s,force=True);assert result['accepted']
        prior=s.scalar(select(Model).where(Model.status=='retired').order_by(Model.created_at))
    assert prior is not None
    services.rollback_model(s,user(s,'operator'),prior.id)
    s.flush();assert s.scalar(select(Model.id).where(Model.active))==prior.id


def test_atomic_issue_preserves_roles_and_exact_premium(s):
    a=approved(s);cid=services.issue(s,user(s,'underwriter'),a.id);s.flush()
    assert services.issue(s,user(s,'underwriter'),a.id)==cid
    roles=list(s.scalars(select(Legacy.classes.contract_party_role).where(Legacy.classes.contract_party_role.contract_id==cid)))
    assert {r.role_code for r in roles}=={'Owner','Payer'} and len({r.party_id for r in roles})==2
    benefits=list(s.scalars(select(Legacy.classes.contract_benefit).where(Legacy.classes.contract_benefit.contract_id==cid)))
    assert len(benefits)==2
    total=s.scalar(select(func.sum(Legacy.classes.contract_premium.amount)).where(Legacy.classes.contract_premium.contract_benefit_id.in_([b.contract_benefit_id for b in benefits])))
    assert total==125


def test_failed_issue_rolls_back_every_business_write(s):
    # A forced PostgreSQL error after the business transaction shows rollback is complete.
    a=approved(s);s.commit();aid=a.id
    with pytest.raises(RuntimeError):
        with Session.begin() as other:
            services.issue(other,user(other,'underwriter'),aid)
            raise RuntimeError('Simulated application crash before transaction commit')
    s.expire_all();assert s.get(Application,aid).contract_id is None


def test_concurrent_issue_returns_one_contract(s):
    a=approved(s);s.commit();aid=a.id
    def attempt(_):
        with Session.begin() as t:return services.issue(t,user(t,'underwriter'),aid)
    with ThreadPoolExecutor(max_workers=2) as pool:ids=list(pool.map(attempt,range(2)))
    assert ids[0]==ids[1]
    assert s.scalar(select(func.count()).select_from(Legacy.classes.contract).where(Legacy.classes.contract.contract_id==ids[0]))==1


def test_db_rejects_audit_mutation_and_application_ddl(s):
    with pytest.raises(DBAPIError):
        with s.begin_nested():s.execute(text("UPDATE p4.audit_event SET action='tampered' WHERE id=(SELECT min(id) FROM p4.audit_event)"))
    with pytest.raises(DBAPIError):
        with s.begin_nested():s.execute(text('CREATE TABLE p4.forbidden_ddl(id int)'))


def test_http_csrf_and_role_access():
    app=create_app({'TESTING':True});client=app.test_client()
    assert client.get('/pipeline').status_code==302
    assert client.post('/login',data={'username':'customer','password':'CourseDemo!2026'}).status_code==400
    client.get('/login')
    with client.session_transaction() as browser_session:token=browser_session['csrf']
    assert client.post('/login',data={'csrf':token,'username':'customer','password':'CourseDemo!2026'}).status_code==302
    assert client.get('/pipeline').status_code==403
    assert client.get('/research').status_code==403
    assert client.get('/products').status_code==200


def test_all_role_pages_render_without_error():
    app=create_app({'TESTING':True})
    for name,pages in [('customer',['/','/products','/quotes','/applications']),('analyst',['/','/research','/research/1']),('approver',['/','/research','/audit']),('underwriter',['/','/applications']),('operator',['/','/pipeline','/audit'])]:
        c=app.test_client();c.get('/login')
        with c.session_transaction() as ses:token=ses['csrf']
        c.post('/login',data={'csrf':token,'username':name,'password':'CourseDemo!2026'})
        for page in pages:assert c.get(page).status_code==200,(name,page)


def test_unchanged_snapshot_does_not_retrain(s):
    result=retrain(s);assert not result['retrained']


def test_pipeline_failure_is_durable_and_business_model_survives():
    with Session.begin() as s:
        before=s.scalar(select(Model.id).where(Model.active))
        j=enqueue(s,'ingest',{'source_key':'urn:too-short','text':'too short'});jid=j.id
    assert run_one()
    with Session() as s:
        j=s.get(Job,jid);assert j.status=='failed' and '30+' in j.error
        assert s.scalar(select(Model.id).where(Model.active))==before


def test_collector_preserves_bytes_and_restricts_destinations(monkeypatch):
    from app.pipeline import collect
    raw=('<html><h1>Public article</h1><main><p>'+('Public exercise education text. '*35)+'</p></main></html>').encode()
    class Response:
        status_code=200
        headers={'Content-Type':'text/html; charset=utf-8'}
        def raise_for_status(self):pass
        def iter_content(self,n):yield raw
    monkeypatch.setattr('app.pipeline.requests.get',lambda *a,**kw:Response())
    record=collect('https://www.cdc.gov/example/article.html')
    assert record['raw']==raw and 'exercise' in record['text'] and 'label' not in record
    with pytest.raises(ValueError):collect('http://127.0.0.1/private')


def test_reviewed_data_change_trains_and_scores_new_version():
    with Session.begin() as s:
        original=s.scalar(select(Model.id).where(Model.active))
        # Real retained CDC text with a small controlled revision, never a new medical finding.
        d=s.scalar(select(Document).where(Document.label=='diabetes').order_by(Document.id))
        source=s.get(Source,d.source_id)
        j=enqueue(s,'ingest',{'source_key':source.source_key,'title':d.title+' [controlled update test]',
              'text':d.body_text+'\nControlled integration test revision '+uuid.uuid4().hex+': review the source before publication.',
              'label':'diabetes','label_basis':'test-only reviewed update','source_kind':'cdc_article'});jid=j.id
    while run_one():pass
    with Session() as s:
        j=s.get(Job,jid);assert j.status=='succeeded',j.error
        assert j.result['retrained'] and j.result['accepted']
        active=s.scalar(select(Model).where(Model.active));assert active.id!=original
        assert active.metrics['holdout_n']==11
        eval_sources=set(s.scalars(select(Source.source_key).join(Document,Document.source_id==Source.id).where(Document.id.in_(active.metrics['evaluation_training_version_ids']))))
        import json
        from app.db import ROOT
        from app.pipeline import load_part3_documents
        frozen=load_part3_documents()
        holdout_urls={d['url'] for d in frozen if d['document_id'] in active.metrics['holdout_document_ids']}
        assert eval_sources.isdisjoint(holdout_urls)
        assert j.result['scored']>=53


def test_installer_reads_sql_directly_from_original_part3():
    from scripts.bootstrap import load_part3_sql
    from app.db import ROOT
    source=(ROOT/'parts/part3/Physical_Model/physical_model.sql').read_text()
    sections=load_part3_sql()
    assert len(sections)==7
    assert all(body in source for body in sections.values())
    assert 'CREATE SCHEMA IF NOT EXISTS p3' in sections['07_part3_physical.sql']
    assert not (ROOT/'part4_support/sql').exists()
    assert all('SECTION C: READ-ONLY CLOUD VERIFICATION' not in body for body in sections.values())


@pytest.mark.parametrize('problem',['missing','duplicate'])
def test_installer_rejects_invalid_sql_section_markers(tmp_path,problem):
    from scripts.bootstrap import load_part3_sql
    from app.db import ROOT
    source=(ROOT/'parts/part3/Physical_Model/physical_model.sql').read_text()
    if problem=='missing':
        source=source.replace('-- 03_load_data.sql','-- omitted seed marker')
    else:
        source+='\n-- 03_load_data.sql\nSELECT 1;\n'
    altered=tmp_path/'altered.sql';altered.write_text(source)
    with pytest.raises(ValueError,match='Missing|Duplicate'):
        load_part3_sql(altered)


def test_original_part3_model_documents_and_holdout_are_reused(s):
    import numpy as np
    from app.pipeline import load_part3_documents, load_part3_model_bundle, part3_holdout_documents
    from app.db import ROOT
    bundle=load_part3_model_bundle()
    retained=checked_model(s.get(Model,'cdc-topic-lr-v1'))
    assert retained['tfidf'].vocabulary_==bundle['deployment']['tfidf'].vocabulary_
    assert np.array_equal(retained['classifier'].coef_,bundle['deployment']['classifier'].coef_)
    assert s.get(Model,'cdc-topic-lr-v1').metrics==bundle['evaluation_results']
    assert len(load_part3_documents())==53
    assert {d['document_id'] for d in part3_holdout_documents()}=={'CDC-009', 'CDC-037', 'CDC-024', 'CDC-027', 'CDC-008', 'CDC-001', 'CDC-015', 'CDC-029', 'CDC-002', 'CDC-030', 'CDC-003'}
    assert not (ROOT/'part4_support').exists()


@pytest.mark.parametrize('problem',['missing','duplicate'])
def test_training_constants_are_read_without_executing_script(tmp_path,problem):
    from app.pipeline import load_part3_documents
    from app.db import ROOT
    source=(ROOT/'parts/part3/Machine_Learning_Models/train_models.py').read_text()
    path=tmp_path/'training_source.py'
    path.write_text(source+'\nraise RuntimeError("Training code must not execute during input loading")\n')
    assert len(load_part3_documents(path))==53
    if problem=='missing':source=source.replace('SEED=2433','REMOVED_SEED=2433')
    else:source+='\nSEED=2433\n'
    path.write_text(source)
    with pytest.raises(ValueError,match='Missing|Duplicate'):
        load_part3_documents(path)

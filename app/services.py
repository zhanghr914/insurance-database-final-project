"""Business transactions. All monetary values are synthetic course fixtures."""
from datetime import date, timedelta
from decimal import Decimal
from sqlalchemy import select, func, or_, text
from .db import Legacy
from .models import (User, Research, Prediction, Document, Release, Ratebook, Quote,
                     QuoteVersion, Coverage, Application, Model, now)
from .pipeline import audit, enqueue, checked_model, TOPICS


def need(user, *roles):
    if user.role not in roles:
        raise PermissionError('This action requires: ' + ', '.join(roles))


def next_business_id(s):
    return s.scalar(text("SELECT nextval('p4.business_id_seq')"))


def propose(s, user, task_id, product_id, topic, content):
    need(user, 'analyst')
    task = s.scalar(select(Research).where(Research.id == task_id).with_for_update())
    if not task or task.status not in {'pending', 'rejected'}:
        raise ValueError('Task is not open for a proposal.')
    if topic not in TOPICS or not 20 <= len(content.strip()) <= 4000:
        raise ValueError('Choose a trained topic and provide a 20-4000 character reviewed proposal.')
    doc = s.get(Document, task.document_id)
    if doc.source_kind == 'part2_pdf_page':
        raise ValueError('SVI methodology is outside the trained topic classes; use it as context only.')
    if not s.get(Legacy.classes.product_plan, product_id):
        raise ValueError('Unknown insurance product.')
    task.product_plan_id = product_id; task.verified_topic = topic
    task.proposal = content.strip(); task.analyst_id = user.id; task.status = 'submitted'
    previous = doc.label
    doc.label = topic; doc.label_basis = f'reviewed by user:{user.id}'
    audit(s, user.username, 'research_submitted', f'research:{task.id}', {'verified_topic': topic, 'previous_label': previous, 'proposal': content.strip()})
    enqueue(s, 'retrain')
    return task


def publish(s, user, task_id, decision, reason):
    need(user, 'approver')
    task = s.scalar(select(Research).where(Research.id == task_id).with_for_update())
    if not task:
        raise ValueError('Unknown research task.')
    existing = s.scalar(select(Release).where(Release.task_id == task_id))
    if existing:
        return existing
    if task.status != 'submitted' or task.analyst_id == user.id:
        raise ValueError('Only submitted proposals from a different reviewer may be decided.')
    if len(reason.strip()) < 5:
        raise ValueError('An approval or rejection reason is required.')
    if decision == 'reject':
        task.status = 'rejected'
        audit(s, user.username, 'research_rejected', f'research:{task.id}', {'reason': reason})
        return None
    if decision != 'approve':
        raise ValueError('Unknown decision.')
    # Serialize publication for one product; keep prior releases immutable.
    s.execute(text('SELECT pg_advisory_xact_lock(2434, :product)'), {'product': task.product_plan_id})
    product = s.get(Legacy.classes.product_plan, task.product_plan_id)
    gid = next_business_id(s)
    s.add(Legacy.classes.product_guideline(product_guideline_id=gid, product_plan_id=product.product_plan_id,
          product_rider_id=None, guideline_code=f'P4-RESEARCH-{task.id}',
          description=task.proposal[:255], valid_from=date.today(), valid_to=None))
    s.flush()
    release = Release(task_id=task.id, product_plan_id=product.product_plan_id, guideline_id=gid,
                      content=task.proposal, approver_id=user.id)
    s.add(release); task.status = 'published'; s.flush()
    audit(s, user.username, 'guideline_published', f'release:{release.id}',
          {'reason': reason, 'guideline_id': gid, 'prediction_id': task.prediction_id, 'content': task.proposal})
    return release


def create_quote(s, user, product_id, effective_on, rider_id=None, quote_id=None):
    need(user, 'customer')
    if not user.party_id:
        raise ValueError('Customer has no policy party.')
    if not date.today() <= effective_on <= date.today() + timedelta(days=365):
        raise ValueError('Effective date must be within the next year.')
    product = s.get(Legacy.classes.product_plan, product_id)
    if not product or product.valid_from > effective_on or (product.valid_to and product.valid_to <= effective_on):
        raise ValueError('Product is not available on the requested date.')
    membership = s.scalar(select(Legacy.classes.account_member).where(
        Legacy.classes.account_member.member_person_id == user.party_id,
        Legacy.classes.account_member.valid_from <= effective_on,
        or_(Legacy.classes.account_member.valid_to.is_(None), Legacy.classes.account_member.valid_to > effective_on)
    ).order_by(Legacy.classes.account_member.account_member_id).limit(1))
    if not membership:
        raise ValueError('No effective employer membership for this applicant.')
    account_plan = s.scalar(select(Legacy.classes.account_plan).where(
        Legacy.classes.account_plan.account_id == membership.account_id,
        Legacy.classes.account_plan.product_plan_id == product_id,
        Legacy.classes.account_plan.valid_from <= effective_on,
        or_(Legacy.classes.account_plan.valid_to.is_(None), Legacy.classes.account_plan.valid_to > effective_on)))
    if not account_plan:
        raise ValueError('The employer does not offer this plan on the requested date.')
    if rider_id:
        rider = s.get(Legacy.classes.product_rider, rider_id)
        if not rider or rider.product_plan_id != product_id:
            raise ValueError('Rider must belong to the selected plan.')
    rate = s.scalar(select(Ratebook).where(Ratebook.product_plan_id == product_id).order_by(Ratebook.id.desc()).limit(1))
    if not rate:
        raise ValueError('No approved synthetic demonstration ratebook for this product.')
    if quote_id:
        quote = s.scalar(select(Quote).where(Quote.id == quote_id).with_for_update())
        if not quote or quote.applicant_id != user.id:
            raise PermissionError('Quote belongs to another applicant.')
        if quote.status != 'offered':
            raise ValueError('Accepted or withdrawn quotes cannot be revised.')
    else:
        # Trust payer fixture is distinct from the owner and insured person.
        trust = s.scalar(select(Legacy.classes.party).where(Legacy.classes.party.party_kind == 'Trust').order_by(Legacy.classes.party.party_id).limit(1))
        quote = Quote(applicant_id=user.id, party_id=user.party_id, payer_id=trust.party_id if trust else user.party_id,
                      account_id=membership.account_id)
        s.add(quote); s.flush()
    version_no = (s.scalar(select(func.max(QuoteVersion.version_no)).where(QuoteVersion.quote_id == quote.id)) or 0) + 1
    release = s.scalar(select(Release).where(Release.product_plan_id == product_id).order_by(Release.id.desc()).limit(1))
    version = QuoteVersion(quote_id=quote.id, version_no=version_no, product_plan_id=product_id,
                           ratebook_id=rate.id, release_id=release.id if release else None,
                           total_premium=rate.base_premium + (rate.rider_premium if rider_id else Decimal('0')),
                           currency=rate.currency, effective_on=effective_on, valid_until=now() + timedelta(days=7))
    s.add(version); s.flush()
    s.add(Coverage(quote_version_id=version.id, insured_party_id=user.party_id, rider_id=None, premium=rate.base_premium))
    if rider_id:
        s.add(Coverage(quote_version_id=version.id, insured_party_id=user.party_id, rider_id=rider_id, premium=rate.rider_premium))
    audit(s, user.username, 'quote_offered', f'quote_version:{version.id}', {'quote_id': quote.id, 'version': version_no, 'ratebook': rate.id, 'guideline_release': version.release_id})
    return version


def accept_quote(s, user, version_id, key):
    need(user, 'customer')
    if not 8 <= len(key) <= 96:
        raise ValueError('A stable 8-96 character idempotency key is required.')
    version = s.get(QuoteVersion, version_id)
    if not version:
        raise ValueError('Unknown quote version.')
    quote = s.scalar(select(Quote).where(Quote.id == version.quote_id).with_for_update())
    if quote.applicant_id != user.id:
        raise PermissionError('Quote belongs to another applicant.')
    existing = s.scalar(select(Application).where(Application.quote_id == quote.id))
    if existing:
        if existing.quote_version_id != version_id:
            raise ValueError('Another version was already accepted.')
        return existing
    if quote.status != 'offered' or version.valid_until <= now():
        raise ValueError('Quote expired or is no longer offered; request a new version.')
    newest = s.scalar(select(func.max(QuoteVersion.version_no)).where(QuoteVersion.quote_id == quote.id))
    if version.version_no != newest:
        raise ValueError('A newer quote version exists; accept the current version.')
    if s.scalar(select(Application).where(Application.idempotency_key == key)):
        raise ValueError('Idempotency key is already bound to another request.')
    app = Application(quote_id=quote.id, quote_version_id=version.id, idempotency_key=key)
    s.add(app); quote.status = 'accepted'; s.flush()
    audit(s, user.username, 'quote_accepted', f'application:{app.id}', {'quote_version_id': version.id, 'disclosure': 'Synthetic demonstration price; reviewed educational product guidance; no personal disease prediction.'})
    return app


def review_application(s, user, app_id, decision, reason):
    need(user, 'underwriter')
    app = s.scalar(select(Application).where(Application.id == app_id).with_for_update())
    if not app or app.status not in {'pending', 'needs_information'}:
        raise ValueError('Application is not awaiting underwriting.')
    if decision not in {'approved', 'declined', 'needs_information'} or len(reason.strip()) < 5:
        raise ValueError('A valid decision and reason are required.')
    app.status = decision; app.review_reason = reason.strip()
    audit(s, user.username, 'underwriting_' + decision, f'application:{app.id}', {'reason': reason})
    return app


def confirm_payment(s, user, app_id, outcome):
    need(user, 'operator')
    app = s.scalar(select(Application).where(Application.id == app_id).with_for_update())
    if not app or app.status != 'approved':
        raise ValueError('Only approved applications accept a simulated payment result.')
    if outcome not in {'confirmed', 'failed'}:
        raise ValueError('Unknown payment outcome.')
    app.payment_status = outcome; app.payment_ref = f'SIMULATED-P4-{app.id}-{outcome}'
    audit(s, user.username, 'simulated_payment_' + outcome, f'application:{app.id}')
    return app


def issue(s, user, app_id):
    need(user, 'underwriter')
    app = s.scalar(select(Application).where(Application.id == app_id).with_for_update())
    if not app:
        raise ValueError('Unknown application.')
    if app.contract_id:
        return app.contract_id
    if app.status != 'approved' or app.payment_status != 'confirmed':
        raise ValueError('Underwriting approval and simulated payment confirmation are both required.')
    qv = s.get(QuoteVersion, app.quote_version_id); quote = s.get(Quote, app.quote_id)
    effective = max(qv.effective_on, date.today())
    member = s.scalar(select(Legacy.classes.account_member).where(
        Legacy.classes.account_member.account_id == quote.account_id,
        Legacy.classes.account_member.member_person_id == quote.party_id,
        Legacy.classes.account_member.valid_from <= effective,
        or_(Legacy.classes.account_member.valid_to.is_(None), Legacy.classes.account_member.valid_to > effective)))
    if not member:
        raise ValueError('Employer membership is no longer effective; re-review required.')
    product = s.get(Legacy.classes.product_plan, qv.product_plan_id)
    if product.valid_from > effective or (product.valid_to and product.valid_to <= effective):
        raise ValueError('Product is no longer effective; re-review required.')
    writer = s.scalar(select(Legacy.classes.manager_contract).order_by(Legacy.classes.manager_contract.manager_contract_id).limit(1))
    if not writer:
        raise ValueError('Demonstration writing manager is missing.')
    cid = next_business_id(s)
    s.add(Legacy.classes.contract(contract_id=cid, company_id=s.scalar(select(Legacy.classes.company.company_id).order_by(Legacy.classes.company.company_id).limit(1)),
          product_plan_id=qv.product_plan_id, origin_account_id=quote.account_id, contract_number=f'P4-DEMO-{cid}',
          issued_on=date.today(), status='Scheduled' if qv.effective_on > date.today() else 'Active', billing_method='Simulated'))
    s.flush()
    for role, party in [('Owner', quote.party_id), ('Payer', quote.payer_id)]:
        s.add(Legacy.classes.contract_party_role(contract_party_role_id=next_business_id(s), contract_id=cid,
              party_id=party, role_code=role, valid_from=qv.effective_on, valid_to=None))
    for i, cov in enumerate(s.scalars(select(Coverage).where(Coverage.quote_version_id == qv.id).order_by(Coverage.id)), 1):
        if cov.rider_id and s.get(Legacy.classes.product_rider, cov.rider_id).product_plan_id != qv.product_plan_id:
            raise ValueError('Rider/plan mismatch detected before issue.')
        bid = next_business_id(s)
        s.add(Legacy.classes.contract_benefit(contract_benefit_id=bid, contract_id=cid, product_rider_id=cov.rider_id,
              benefit_sequence=i, benefit_kind='Rider' if cov.rider_id else 'Base', valid_from=qv.effective_on, valid_to=None))
        s.flush()
        s.add(Legacy.classes.benefit_party_role(benefit_party_role_id=next_business_id(s), contract_benefit_id=bid,
              party_id=cov.insured_party_id, role_code='Insured', valid_from=qv.effective_on, valid_to=None))
        s.add(Legacy.classes.contract_premium(contract_premium_id=next_business_id(s), contract_benefit_id=bid,
              writer_manager_contract_id=writer.manager_contract_id, premium_code='P4-DEMO', amount=cov.premium,
              currency_code=qv.currency, valid_from=qv.effective_on, valid_to=None))
    s.add(Legacy.classes.contract_status_event(contract_status_event_id=next_business_id(s), contract_id=cid,
          status_code='Issued', effective_at=now().replace(tzinfo=None), reason_code='P4_SYNTHETIC'))
    s.flush()
    app.contract_id = cid; app.status = 'issued'
    audit(s, user.username, 'policy_issued', f'contract:{cid}', {'application_id': app.id, 'quote_version_id': qv.id,
          'release_id': qv.release_id, 'simulated_payment_ref': app.payment_ref})
    return cid


def rollback_model(s, user, model_id):
    need(user, 'operator')
    s.execute(text('SELECT pg_advisory_xact_lock(2433004)'))
    target = s.get(Model, model_id)
    if not target or target.status not in {'active', 'retired'}:
        raise ValueError('Only previously accepted models can be restored.')
    checked_model(target)
    for model in s.scalars(select(Model).where(Model.active).with_for_update()):
        model.active = False; model.status = 'retired'
    s.flush()
    target.active = True; target.status = 'active'
    audit(s, user.username, 'model_rollback', model_id)
    enqueue(s, 'score')

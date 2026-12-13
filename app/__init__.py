"""Insurance Workbench: authenticated workflow UI backed by PostgreSQL and SQLAlchemy."""
from datetime import date, timedelta
from functools import wraps
import hmac
import os
import secrets
import time
from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash
from .db import prepare, transaction, Legacy, RUNTIME, Session
from .models import (User, Source, Document, Model, Prediction, Research, Release, Quote,
                     QuoteVersion, Coverage, Application, Job, Audit, now)
from .pipeline import enqueue, audit
from . import services


def create_app(test_config=None):
    prepare()
    app = Flask(__name__)
    secret_file = RUNTIME / '.session_secret'
    if not secret_file.exists():
        secret_file.write_text(secrets.token_hex(32)); secret_file.chmod(0o600)
    app.config.update(SECRET_KEY=os.environ.get('SESSION_SECRET', secret_file.read_text()),
                      MAX_CONTENT_LENGTH=1_100_000, SESSION_COOKIE_HTTPONLY=True,
                      SESSION_COOKIE_SAMESITE='Lax', SESSION_COOKIE_SECURE=os.environ.get('COOKIE_SECURE') == '1',
                      PERMANENT_SESSION_LIFETIME=timedelta(hours=1))
    if test_config:
        app.config.update(test_config)
    attempts = {}

    @app.before_request
    def authenticate():
        session.setdefault('csrf', secrets.token_hex(24))
        if request.method == 'POST' and not hmac.compare_digest(str(request.form.get('csrf', '')), session['csrf']):
            abort(400, 'Invalid CSRF token')
        g.user = None
        if session.get('user_id'):
            with Session() as s:
                g.user = s.get(User, session['user_id'])
        if request.endpoint not in {'login', 'static', 'health'} and not g.user:
            return redirect(url_for('login'))

    @app.after_request
    def headers(response):
        response.headers.update({'X-Content-Type-Options': 'nosniff', 'X-Frame-Options': 'DENY',
            'Content-Security-Policy': "default-src 'self'; style-src 'self'; img-src 'self' data:; form-action 'self'; frame-ancestors 'none'",
            'Cache-Control': 'no-store', 'Referrer-Policy': 'same-origin'})
        return response

    @app.context_processor
    def context():
        return {'user': g.user, 'csrf': session.get('csrf'), 'today': date.today().isoformat()}

    @app.errorhandler(PermissionError)
    def forbidden(error):
        return render_template('error.html', title='Access denied', message=str(error)), 403

    @app.errorhandler(ValueError)
    def invalid(error):
        return render_template('error.html', title='Action needs attention', message=str(error)), 409

    @app.errorhandler(IntegrityError)
    def conflict(error):
        return render_template('error.html', title='Change was not saved', message='A database integrity rule rejected the operation. No partial transaction was committed.'), 409

    @app.get('/health')
    def health():
        with Session() as s:
            s.execute(select(1))
        return {'status': 'ok'}

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if request.method == 'POST':
            key = request.remote_addr or 'local'; stamp = time.monotonic()
            attempts[key] = [x for x in attempts.get(key, []) if stamp - x < 300]
            if len(attempts[key]) >= 15:
                abort(429, 'Too many attempts; wait five minutes.')
            with Session() as s:
                u = s.scalar(select(User).where(User.username == request.form.get('username')))
                if u and check_password_hash(u.password_hash, request.form.get('password', '')):
                    session.clear(); session['user_id'] = u.id; session['csrf'] = secrets.token_hex(24); session.permanent = True
                    attempts.pop(key, None)
                    return redirect(url_for('home'))
            attempts[key].append(stamp)
            flash('Username or password was not recognized.', 'error')
        return render_template('login.html')

    @app.post('/logout')
    def logout():
        session.clear(); return redirect(url_for('login'))

    @app.get('/')
    def home():
        with Session() as s:
            counts = {'documents': s.scalar(select(func.count()).select_from(Document)),
                      'pending': s.scalar(select(func.count()).select_from(Research).where(Research.status.in_(['pending', 'submitted']))),
                      'releases': s.scalar(select(func.count()).select_from(Release)),
                      'policies': s.scalar(select(func.count()).select_from(Application).where(Application.contract_id.is_not(None)))}
            active = s.scalar(select(Model).where(Model.active))
            jobs = list(s.scalars(select(Job).order_by(Job.id.desc()).limit(5))) if g.user.role == 'operator' else []
        return render_template('home.html', counts=counts, active=active, jobs=jobs)

    @app.get('/research')
    def research():
        services.need(g.user, 'analyst', 'approver', 'operator')
        page = max(1, min(int(request.args.get('page', 1)), 10000))
        status = request.args.get('status', '')
        with Session() as s:
            query = select(Research, Document.title, Prediction.topic, Prediction.probability).join(Document, Document.id == Research.document_id).join(Prediction, Prediction.id == Research.prediction_id)
            if status in {'pending', 'submitted', 'published', 'rejected'}:
                query = query.where(Research.status == status)
            rows = s.execute(query.order_by(Research.id.desc()).offset((page-1)*20).limit(21)).all()
        return render_template('research.html', rows=rows[:20], has_next=len(rows)>20, page=page, status=status)

    @app.get('/research/<int:task_id>')
    def research_detail(task_id):
        services.need(g.user, 'analyst', 'approver', 'operator')
        with Session() as s:
            task = s.get(Research, task_id)
            if not task: abort(404)
            doc = s.get(Document, task.document_id); source = s.get(Source, doc.source_id)
            pred = s.get(Prediction, task.prediction_id)
            products = list(s.scalars(select(Legacy.classes.product_plan)))
        return render_template('research_detail.html', task=task, doc=doc, source=source, pred=pred, products=products)

    @app.post('/research/<int:task_id>/propose')
    def propose(task_id):
        with transaction() as s:
            services.propose(s, g.user, task_id, int(request.form['product_id']), request.form['topic'], request.form['content'])
        flash('Proposal submitted. A background model refresh has been queued.', 'success')
        return redirect(url_for('research_detail', task_id=task_id))

    @app.post('/research/<int:task_id>/decide')
    def decide(task_id):
        with transaction() as s:
            services.publish(s, g.user, task_id, request.form['decision'], request.form['reason'])
        flash('Review decision saved to the business workflow.', 'success')
        return redirect(url_for('products'))

    @app.get('/products')
    def products():
        with Session() as s:
            products = list(s.scalars(select(Legacy.classes.product_plan)))
            releases = list(s.scalars(select(Release).order_by(Release.id.desc()).limit(30)))
            riders = list(s.scalars(select(Legacy.classes.product_rider)))
        return render_template('products.html', products=products, releases=releases, riders=riders)

    @app.post('/quotes')
    def new_quote():
        with transaction() as s:
            v = services.create_quote(s, g.user, int(request.form['product_id']), date.fromisoformat(request.form['effective_on']),
                                      int(request.form['rider_id']) if request.form.get('rider_id') else None,
                                      int(request.form['quote_id']) if request.form.get('quote_id') else None)
            qid=v.quote_id
        return redirect(url_for('quote_detail', quote_id=qid))

    @app.get('/quotes')
    def quotes():
        services.need(g.user, 'customer')
        with Session() as s:
            rows=list(s.scalars(select(Quote).where(Quote.applicant_id==g.user.id).order_by(Quote.id.desc()).limit(50)))
        return render_template('quotes.html', rows=rows)

    @app.get('/quotes/<int:quote_id>')
    def quote_detail(quote_id):
        services.need(g.user, 'customer')
        with Session() as s:
            q=s.get(Quote,quote_id)
            if not q:abort(404)
            if q.applicant_id != g.user.id:raise PermissionError('Quote belongs to another customer.')
            versions=list(s.scalars(select(QuoteVersion).where(QuoteVersion.quote_id==q.id).order_by(QuoteVersion.version_no.desc())))
            v=versions[0]; cover=list(s.scalars(select(Coverage).where(Coverage.quote_version_id==v.id)))
            release=s.get(Release,v.release_id) if v.release_id else None
            application=s.scalar(select(Application).where(Application.quote_id==q.id))
            riders=list(s.scalars(select(Legacy.classes.product_rider).where(Legacy.classes.product_rider.product_plan_id==v.product_plan_id)))
        return render_template('quote.html', quote=q, versions=versions, version=v, cover=cover, release=release, application=application, riders=riders)

    @app.post('/quotes/<int:version_id>/accept')
    def accept(version_id):
        with transaction() as s:
            services.accept_quote(s,g.user,version_id,request.form['idempotency_key'])
        flash('Accepted version retained. Application submitted for underwriting.', 'success')
        return redirect(url_for('applications'))

    @app.get('/applications')
    def applications():
        services.need(g.user,'customer','underwriter','operator')
        with Session() as s:
            stmt=select(Application,QuoteVersion,Quote).join(QuoteVersion,QuoteVersion.id==Application.quote_version_id).join(Quote,Quote.id==Application.quote_id)
            if g.user.role=='customer':stmt=stmt.where(Quote.applicant_id==g.user.id)
            rows=s.execute(stmt.order_by(Application.id.desc()).limit(50)).all()
        return render_template('applications.html', rows=rows)

    @app.post('/applications/<int:app_id>/review')
    def review(app_id):
        with transaction() as s:services.review_application(s,g.user,app_id,request.form['decision'],request.form['reason'])
        return redirect(url_for('applications'))

    @app.post('/applications/<int:app_id>/payment')
    def payment(app_id):
        with transaction() as s:services.confirm_payment(s,g.user,app_id,request.form['outcome'])
        return redirect(url_for('applications'))

    @app.post('/applications/<int:app_id>/issue')
    def issue(app_id):
        with transaction() as s:cid=services.issue(s,g.user,app_id)
        return redirect(url_for('policy',contract_id=cid))

    @app.get('/policies/<int:contract_id>')
    def policy(contract_id):
        services.need(g.user,'customer','underwriter','operator')
        with Session() as s:
            a=s.scalar(select(Application).where(Application.contract_id==contract_id))
            if not a:abort(404)
            q=s.get(Quote,a.quote_id)
            if g.user.role=='customer' and q.applicant_id!=g.user.id:raise PermissionError('Policy belongs to another customer.')
            contract=s.get(Legacy.classes.contract,contract_id)
            roles=s.execute(select(Legacy.classes.contract_party_role.role_code,Legacy.classes.party.display_name).join(Legacy.classes.party,Legacy.classes.party.party_id==Legacy.classes.contract_party_role.party_id).where(Legacy.classes.contract_party_role.contract_id==contract_id)).all()
            v=s.get(QuoteVersion,a.quote_version_id)
            coverage=list(s.scalars(select(Coverage).where(Coverage.quote_version_id==v.id)))
            release=s.get(Release,v.release_id) if v.release_id else None
        return render_template('policy.html',contract=contract,roles=roles,version=v,coverage=coverage,application=a,release=release)

    @app.get('/pipeline')
    def pipeline():
        services.need(g.user,'operator')
        with Session() as s:
            jobs=list(s.scalars(select(Job).order_by(Job.id.desc()).limit(30)))
            models=list(s.scalars(select(Model).order_by(Model.created_at.desc()).limit(10)))
        return render_template('pipeline.html', jobs=jobs, models=models)

    @app.post('/pipeline/ingest')
    def ingest():
        services.need(g.user,'operator')
        with transaction() as s:
            j=enqueue(s,'ingest',{'source_key':request.form['source_key'],'url':request.form['source_key'],
                                'title':request.form['title'],'text':request.form['body'],'source_kind':'uploaded_text'})
            audit(s,g.user.username,'ingestion_queued',f'job:{j.id}')
        flash('Document queued for background processing.', 'success');return redirect(url_for('pipeline'))

    @app.post('/pipeline/collect')
    def collect():
        services.need(g.user,'operator')
        with transaction() as s:enqueue(s,'collect',{'url':request.form['url']})
        return redirect(url_for('pipeline'))

    @app.post('/pipeline/retry/<int:job_id>')
    def retry(job_id):
        services.need(g.user,'operator')
        with transaction() as s:
            j=s.scalar(select(Job).where(Job.id==job_id).with_for_update())
            if not j or j.status!='failed':raise ValueError('Only failed jobs can be retried.')
            j.status='queued';j.error=None;audit(s,g.user.username,'job_retry',f'job:{j.id}')
        return redirect(url_for('pipeline'))

    @app.post('/pipeline/rollback')
    def rollback():
        with transaction() as s:services.rollback_model(s,g.user,request.form['model_id'])
        return redirect(url_for('pipeline'))

    @app.get('/audit')
    def audit_page():
        services.need(g.user,'operator','approver')
        with Session() as s:rows=list(s.scalars(select(Audit).order_by(Audit.id.desc()).limit(80)))
        return render_template('audit.html',rows=rows)

    return app

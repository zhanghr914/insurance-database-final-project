"""Versioned ingestion, frozen-holdout regression gate and durable background jobs."""
import hashlib
import ast
import json
import os
from pathlib import Path
import re
import shutil
from urllib.parse import urlsplit
import joblib
import numpy as np
import requests
from bs4 import BeautifulSoup
from sqlalchemy import select, text
from sklearn.base import clone
from sklearn.metrics import accuracy_score, f1_score
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import GroupShuffleSplit
from .db import ROOT, RUNTIME, Session
from .models import Source, Document, Model, Prediction, Research, Job, Audit, now

TOPICS = {'diabetes', 'respiratory', 'lifestyle'}


def _part3_training_constants(path=None):
    path = path or ROOT / 'parts/part3/Machine_Learning_Models/train_models.py'
    tree = ast.parse(Path(path).read_text(encoding='utf-8'))
    values = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id in {'FROZEN_DOCUMENTS_JSON', 'SEED'}:
                if target.id in values:
                    raise ValueError('Duplicate Part III training constant: ' + target.id)
                values[target.id] = ast.literal_eval(node.value)
    if set(values) != {'FROZEN_DOCUMENTS_JSON', 'SEED'}:
        raise ValueError('Missing Part III frozen documents or seed.')
    return values


def load_part3_documents(path=None):
    """Read the original embedded JSON as a literal; never execute the training script."""
    documents = json.loads(_part3_training_constants(path)['FROZEN_DOCUMENTS_JSON'])
    if not isinstance(documents, list) or not documents:
        raise ValueError('Part III frozen documents must be a nonempty list.')
    return documents


def load_part3_model_bundle():
    """Read the trusted original model bundle retained with the course submission."""
    return joblib.load(ROOT / 'parts/part3/Machine_Learning_Models/machine_learning_models.joblib')


def part3_holdout_documents():
    """Reproduce the original grouped split in memory, without another manifest file."""
    constants = _part3_training_constants()
    documents = [d for d in json.loads(constants['FROZEN_DOCUMENTS_JSON'])
                 if d['document_id'].startswith('CDC')]
    texts = np.array([d['text'] for d in documents])
    labels = np.array([d['topic_label'] for d in documents])
    similarities = cosine_similarity(TfidfVectorizer(
        stop_words='english', ngram_range=(1, 2), min_df=1).fit_transform(texts))
    parents = list(range(len(documents)))
    def find(index):
        while parents[index] != index:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index
    for i in range(len(documents)):
        for j in range(i):
            if similarities[i, j] >= .80:
                parents[find(i)] = find(j)
    groups = np.array([find(i) for i in range(len(documents))])
    splitter = GroupShuffleSplit(n_splits=100, test_size=.30, random_state=constants['SEED'])
    for train, test in splitter.split(texts, labels, groups):
        if (set(labels[train]) == set(labels) and set(labels[test]) == set(labels)
                and min(np.sum(labels[train] == label) for label in set(labels)) >= 4):
            return [documents[i] for i in test]
    raise ValueError('The original Part III grouped holdout could not be reconstructed.')


def digest(value):
    return hashlib.sha256(value if isinstance(value, bytes) else value.encode()).hexdigest()


def audit(s, actor, action, entity, detail=None):
    s.add(Audit(actor=str(actor), action=action, entity=str(entity), detail=detail or {}))


def latest_documents(s):
    latest = select(Document.source_id, __import__('sqlalchemy').func.max(Document.id).label('id')).group_by(Document.source_id).subquery()
    return list(s.scalars(select(Document).join(latest, Document.id == latest.c.id).order_by(Document.id)))


def ingest(s, record):
    """Idempotent canonical text versions; original bytes are content-addressed."""
    body = re.sub(r'\r\n?', '\n', str(record['text'])).strip()
    if len(body.split()) < 30 or len(body) > 1_000_000:
        raise ValueError('Document must contain 30+ words and at most 1 MB of text.')
    key = str(record['source_key']).strip()
    if not key or len(key) > 2048:
        raise ValueError('A bounded, stable source key is required.')
    source = s.scalar(select(Source).where(Source.source_key == key).with_for_update())
    if not source:
        source = Source(source_key=key, source_url=str(record.get('url', key)))
        s.add(source)
        s.flush()
    th = digest(body)
    existing = s.scalar(select(Document).where(Document.source_id == source.id).order_by(Document.id.desc()).limit(1))
    if existing and existing.text_hash == th:
        return existing, False
    raw = record.get('raw', body)
    raw_bytes = raw if isinstance(raw, bytes) else raw.encode()
    rh = digest(raw_bytes)
    target = RUNTIME / 'lake' / 'raw' / f'{rh}.bin'
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        target.write_bytes(raw_bytes)
    # Publisher labels may be imported only by the bounded collector or the bootstrap.
    label = record.get('label')
    if label is not None and label not in TOPICS:
        raise ValueError('Unknown training label.')
    d = Document(source_id=source.id, title=str(record.get('title', key))[:500], body_text=body,
                 text_hash=th, raw_hash=rh, raw_path=str(target.relative_to(RUNTIME)),
                 source_kind=record.get('source_kind', 'uploaded_text'), label=label,
                 label_basis=record.get('label_basis', 'unlabeled'))
    s.add(d)
    s.flush()
    audit(s, 'pipeline', 'document_version_created', f'document:{d.id}', {'source': key, 'text_sha256': th, 'raw_sha256': rh})
    return d, True


def checked_model(model):
    p = (RUNTIME / model.artifact_path).resolve()
    if not p.is_relative_to(RUNTIME) or digest(p.read_bytes()) != model.artifact_hash:
        raise ValueError('Model artifact path or SHA-256 verification failed.')
    return joblib.load(p)


def score(s):
    model = s.scalar(select(Model).where(Model.active))
    if not model:
        raise ValueError('No active model available.')
    pipe = checked_model(model)
    docs = latest_documents(s)
    done = set(s.scalars(select(Prediction.document_id).where(Prediction.model_id == model.id)))
    docs = [d for d in docs if d.id not in done]
    if not docs:
        return 0
    X = pipe['tfidf'].transform([d.body_text for d in docs])
    probabilities = pipe['classifier'].predict_proba(X)
    for i, d in enumerate(docs):
        ix = int(probabilities[i].argmax())
        recognized = int(X.getrow(i).nnz)
        topic = str(pipe.classes_[ix]) if recognized and d.source_kind != 'part2_pdf_page' else 'methodology_or_unknown'
        p = Prediction(document_id=d.id, model_id=model.id, topic=topic,
                       probability=float(probabilities[i, ix]), review_required=True, recognized_features=recognized)
        s.add(p)
        s.flush()
        task = s.scalar(select(Research).where(Research.document_id == d.id))
        if not task:
            s.add(Research(document_id=d.id, prediction_id=p.id))
        elif task.status == 'pending':
            task.prediction_id = p.id
    audit(s, 'pipeline', 'batch_scored', model.id, {'documents': len(docs), 'all_business_publications_require_review': True})
    return len(docs)


def dataset_snapshot(s):
    # Latest eligible version per source. Model suggestions never become labels.
    docs = [d for d in latest_documents(s) if d.label in TOPICS and d.source_kind != 'part2_pdf_page']
    return docs, digest(json.dumps([(d.id, d.text_hash, d.label, d.label_basis) for d in docs], sort_keys=True))


def retrain(s, force=False):
    docs, data_hash = dataset_snapshot(s)
    active = s.scalar(select(Model).where(Model.active).with_for_update())
    if active and active.dataset_hash == data_hash and not force:
        return {'retrained': False, 'reason': 'Eligible training snapshot unchanged', 'model_id': active.id}
    if not force:
        previous = s.scalar(select(Model).where(Model.dataset_hash == data_hash).order_by(Model.created_at.desc()).limit(1))
        if previous:
            return {'retrained': False, 'reason': 'Snapshot already evaluated; immutable artifact retained',
                    'model_id': previous.id, 'accepted': previous.active}
    old = checked_model(active)
    holdout = part3_holdout_documents()
    test_ids = {d['document_id'] for d in holdout}
    # All versions of frozen test source URLs stay outside candidate evaluation training.
    test_urls = {d['url'] for d in holdout}
    source_keys = {r.id: r.source_key for r in s.scalars(select(Source))}
    train = [d for d in docs if source_keys[d.source_id] not in test_urls]
    # Also keep near-duplicate text copies away from the frozen test sources.
    if train:
        vx = clone(old['tfidf'])
        mat = vx.fit_transform([d.body_text for d in train] + [d['text'] for d in holdout])
        near = cosine_similarity(mat[:len(train)], mat[len(train):]).max(axis=1)
        train = [d for d, sim in zip(train, near) if sim < .80]
    counts = {t: sum(d.label == t for d in train) for t in TOPICS}
    if min(counts.values(), default=0) < 2:
        raise ValueError('Retraining requires at least two eligible non-holdout documents in every topic.')
    candidate = clone(old)
    candidate.fit([d.body_text for d in train], [d.label for d in train])
    true = [d['topic_label'] for d in holdout]
    predicted = candidate.predict([d['text'] for d in holdout])
    f1 = float(f1_score(true, predicted, average='macro'))
    baseline_f1 = float(f1_score(true, old.predict([d['text'] for d in holdout]), average='macro'))
    accepted = f1 >= .80 and f1 >= baseline_f1 - .05
    metrics = {'regression_gate_macro_f1': f1, 'reference_macro_f1': baseline_f1,
               'accuracy': float(accuracy_score(true, predicted)), 'holdout_n': len(holdout),
               'evaluation_train_n': len(train), 'eligible_snapshot_n': len(docs), 'class_counts': counts,
               'holdout_document_ids': sorted(test_ids), 'evaluation_training_version_ids': [d.id for d in train],
               'snapshot_version_ids': [d.id for d in docs], 'accepted': accepted,
               'caveat': 'Repeated frozen-holdout regression gate, not a new independent generalization estimate. Weak editorial labels; no clinical or actuarial validity.'}
    model_id = 'cdc-topic-' + data_hash[:16] + ('-' + now().strftime('%H%M%S%f') if force else '')
    path = RUNTIME / 'models' / f'{model_id}.joblib'
    path.parent.mkdir(exist_ok=True)
    # After passing the held-out regression gate, fit a separate deployment artifact on the snapshot.
    if accepted:
        deployment = clone(old).fit([d.body_text for d in docs], [d.label for d in docs])
    else:
        deployment = candidate
    joblib.dump(deployment, path)
    (path.with_suffix('.json')).write_text(json.dumps(metrics, indent=2))
    if accepted:
        active.active = False
        active.status = 'retired'
        s.flush()  # Clear partial unique active-model index before activating replacement.
    s.add(Model(id=model_id, dataset_hash=data_hash, artifact_path=str(path.relative_to(RUNTIME)),
                artifact_hash=digest(path.read_bytes()), metrics=metrics, active=accepted,
                status='active' if accepted else 'rejected'))
    s.flush()
    audit(s, 'pipeline', 'model_activated' if accepted else 'model_rejected', model_id, metrics)
    return {'retrained': True, 'model_id': model_id, 'accepted': accepted, 'macro_f1': f1}


def enqueue(s, kind, payload=None):
    if kind not in {'ingest', 'collect', 'retrain', 'score'}:
        raise ValueError('Unknown job type')
    j = Job(kind=kind, payload=payload or {})
    s.add(j)
    s.flush()
    return j


def collect(url):
    p = urlsplit(url)
    if p.scheme != 'https' or p.hostname != 'www.cdc.gov' or p.port not in (None, 443) or p.username:
        raise ValueError('Collector permits only HTTPS www.cdc.gov article URLs.')
    r = requests.get(url, timeout=(5, 25), allow_redirects=False, stream=True)
    r.raise_for_status()
    if r.status_code != 200 or 'text/html' not in r.headers.get('Content-Type', ''):
        raise ValueError('Expected a direct HTML 200 response; redirects are not followed.')
    raw = bytearray()
    for chunk in r.iter_content(65536):
        raw.extend(chunk)
        if len(raw) > 2_000_000:
            raise ValueError('Source exceeds 2 MB collection limit.')
    soup = BeautifulSoup(bytes(raw), 'html.parser')
    title = soup.find('h1')
    title = title.get_text(' ', strip=True) if title else p.path
    main = soup.select_one('.cdc-dfe-body') or soup.select_one('main')
    if not main:
        raise ValueError('No recognizable article body.')
    for el in main.select('script,style,nav,footer,header,.cdc-page-options,.cdc-dfe-body__right,.cdc-dfe-body__left,.cdc-dfe-body__bottom'):
        el.decompose()
    body = '\n\n'.join(dict.fromkeys(el.get_text(' ', strip=True) for el in main.select('h2,h3,p,li') if el.find_parent('li') is None))
    return {'source_key': url, 'url': url, 'title': title, 'text': body, 'raw': bytes(raw),
            'source_kind': 'cdc_article'}  # New sources need reviewed labels, never inferred URL labels.


def run_one():
    # Session advisory lock prevents overlapping pipeline writers across worker processes.
    with Session() as lock_session:
        if not lock_session.scalar(text('SELECT pg_try_advisory_lock(2433004)')):
            return False
        try:
            with Session.begin() as s:
                job = s.scalar(select(Job).where(Job.status == 'queued').order_by(Job.id).with_for_update(skip_locked=True).limit(1))
                if not job:
                    return False
                job.status = 'running'; job.started_at = now(); job.attempts += 1
                jid, kind, payload = job.id, job.kind, job.payload
            try:
                record = collect(payload['url']) if kind == 'collect' else payload
                with Session.begin() as s:
                    result = {}
                    if kind in {'ingest', 'collect'}:
                        d, created = ingest(s, record)
                        result = {'document_id': d.id, 'created': created}
                    if kind in {'ingest', 'collect', 'retrain'}:
                        result.update(retrain(s))
                    result['scored'] = score(s)
                    job = s.get(Job, jid)
                    job.status = 'succeeded'; job.result = result; job.finished_at = now()
            except Exception as exc:
                with Session.begin() as s:
                    job = s.get(Job, jid)
                    job.status = 'failed'; job.error = f'{type(exc).__name__}: {str(exc)[:600]}'; job.finished_at = now()
                    audit(s, 'worker', 'job_failed', f'job:{jid}', {'error': job.error})
            return True
        finally:
            lock_session.execute(text('SELECT pg_advisory_unlock(2433004)'))
            lock_session.commit()

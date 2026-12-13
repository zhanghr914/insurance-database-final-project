"""Part IV ORM entities. Inherited insurance entities are reflected, never replaced."""
from datetime import datetime, timezone
from sqlalchemy import (BigInteger, Boolean, CheckConstraint, Date, DateTime, ForeignKey,
                        Index, Integer, JSON, Numeric, String, Text, UniqueConstraint, text)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def now():
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = 'app_user'
    __table_args__ = (CheckConstraint("role IN ('customer','analyst','approver','underwriter','operator')"), {'schema': 'p4'})
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(String(24))
    party_id: Mapped[int | None] = mapped_column(ForeignKey('insurance.party.party_id'))


class Source(Base):
    __tablename__ = 'source_document'
    __table_args__ = {'schema': 'p4'}
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    source_key: Mapped[str] = mapped_column(Text, unique=True)
    source_url: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Document(Base):
    __tablename__ = 'document_version'
    __table_args__ = (Index('ix_p4_document_source_version', 'source_id', 'id'), CheckConstraint('length(body_text)>0'), {'schema': 'p4'})
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey('p4.source_document.id'))
    title: Mapped[str] = mapped_column(Text)
    body_text: Mapped[str] = mapped_column(Text)
    text_hash: Mapped[str] = mapped_column(String(64))
    raw_hash: Mapped[str] = mapped_column(String(64))
    raw_path: Mapped[str] = mapped_column(Text)
    source_kind: Mapped[str] = mapped_column(String(32), default='cdc_article')
    label: Mapped[str | None] = mapped_column(String(24))
    label_basis: Mapped[str] = mapped_column(Text, default='unlabeled')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Model(Base):
    __tablename__ = 'model_version'
    __table_args__ = (Index('uq_p4_active_model', 'active', unique=True, postgresql_where=text('active')),
                      CheckConstraint("status IN ('active','retired','candidate','rejected')"), {'schema': 'p4'})
    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    dataset_hash: Mapped[str] = mapped_column(String(64))
    artifact_path: Mapped[str] = mapped_column(Text)
    artifact_hash: Mapped[str] = mapped_column(String(64))
    metrics: Mapped[dict] = mapped_column(JSON)
    active: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(24), default='candidate')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Prediction(Base):
    __tablename__ = 'prediction'
    __table_args__ = (UniqueConstraint('document_id', 'model_id'), CheckConstraint('probability BETWEEN 0 AND 1'), {'schema': 'p4'})
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey('p4.document_version.id'))
    model_id: Mapped[str] = mapped_column(ForeignKey('p4.model_version.id'))
    topic: Mapped[str] = mapped_column(String(24))
    probability: Mapped[float] = mapped_column()
    review_required: Mapped[bool] = mapped_column(Boolean, default=True)
    recognized_features: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Research(Base):
    __tablename__ = 'research_task'
    __table_args__ = (UniqueConstraint('document_id'),
                      CheckConstraint("status IN ('pending','submitted','published','rejected')"),
                      Index('ix_p4_research_queue', 'status', 'id'), {'schema': 'p4'})
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey('p4.document_version.id'))
    prediction_id: Mapped[int] = mapped_column(ForeignKey('p4.prediction.id'))
    product_plan_id: Mapped[int | None] = mapped_column(ForeignKey('insurance.product_plan.product_plan_id'))
    verified_topic: Mapped[str | None] = mapped_column(String(24))
    proposal: Mapped[str | None] = mapped_column(Text)
    analyst_id: Mapped[int | None] = mapped_column(ForeignKey('p4.app_user.id'))
    status: Mapped[str] = mapped_column(String(24), default='pending')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Release(Base):
    __tablename__ = 'guideline_release'
    __table_args__ = (UniqueConstraint('task_id'), Index('ix_p4_release_product', 'product_plan_id', 'id'), {'schema': 'p4'})
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey('p4.research_task.id'))
    product_plan_id: Mapped[int] = mapped_column(ForeignKey('insurance.product_plan.product_plan_id'))
    guideline_id: Mapped[int] = mapped_column(ForeignKey('insurance.product_guideline.product_guideline_id'))
    content: Mapped[str] = mapped_column(Text)
    approver_id: Mapped[int] = mapped_column(ForeignKey('p4.app_user.id'))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Ratebook(Base):
    __tablename__ = 'demo_ratebook'
    __table_args__ = (CheckConstraint('base_premium>0 AND rider_premium>=0'), {'schema': 'p4'})
    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    product_plan_id: Mapped[int] = mapped_column(ForeignKey('insurance.product_plan.product_plan_id'))
    base_premium: Mapped[float] = mapped_column(Numeric(12, 2))
    rider_premium: Mapped[float] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(String(3), default='USD')


class Quote(Base):
    __tablename__ = 'quote'
    __table_args__ = (CheckConstraint("status IN ('offered','accepted','withdrawn')"), {'schema': 'p4'})
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    applicant_id: Mapped[int] = mapped_column(ForeignKey('p4.app_user.id'))
    party_id: Mapped[int] = mapped_column(ForeignKey('insurance.party.party_id'))
    payer_id: Mapped[int] = mapped_column(ForeignKey('insurance.party.party_id'))
    account_id: Mapped[int | None] = mapped_column(ForeignKey('insurance.account.account_id'))
    status: Mapped[str] = mapped_column(String(24), default='offered')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class QuoteVersion(Base):
    __tablename__ = 'quote_version'
    __table_args__ = (UniqueConstraint('quote_id', 'version_no'), CheckConstraint('total_premium>0'), {'schema': 'p4'})
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    quote_id: Mapped[int] = mapped_column(ForeignKey('p4.quote.id'))
    version_no: Mapped[int] = mapped_column(Integer)
    product_plan_id: Mapped[int] = mapped_column(ForeignKey('insurance.product_plan.product_plan_id'))
    ratebook_id: Mapped[str] = mapped_column(ForeignKey('p4.demo_ratebook.id'))
    release_id: Mapped[int | None] = mapped_column(ForeignKey('p4.guideline_release.id'))
    total_premium: Mapped[float] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(String(3))
    effective_on: Mapped[datetime] = mapped_column(Date)
    valid_until: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Coverage(Base):
    __tablename__ = 'quote_coverage'
    __table_args__ = (CheckConstraint('premium>=0'), {'schema': 'p4'})
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    quote_version_id: Mapped[int] = mapped_column(ForeignKey('p4.quote_version.id'))
    insured_party_id: Mapped[int] = mapped_column(ForeignKey('insurance.party.party_id'))
    rider_id: Mapped[int | None] = mapped_column(ForeignKey('insurance.product_rider.product_rider_id'))
    premium: Mapped[float] = mapped_column(Numeric(12, 2))


class Application(Base):
    __tablename__ = 'policy_application'
    __table_args__ = (UniqueConstraint('quote_version_id'), UniqueConstraint('quote_id'),
                      CheckConstraint("status IN ('pending','needs_information','approved','declined','issued')"),
                      CheckConstraint("payment_status IN ('pending','confirmed','failed')"),
                      Index('ix_p4_application_queue', 'status', 'id'), {'schema': 'p4'})
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    quote_id: Mapped[int] = mapped_column(ForeignKey('p4.quote.id'))
    quote_version_id: Mapped[int] = mapped_column(ForeignKey('p4.quote_version.id'))
    idempotency_key: Mapped[str] = mapped_column(String(96), unique=True)
    status: Mapped[str] = mapped_column(String(24), default='pending')
    payment_status: Mapped[str] = mapped_column(String(24), default='pending')
    payment_ref: Mapped[str | None] = mapped_column(String(96))
    review_reason: Mapped[str | None] = mapped_column(Text)
    contract_id: Mapped[int | None] = mapped_column(ForeignKey('insurance.contract.contract_id'), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Job(Base):
    __tablename__ = 'pipeline_job'
    __table_args__ = (CheckConstraint("status IN ('queued','running','succeeded','failed')"),
                      Index('ix_p4_job_claim', 'status', 'id'), {'schema': 'p4'})
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    kind: Mapped[str] = mapped_column(String(32))
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(24), default='queued')
    result: Mapped[dict] = mapped_column(JSON, default=dict)
    error: Mapped[str | None] = mapped_column(Text)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Audit(Base):
    __tablename__ = 'audit_event'
    __table_args__ = {'schema': 'p4'}
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    actor: Mapped[str] = mapped_column(String(80))
    action: Mapped[str] = mapped_column(String(80))
    entity: Mapped[str] = mapped_column(String(120))
    detail: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

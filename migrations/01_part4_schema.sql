-- Generated from the final SQLAlchemy ORM model. Requires inherited insurance schema.
BEGIN;
CREATE SCHEMA IF NOT EXISTS p4;
CREATE SEQUENCE IF NOT EXISTS p4.business_id_seq START 1000000;


CREATE TABLE p4.audit_event (
	id BIGSERIAL NOT NULL, 
	actor VARCHAR(80) NOT NULL, 
	action VARCHAR(80) NOT NULL, 
	entity VARCHAR(120) NOT NULL, 
	detail JSON NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
)

;


CREATE TABLE p4.model_version (
	id VARCHAR(80) NOT NULL, 
	dataset_hash VARCHAR(64) NOT NULL, 
	artifact_path TEXT NOT NULL, 
	artifact_hash VARCHAR(64) NOT NULL, 
	metrics JSON NOT NULL, 
	active BOOLEAN NOT NULL, 
	status VARCHAR(24) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (status IN ('active','retired','candidate','rejected'))
)

;

CREATE UNIQUE INDEX uq_p4_active_model ON p4.model_version (active) WHERE active;


CREATE TABLE p4.pipeline_job (
	id BIGSERIAL NOT NULL, 
	kind VARCHAR(32) NOT NULL, 
	payload JSON NOT NULL, 
	status VARCHAR(24) NOT NULL, 
	result JSON NOT NULL, 
	error TEXT, 
	attempts INTEGER NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	started_at TIMESTAMP WITH TIME ZONE, 
	finished_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (id), 
	CHECK (status IN ('queued','running','succeeded','failed'))
)

;

CREATE INDEX ix_p4_job_claim ON p4.pipeline_job (status, id);


CREATE TABLE p4.source_document (
	id BIGSERIAL NOT NULL, 
	source_key TEXT NOT NULL, 
	source_url TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (source_key)
)

;


CREATE TABLE p4.app_user (
	id BIGSERIAL NOT NULL, 
	username VARCHAR(80) NOT NULL, 
	password_hash TEXT NOT NULL, 
	role VARCHAR(24) NOT NULL, 
	party_id BIGINT, 
	PRIMARY KEY (id), 
	CHECK (role IN ('customer','analyst','approver','underwriter','operator')), 
	UNIQUE (username), 
	FOREIGN KEY(party_id) REFERENCES insurance.party (party_id)
)

;


CREATE TABLE p4.document_version (
	id BIGSERIAL NOT NULL, 
	source_id BIGINT NOT NULL, 
	title TEXT NOT NULL, 
	body_text TEXT NOT NULL, 
	text_hash VARCHAR(64) NOT NULL, 
	raw_hash VARCHAR(64) NOT NULL, 
	raw_path TEXT NOT NULL, 
	source_kind VARCHAR(32) NOT NULL, 
	label VARCHAR(24), 
	label_basis TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (length(body_text)>0), 
	FOREIGN KEY(source_id) REFERENCES p4.source_document (id)
)

;

CREATE INDEX ix_p4_document_source_version ON p4.document_version (source_id, id);


CREATE TABLE p4.prediction (
	id BIGSERIAL NOT NULL, 
	document_id BIGINT NOT NULL, 
	model_id VARCHAR(80) NOT NULL, 
	topic VARCHAR(24) NOT NULL, 
	probability DOUBLE PRECISION NOT NULL, 
	review_required BOOLEAN NOT NULL, 
	recognized_features INTEGER NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (document_id, model_id), 
	CHECK (probability BETWEEN 0 AND 1), 
	FOREIGN KEY(document_id) REFERENCES p4.document_version (id), 
	FOREIGN KEY(model_id) REFERENCES p4.model_version (id)
)

;


CREATE TABLE p4.quote (
	id BIGSERIAL NOT NULL, 
	applicant_id BIGINT NOT NULL, 
	party_id BIGINT NOT NULL, 
	payer_id BIGINT NOT NULL, 
	account_id BIGINT, 
	status VARCHAR(24) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (status IN ('offered','accepted','withdrawn')), 
	FOREIGN KEY(applicant_id) REFERENCES p4.app_user (id), 
	FOREIGN KEY(party_id) REFERENCES insurance.party (party_id), 
	FOREIGN KEY(payer_id) REFERENCES insurance.party (party_id), 
	FOREIGN KEY(account_id) REFERENCES insurance.account (account_id)
)

;


CREATE TABLE p4.demo_ratebook (
	id VARCHAR(80) NOT NULL, 
	product_plan_id BIGINT NOT NULL, 
	base_premium NUMERIC(12, 2) NOT NULL, 
	rider_premium NUMERIC(12, 2) NOT NULL, 
	currency VARCHAR(3) NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (base_premium>0 AND rider_premium>=0), 
	FOREIGN KEY(product_plan_id) REFERENCES insurance.product_plan (product_plan_id)
)

;


CREATE TABLE p4.research_task (
	id BIGSERIAL NOT NULL, 
	document_id BIGINT NOT NULL, 
	prediction_id BIGINT NOT NULL, 
	product_plan_id BIGINT, 
	verified_topic VARCHAR(24), 
	proposal TEXT, 
	analyst_id BIGINT, 
	status VARCHAR(24) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (document_id), 
	CHECK (status IN ('pending','submitted','published','rejected')), 
	FOREIGN KEY(document_id) REFERENCES p4.document_version (id), 
	FOREIGN KEY(prediction_id) REFERENCES p4.prediction (id), 
	FOREIGN KEY(product_plan_id) REFERENCES insurance.product_plan (product_plan_id), 
	FOREIGN KEY(analyst_id) REFERENCES p4.app_user (id)
)

;

CREATE INDEX ix_p4_research_queue ON p4.research_task (status, id);


CREATE TABLE p4.guideline_release (
	id BIGSERIAL NOT NULL, 
	task_id BIGINT NOT NULL, 
	product_plan_id BIGINT NOT NULL, 
	guideline_id BIGINT NOT NULL, 
	content TEXT NOT NULL, 
	approver_id BIGINT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (task_id), 
	FOREIGN KEY(task_id) REFERENCES p4.research_task (id), 
	FOREIGN KEY(product_plan_id) REFERENCES insurance.product_plan (product_plan_id), 
	FOREIGN KEY(guideline_id) REFERENCES insurance.product_guideline (product_guideline_id), 
	FOREIGN KEY(approver_id) REFERENCES p4.app_user (id)
)

;

CREATE INDEX ix_p4_release_product ON p4.guideline_release (product_plan_id, id);


CREATE TABLE p4.quote_version (
	id BIGSERIAL NOT NULL, 
	quote_id BIGINT NOT NULL, 
	version_no INTEGER NOT NULL, 
	product_plan_id BIGINT NOT NULL, 
	ratebook_id VARCHAR(80) NOT NULL, 
	release_id BIGINT, 
	total_premium NUMERIC(12, 2) NOT NULL, 
	currency VARCHAR(3) NOT NULL, 
	effective_on DATE NOT NULL, 
	valid_until TIMESTAMP WITH TIME ZONE NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (quote_id, version_no), 
	CHECK (total_premium>0), 
	FOREIGN KEY(quote_id) REFERENCES p4.quote (id), 
	FOREIGN KEY(product_plan_id) REFERENCES insurance.product_plan (product_plan_id), 
	FOREIGN KEY(ratebook_id) REFERENCES p4.demo_ratebook (id), 
	FOREIGN KEY(release_id) REFERENCES p4.guideline_release (id)
)

;


CREATE TABLE p4.policy_application (
	id BIGSERIAL NOT NULL, 
	quote_id BIGINT NOT NULL, 
	quote_version_id BIGINT NOT NULL, 
	idempotency_key VARCHAR(96) NOT NULL, 
	status VARCHAR(24) NOT NULL, 
	payment_status VARCHAR(24) NOT NULL, 
	payment_ref VARCHAR(96), 
	review_reason TEXT, 
	contract_id BIGINT, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (quote_version_id), 
	UNIQUE (quote_id), 
	CHECK (status IN ('pending','needs_information','approved','declined','issued')), 
	CHECK (payment_status IN ('pending','confirmed','failed')), 
	FOREIGN KEY(quote_id) REFERENCES p4.quote (id), 
	FOREIGN KEY(quote_version_id) REFERENCES p4.quote_version (id), 
	UNIQUE (idempotency_key), 
	UNIQUE (contract_id), 
	FOREIGN KEY(contract_id) REFERENCES insurance.contract (contract_id)
)

;

CREATE INDEX ix_p4_application_queue ON p4.policy_application (status, id);


CREATE TABLE p4.quote_coverage (
	id BIGSERIAL NOT NULL, 
	quote_version_id BIGINT NOT NULL, 
	insured_party_id BIGINT NOT NULL, 
	rider_id BIGINT, 
	premium NUMERIC(12, 2) NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (premium>=0), 
	FOREIGN KEY(quote_version_id) REFERENCES p4.quote_version (id), 
	FOREIGN KEY(insured_party_id) REFERENCES insurance.party (party_id), 
	FOREIGN KEY(rider_id) REFERENCES insurance.product_rider (product_rider_id)
)

;

COMMIT;
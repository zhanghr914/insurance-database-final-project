-- PostgreSQL 15+ on Supabase. First installation only; transaction rolls back on error.

-- Complete Part I business model preserved. No real customer records are included.

BEGIN;
SET LOCAL search_path = public, extensions, pg_catalog;

CREATE SCHEMA insurance;

CREATE SCHEMA lake;

CREATE SCHEMA analytics;

CREATE TABLE insurance.company (
    company_id BIGINT NOT NULL,
    company_code VARCHAR(96) NOT NULL,
    company_name VARCHAR(255) NOT NULL,
    CONSTRAINT pk_company PRIMARY KEY (company_id),
    CONSTRAINT uq_company_1 UNIQUE (company_code)
);

CREATE TABLE insurance.address (
    address_id BIGINT NOT NULL,
    address_key VARCHAR(96) NOT NULL,
    line1 VARCHAR(255) NOT NULL,
    line2 VARCHAR(255) NULL,
    city VARCHAR(255) NOT NULL,
    state_code VARCHAR(96) NOT NULL,
    postal_code VARCHAR(96) NOT NULL,
    country_code VARCHAR(96) NOT NULL,
    CONSTRAINT pk_address PRIMARY KEY (address_id),
    CONSTRAINT uq_address_1 UNIQUE (address_key)
);

CREATE TABLE insurance.party (
    party_id BIGINT NOT NULL,
    party_kind VARCHAR(96) NOT NULL,
    display_name VARCHAR(255) NOT NULL,
    CONSTRAINT pk_party PRIMARY KEY (party_id),
    CONSTRAINT ck_party_kind CHECK (party_kind IN ('Person','Organization','Trust'))
);

CREATE TABLE insurance.person (
    party_id BIGINT NOT NULL,
    given_name VARCHAR(255) NOT NULL,
    family_name VARCHAR(255) NOT NULL,
    birth_date DATE NULL,
    preferred_language VARCHAR(96) NULL,
    CONSTRAINT pk_person PRIMARY KEY (party_id),
    CONSTRAINT fk_person_party_id FOREIGN KEY (party_id) REFERENCES insurance.party (party_id)
);

CREATE TABLE insurance.party_address (
    party_address_id BIGINT NOT NULL,
    party_id BIGINT NOT NULL,
    address_id BIGINT NOT NULL,
    address_use VARCHAR(96) NOT NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,
    CONSTRAINT pk_party_address PRIMARY KEY (party_address_id),
    CONSTRAINT uq_party_address_1 UNIQUE (party_id, address_id, address_use, valid_from),
    CONSTRAINT fk_party_address_party_id FOREIGN KEY (party_id) REFERENCES insurance.party (party_id),
    CONSTRAINT fk_party_address_address_id FOREIGN KEY (address_id) REFERENCES insurance.address (address_id),
    CONSTRAINT ck_party_address_period CHECK (valid_to IS NULL OR valid_to > valid_from)
);

CREATE TABLE insurance.party_alias (
    party_alias_id BIGINT NOT NULL,
    party_id BIGINT NOT NULL,
    source_system VARCHAR(96) NOT NULL,
    source_row_key VARCHAR(96) NOT NULL,
    original_payload TEXT NOT NULL,
    CONSTRAINT pk_party_alias PRIMARY KEY (party_alias_id),
    CONSTRAINT uq_party_alias_1 UNIQUE (source_system, source_row_key),
    CONSTRAINT fk_party_alias_party_id FOREIGN KEY (party_id) REFERENCES insurance.party (party_id)
);

CREATE TABLE insurance.party_relationship (
    party_relationship_id BIGINT NOT NULL,
    from_party_id BIGINT NOT NULL,
    to_party_id BIGINT NOT NULL,
    relationship_type VARCHAR(96) NOT NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,
    CONSTRAINT pk_party_relationship PRIMARY KEY (party_relationship_id),
    CONSTRAINT uq_party_relationship_1 UNIQUE (from_party_id, to_party_id, relationship_type, valid_from),
    CONSTRAINT fk_party_relationship_from_party_id FOREIGN KEY (from_party_id) REFERENCES insurance.party (party_id),
    CONSTRAINT fk_party_relationship_to_party_id FOREIGN KEY (to_party_id) REFERENCES insurance.party (party_id),
    CONSTRAINT ck_party_relationship_period CHECK (valid_to IS NULL OR valid_to > valid_from)
);

CREATE TABLE insurance.account (
    account_id BIGINT NOT NULL,
    company_id BIGINT NOT NULL,
    location_address_id BIGINT NOT NULL,
    account_name VARCHAR(255) NOT NULL,
    normalized_name VARCHAR(255) NOT NULL,
    established_on DATE NULL,
    status VARCHAR(96) NOT NULL,
    CONSTRAINT pk_account PRIMARY KEY (account_id),
    CONSTRAINT uq_account_1 UNIQUE (company_id, normalized_name, location_address_id),
    CONSTRAINT fk_account_company_id FOREIGN KEY (company_id) REFERENCES insurance.company (company_id),
    CONSTRAINT fk_account_location_address_id FOREIGN KEY (location_address_id) REFERENCES insurance.address (address_id)
);

CREATE TABLE insurance.account_alias (
    account_alias_id BIGINT NOT NULL,
    account_id BIGINT NOT NULL,
    source_system VARCHAR(96) NOT NULL,
    source_row_key VARCHAR(96) NOT NULL,
    original_payload TEXT NOT NULL,
    match_decision VARCHAR(96) NOT NULL,
    imported_at TIMESTAMP(0) WITHOUT TIME ZONE NOT NULL,
    CONSTRAINT pk_account_alias PRIMARY KEY (account_alias_id),
    CONSTRAINT uq_account_alias_1 UNIQUE (source_system, source_row_key),
    CONSTRAINT fk_account_alias_account_id FOREIGN KEY (account_id) REFERENCES insurance.account (account_id)
);

CREATE TABLE insurance.account_relationship (
    account_relationship_id BIGINT NOT NULL,
    member_account_id BIGINT NOT NULL,
    master_account_id BIGINT NOT NULL,
    relationship_type VARCHAR(96) NOT NULL,
    program_code VARCHAR(96) NOT NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,
    CONSTRAINT pk_account_relationship PRIMARY KEY (account_relationship_id),
    CONSTRAINT uq_account_relationship_1 UNIQUE (member_account_id, master_account_id, relationship_type, program_code, valid_from),
    CONSTRAINT fk_account_relationship_member_account_id FOREIGN KEY (member_account_id) REFERENCES insurance.account (account_id),
    CONSTRAINT fk_account_relationship_master_account_id FOREIGN KEY (master_account_id) REFERENCES insurance.account (account_id),
    CONSTRAINT ck_account_relationship_period CHECK (valid_to IS NULL OR valid_to > valid_from),
    CONSTRAINT ck_account_distinct CHECK (member_account_id <> master_account_id)
);

CREATE TABLE insurance.account_member (
    account_member_id BIGINT NOT NULL,
    account_id BIGINT NOT NULL,
    member_person_id BIGINT NOT NULL,
    member_class VARCHAR(96) NOT NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,
    CONSTRAINT pk_account_member PRIMARY KEY (account_member_id),
    CONSTRAINT uq_account_member_1 UNIQUE (account_id, member_person_id, valid_from),
    CONSTRAINT fk_account_member_account_id FOREIGN KEY (account_id) REFERENCES insurance.account (account_id),
    CONSTRAINT fk_account_member_member_person_id FOREIGN KEY (member_person_id) REFERENCES insurance.person (party_id),
    CONSTRAINT ck_account_member_period CHECK (valid_to IS NULL OR valid_to > valid_from)
);

CREATE TABLE insurance.billing_account (
    billing_account_id BIGINT NOT NULL,
    mailing_address_id BIGINT NOT NULL,
    responsible_account_id BIGINT NULL,
    billing_name VARCHAR(255) NOT NULL,
    billing_reference VARCHAR(96) NOT NULL,
    CONSTRAINT pk_billing_account PRIMARY KEY (billing_account_id),
    CONSTRAINT uq_billing_account_1 UNIQUE (billing_reference),
    CONSTRAINT fk_billing_account_mailing_address_id FOREIGN KEY (mailing_address_id) REFERENCES insurance.address (address_id),
    CONSTRAINT fk_billing_account_responsible_account_id FOREIGN KEY (responsible_account_id) REFERENCES insurance.account (account_id)
);

CREATE TABLE insurance.line_of_business (
    line_of_business_id BIGINT NOT NULL,
    line_code VARCHAR(96) NOT NULL,
    name VARCHAR(255) NOT NULL,
    CONSTRAINT pk_line_of_business PRIMARY KEY (line_of_business_id),
    CONSTRAINT uq_line_of_business_1 UNIQUE (line_code)
);

CREATE TABLE insurance.billing_route (
    billing_route_id BIGINT NOT NULL,
    account_id BIGINT NOT NULL,
    billing_account_id BIGINT NOT NULL,
    line_of_business_id BIGINT NOT NULL,
    employee_class VARCHAR(96) NOT NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,
    CONSTRAINT pk_billing_route PRIMARY KEY (billing_route_id),
    CONSTRAINT uq_billing_route_1 UNIQUE (account_id, line_of_business_id, employee_class, valid_from),
    CONSTRAINT fk_billing_route_account_id FOREIGN KEY (account_id) REFERENCES insurance.account (account_id),
    CONSTRAINT fk_billing_route_billing_account_id FOREIGN KEY (billing_account_id) REFERENCES insurance.billing_account (billing_account_id),
    CONSTRAINT fk_billing_route_line_of_business_id FOREIGN KEY (line_of_business_id) REFERENCES insurance.line_of_business (line_of_business_id),
    CONSTRAINT ck_billing_route_period CHECK (valid_to IS NULL OR valid_to > valid_from)
);

CREATE TABLE insurance.administrator (
    administrator_id BIGINT NOT NULL,
    person_id BIGINT NOT NULL,
    business_email VARCHAR(255) NULL,
    CONSTRAINT pk_administrator PRIMARY KEY (administrator_id),
    CONSTRAINT uq_administrator_1 UNIQUE (person_id),
    CONSTRAINT fk_administrator_person_id FOREIGN KEY (person_id) REFERENCES insurance.person (party_id)
);

CREATE TABLE insurance.account_admin_assignment (
    account_admin_assignment_id BIGINT NOT NULL,
    account_id BIGINT NOT NULL,
    administrator_id BIGINT NOT NULL,
    line_of_business_id BIGINT NOT NULL,
    admin_role VARCHAR(96) NOT NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,
    CONSTRAINT pk_account_admin_assignment PRIMARY KEY (account_admin_assignment_id),
    CONSTRAINT uq_account_admin_assignment_1 UNIQUE (account_id, administrator_id, line_of_business_id, admin_role, valid_from),
    CONSTRAINT fk_account_admin_assignment_account_id FOREIGN KEY (account_id) REFERENCES insurance.account (account_id),
    CONSTRAINT fk_account_admin_assignment_administrator_id FOREIGN KEY (administrator_id) REFERENCES insurance.administrator (administrator_id),
    CONSTRAINT fk_account_admin_assignment_line_of_business_id FOREIGN KEY (line_of_business_id) REFERENCES insurance.line_of_business (line_of_business_id),
    CONSTRAINT ck_account_admin_assignment_period CHECK (valid_to IS NULL OR valid_to > valid_from)
);

CREATE TABLE insurance.associate (
    associate_id BIGINT NOT NULL,
    person_id BIGINT NOT NULL,
    associate_code VARCHAR(96) NOT NULL,
    tenure_date DATE NULL,
    CONSTRAINT pk_associate PRIMARY KEY (associate_id),
    CONSTRAINT uq_associate_1 UNIQUE (associate_code),
    CONSTRAINT uq_associate_2 UNIQUE (person_id),
    CONSTRAINT fk_associate_person_id FOREIGN KEY (person_id) REFERENCES insurance.person (party_id)
);

CREATE TABLE insurance.license (
    license_id BIGINT NOT NULL,
    associate_id BIGINT NOT NULL,
    line_of_business_id BIGINT NOT NULL,
    state_code VARCHAR(96) NOT NULL,
    license_number VARCHAR(96) NOT NULL,
    issued_on DATE NOT NULL,
    expires_on DATE NULL,
    CONSTRAINT pk_license PRIMARY KEY (license_id),
    CONSTRAINT uq_license_1 UNIQUE (state_code, license_number, line_of_business_id, issued_on),
    CONSTRAINT fk_license_associate_id FOREIGN KEY (associate_id) REFERENCES insurance.associate (associate_id),
    CONSTRAINT fk_license_line_of_business_id FOREIGN KEY (line_of_business_id) REFERENCES insurance.line_of_business (line_of_business_id)
);

CREATE TABLE insurance.writing_number (
    writing_number_id BIGINT NOT NULL,
    associate_id BIGINT NOT NULL,
    company_id BIGINT NOT NULL,
    number_code VARCHAR(96) NOT NULL,
    issued_on DATE NOT NULL,
    terminated_on DATE NULL,
    CONSTRAINT pk_writing_number PRIMARY KEY (writing_number_id),
    CONSTRAINT uq_writing_number_1 UNIQUE (company_id, number_code),
    CONSTRAINT fk_writing_number_associate_id FOREIGN KEY (associate_id) REFERENCES insurance.associate (associate_id),
    CONSTRAINT fk_writing_number_company_id FOREIGN KEY (company_id) REFERENCES insurance.company (company_id)
);

CREATE TABLE insurance.writing_authorization (
    writing_authorization_id BIGINT NOT NULL,
    writing_number_id BIGINT NOT NULL,
    license_id BIGINT NOT NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,
    CONSTRAINT pk_writing_authorization PRIMARY KEY (writing_authorization_id),
    CONSTRAINT uq_writing_authorization_1 UNIQUE (writing_number_id, license_id, valid_from),
    CONSTRAINT fk_writing_authorization_writing_number_id FOREIGN KEY (writing_number_id) REFERENCES insurance.writing_number (writing_number_id),
    CONSTRAINT fk_writing_authorization_license_id FOREIGN KEY (license_id) REFERENCES insurance.license (license_id),
    CONSTRAINT ck_writing_authorization_period CHECK (valid_to IS NULL OR valid_to > valid_from)
);

CREATE TABLE insurance.manager_contract (
    manager_contract_id BIGINT NOT NULL,
    writing_number_id BIGINT NOT NULL,
    sit_code VARCHAR(96) NOT NULL,
    jurisdiction_state VARCHAR(96) NOT NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,
    CONSTRAINT pk_manager_contract PRIMARY KEY (manager_contract_id),
    CONSTRAINT uq_manager_contract_1 UNIQUE (writing_number_id, sit_code, valid_from),
    CONSTRAINT fk_manager_contract_writing_number_id FOREIGN KEY (writing_number_id) REFERENCES insurance.writing_number (writing_number_id),
    CONSTRAINT ck_manager_contract_period CHECK (valid_to IS NULL OR valid_to > valid_from)
);

CREATE TABLE insurance.manager_upline (
    manager_upline_id BIGINT NOT NULL,
    manager_contract_id BIGINT NOT NULL,
    upline_associate_id BIGINT NOT NULL,
    level_code VARCHAR(96) NOT NULL,
    CONSTRAINT pk_manager_upline PRIMARY KEY (manager_upline_id),
    CONSTRAINT uq_manager_upline_1 UNIQUE (manager_contract_id, level_code),
    CONSTRAINT fk_manager_upline_manager_contract_id FOREIGN KEY (manager_contract_id) REFERENCES insurance.manager_contract (manager_contract_id),
    CONSTRAINT fk_manager_upline_upline_associate_id FOREIGN KEY (upline_associate_id) REFERENCES insurance.associate (associate_id)
);

CREATE TABLE insurance.account_service (
    account_service_id BIGINT NOT NULL,
    account_id BIGINT NOT NULL,
    manager_contract_id BIGINT NOT NULL,
    service_role VARCHAR(96) NOT NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,
    CONSTRAINT pk_account_service PRIMARY KEY (account_service_id),
    CONSTRAINT uq_account_service_1 UNIQUE (account_id, manager_contract_id, service_role, valid_from),
    CONSTRAINT fk_account_service_account_id FOREIGN KEY (account_id) REFERENCES insurance.account (account_id),
    CONSTRAINT fk_account_service_manager_contract_id FOREIGN KEY (manager_contract_id) REFERENCES insurance.manager_contract (manager_contract_id),
    CONSTRAINT ck_account_service_period CHECK (valid_to IS NULL OR valid_to > valid_from)
);

CREATE TABLE insurance.associate_relationship (
    associate_relationship_id BIGINT NOT NULL,
    from_associate_id BIGINT NOT NULL,
    to_associate_id BIGINT NOT NULL,
    relationship_type VARCHAR(96) NOT NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,
    CONSTRAINT pk_associate_relationship PRIMARY KEY (associate_relationship_id),
    CONSTRAINT uq_associate_relationship_1 UNIQUE (from_associate_id, to_associate_id, relationship_type, valid_from),
    CONSTRAINT fk_associate_relationship_from_associate_id FOREIGN KEY (from_associate_id) REFERENCES insurance.associate (associate_id),
    CONSTRAINT fk_associate_relationship_to_associate_id FOREIGN KEY (to_associate_id) REFERENCES insurance.associate (associate_id),
    CONSTRAINT ck_associate_relationship_period CHECK (valid_to IS NULL OR valid_to > valid_from)
);

CREATE TABLE insurance.commission_beneficiary (
    commission_beneficiary_id BIGINT NOT NULL,
    associate_id BIGINT NOT NULL,
    beneficiary_party_id BIGINT NOT NULL,
    share_percent DECIMAL(7,4) NOT NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,
    CONSTRAINT pk_commission_beneficiary PRIMARY KEY (commission_beneficiary_id),
    CONSTRAINT uq_commission_beneficiary_1 UNIQUE (associate_id, beneficiary_party_id, valid_from),
    CONSTRAINT fk_commission_beneficiary_associate_id FOREIGN KEY (associate_id) REFERENCES insurance.associate (associate_id),
    CONSTRAINT fk_commission_beneficiary_beneficiary_party_id FOREIGN KEY (beneficiary_party_id) REFERENCES insurance.party (party_id),
    CONSTRAINT ck_commission_beneficiary_period CHECK (valid_to IS NULL OR valid_to > valid_from),
    CONSTRAINT ck_commission_beneficiary_share CHECK (share_percent BETWEEN 0 AND 100)
);

CREATE TABLE insurance.geographic_unit (
    geographic_unit_id BIGINT NOT NULL,
    parent_unit_id BIGINT NULL,
    unit_code VARCHAR(96) NOT NULL,
    unit_name VARCHAR(255) NOT NULL,
    unit_type VARCHAR(96) NOT NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,
    CONSTRAINT pk_geographic_unit PRIMARY KEY (geographic_unit_id),
    CONSTRAINT uq_geographic_unit_1 UNIQUE (unit_type, unit_code, valid_from),
    CONSTRAINT fk_geographic_unit_parent_unit_id FOREIGN KEY (parent_unit_id) REFERENCES insurance.geographic_unit (geographic_unit_id),
    CONSTRAINT ck_geographic_unit_period CHECK (valid_to IS NULL OR valid_to > valid_from)
);

CREATE TABLE insurance.associate_geography (
    associate_geography_id BIGINT NOT NULL,
    associate_id BIGINT NOT NULL,
    geographic_unit_id BIGINT NOT NULL,
    geo_role VARCHAR(96) NOT NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,
    CONSTRAINT pk_associate_geography PRIMARY KEY (associate_geography_id),
    CONSTRAINT uq_associate_geography_1 UNIQUE (associate_id, geographic_unit_id, geo_role, valid_from),
    CONSTRAINT fk_associate_geography_associate_id FOREIGN KEY (associate_id) REFERENCES insurance.associate (associate_id),
    CONSTRAINT fk_associate_geography_geographic_unit_id FOREIGN KEY (geographic_unit_id) REFERENCES insurance.geographic_unit (geographic_unit_id),
    CONSTRAINT ck_associate_geography_period CHECK (valid_to IS NULL OR valid_to > valid_from)
);

CREATE TABLE insurance.product_series (
    product_series_id BIGINT NOT NULL,
    line_of_business_id BIGINT NOT NULL,
    series_code VARCHAR(96) NOT NULL,
    name VARCHAR(255) NOT NULL,
    CONSTRAINT pk_product_series PRIMARY KEY (product_series_id),
    CONSTRAINT uq_product_series_1 UNIQUE (line_of_business_id, series_code),
    CONSTRAINT fk_product_series_line_of_business_id FOREIGN KEY (line_of_business_id) REFERENCES insurance.line_of_business (line_of_business_id)
);

CREATE TABLE insurance.product_plan (
    product_plan_id BIGINT NOT NULL,
    product_series_id BIGINT NOT NULL,
    plan_code VARCHAR(96) NOT NULL,
    plan_name VARCHAR(255) NOT NULL,
    ratebook_ref VARCHAR(96) NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,
    CONSTRAINT pk_product_plan PRIMARY KEY (product_plan_id),
    CONSTRAINT uq_product_plan_1 UNIQUE (product_series_id, plan_code, valid_from),
    CONSTRAINT fk_product_plan_product_series_id FOREIGN KEY (product_series_id) REFERENCES insurance.product_series (product_series_id),
    CONSTRAINT ck_product_plan_period CHECK (valid_to IS NULL OR valid_to > valid_from)
);

CREATE TABLE insurance.product_rider (
    product_rider_id BIGINT NOT NULL,
    product_plan_id BIGINT NOT NULL,
    rider_code VARCHAR(96) NOT NULL,
    description VARCHAR(255) NOT NULL,
    ratebook_ref VARCHAR(96) NULL,
    CONSTRAINT pk_product_rider PRIMARY KEY (product_rider_id),
    CONSTRAINT uq_product_rider_1 UNIQUE (product_plan_id, rider_code),
    CONSTRAINT fk_product_rider_product_plan_id FOREIGN KEY (product_plan_id) REFERENCES insurance.product_plan (product_plan_id)
);

CREATE TABLE insurance.product_guideline (
    product_guideline_id BIGINT NOT NULL,
    product_plan_id BIGINT NOT NULL,
    product_rider_id BIGINT NULL,
    guideline_code VARCHAR(96) NOT NULL,
    description VARCHAR(255) NOT NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,
    CONSTRAINT pk_product_guideline PRIMARY KEY (product_guideline_id),
    CONSTRAINT uq_product_guideline_1 UNIQUE (product_plan_id, guideline_code, valid_from),
    CONSTRAINT fk_product_guideline_product_plan_id FOREIGN KEY (product_plan_id) REFERENCES insurance.product_plan (product_plan_id),
    CONSTRAINT fk_product_guideline_product_rider_id FOREIGN KEY (product_rider_id) REFERENCES insurance.product_rider (product_rider_id),
    CONSTRAINT ck_product_guideline_period CHECK (valid_to IS NULL OR valid_to > valid_from)
);

CREATE TABLE insurance.account_plan (
    account_plan_id BIGINT NOT NULL,
    account_id BIGINT NOT NULL,
    product_plan_id BIGINT NOT NULL,
    eligibility_rule VARCHAR(255) NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,
    CONSTRAINT pk_account_plan PRIMARY KEY (account_plan_id),
    CONSTRAINT uq_account_plan_1 UNIQUE (account_id, product_plan_id, valid_from),
    CONSTRAINT fk_account_plan_account_id FOREIGN KEY (account_id) REFERENCES insurance.account (account_id),
    CONSTRAINT fk_account_plan_product_plan_id FOREIGN KEY (product_plan_id) REFERENCES insurance.product_plan (product_plan_id),
    CONSTRAINT ck_account_plan_period CHECK (valid_to IS NULL OR valid_to > valid_from)
);

CREATE TABLE insurance.contract (
    contract_id BIGINT NOT NULL,
    company_id BIGINT NOT NULL,
    product_plan_id BIGINT NOT NULL,
    origin_account_id BIGINT NULL,
    contract_number VARCHAR(96) NOT NULL,
    issued_on DATE NOT NULL,
    status VARCHAR(96) NOT NULL,
    billing_method VARCHAR(96) NOT NULL,
    CONSTRAINT pk_contract PRIMARY KEY (contract_id),
    CONSTRAINT uq_contract_1 UNIQUE (company_id, contract_number),
    CONSTRAINT fk_contract_company_id FOREIGN KEY (company_id) REFERENCES insurance.company (company_id),
    CONSTRAINT fk_contract_product_plan_id FOREIGN KEY (product_plan_id) REFERENCES insurance.product_plan (product_plan_id),
    CONSTRAINT fk_contract_origin_account_id FOREIGN KEY (origin_account_id) REFERENCES insurance.account (account_id)
);

CREATE TABLE insurance.contract_party_role (
    contract_party_role_id BIGINT NOT NULL,
    contract_id BIGINT NOT NULL,
    party_id BIGINT NOT NULL,
    role_code VARCHAR(96) NOT NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,
    CONSTRAINT pk_contract_party_role PRIMARY KEY (contract_party_role_id),
    CONSTRAINT uq_contract_party_role_1 UNIQUE (contract_id, party_id, role_code, valid_from),
    CONSTRAINT fk_contract_party_role_contract_id FOREIGN KEY (contract_id) REFERENCES insurance.contract (contract_id),
    CONSTRAINT fk_contract_party_role_party_id FOREIGN KEY (party_id) REFERENCES insurance.party (party_id),
    CONSTRAINT ck_contract_party_role_period CHECK (valid_to IS NULL OR valid_to > valid_from)
);

CREATE TABLE insurance.contract_benefit (
    contract_benefit_id BIGINT NOT NULL,
    contract_id BIGINT NOT NULL,
    product_rider_id BIGINT NULL,
    benefit_sequence INT NOT NULL,
    benefit_kind VARCHAR(96) NOT NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,
    CONSTRAINT pk_contract_benefit PRIMARY KEY (contract_benefit_id),
    CONSTRAINT uq_contract_benefit_1 UNIQUE (contract_id, benefit_sequence),
    CONSTRAINT fk_contract_benefit_contract_id FOREIGN KEY (contract_id) REFERENCES insurance.contract (contract_id),
    CONSTRAINT fk_contract_benefit_product_rider_id FOREIGN KEY (product_rider_id) REFERENCES insurance.product_rider (product_rider_id),
    CONSTRAINT ck_contract_benefit_period CHECK (valid_to IS NULL OR valid_to > valid_from)
);

CREATE TABLE insurance.benefit_party_role (
    benefit_party_role_id BIGINT NOT NULL,
    contract_benefit_id BIGINT NOT NULL,
    party_id BIGINT NOT NULL,
    role_code VARCHAR(96) NOT NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,
    CONSTRAINT pk_benefit_party_role PRIMARY KEY (benefit_party_role_id),
    CONSTRAINT uq_benefit_party_role_1 UNIQUE (contract_benefit_id, party_id, role_code, valid_from),
    CONSTRAINT fk_benefit_party_role_contract_benefit_id FOREIGN KEY (contract_benefit_id) REFERENCES insurance.contract_benefit (contract_benefit_id),
    CONSTRAINT fk_benefit_party_role_party_id FOREIGN KEY (party_id) REFERENCES insurance.party (party_id),
    CONSTRAINT ck_benefit_party_role_period CHECK (valid_to IS NULL OR valid_to > valid_from)
);

CREATE TABLE insurance.contract_premium (
    contract_premium_id BIGINT NOT NULL,
    contract_benefit_id BIGINT NOT NULL,
    writer_manager_contract_id BIGINT NOT NULL,
    premium_code VARCHAR(96) NOT NULL,
    amount DECIMAL(19,4) NOT NULL,
    currency_code VARCHAR(96) NOT NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,
    CONSTRAINT pk_contract_premium PRIMARY KEY (contract_premium_id),
    CONSTRAINT uq_contract_premium_1 UNIQUE (contract_benefit_id, premium_code, valid_from),
    CONSTRAINT fk_contract_premium_contract_benefit_id FOREIGN KEY (contract_benefit_id) REFERENCES insurance.contract_benefit (contract_benefit_id),
    CONSTRAINT fk_contract_premium_writer_manager_contract_id FOREIGN KEY (writer_manager_contract_id) REFERENCES insurance.manager_contract (manager_contract_id),
    CONSTRAINT ck_contract_premium_period CHECK (valid_to IS NULL OR valid_to > valid_from),
    CONSTRAINT ck_contract_premium_amount CHECK (amount >= 0)
);

CREATE TABLE insurance.commission_allocation (
    commission_allocation_id BIGINT NOT NULL,
    contract_premium_id BIGINT NOT NULL,
    credited_associate_id BIGINT NOT NULL,
    allocation_role VARCHAR(96) NOT NULL,
    share_percent DECIMAL(7,4) NOT NULL,
    amount DECIMAL(19,4) NOT NULL,
    CONSTRAINT pk_commission_allocation PRIMARY KEY (commission_allocation_id),
    CONSTRAINT uq_commission_allocation_1 UNIQUE (contract_premium_id, credited_associate_id, allocation_role),
    CONSTRAINT fk_commission_allocation_contract_premium_id FOREIGN KEY (contract_premium_id) REFERENCES insurance.contract_premium (contract_premium_id),
    CONSTRAINT fk_commission_allocation_credited_associate_id FOREIGN KEY (credited_associate_id) REFERENCES insurance.associate (associate_id),
    CONSTRAINT ck_commission_allocation_share CHECK (share_percent BETWEEN 0 AND 100),
    CONSTRAINT ck_commission_allocation_amount CHECK (amount >= 0)
);

CREATE TABLE insurance.production_credit (
    production_credit_id BIGINT NOT NULL,
    contract_premium_id BIGINT NOT NULL,
    geographic_unit_id BIGINT NOT NULL,
    share_percent DECIMAL(7,4) NOT NULL,
    CONSTRAINT pk_production_credit PRIMARY KEY (production_credit_id),
    CONSTRAINT uq_production_credit_1 UNIQUE (contract_premium_id, geographic_unit_id),
    CONSTRAINT fk_production_credit_contract_premium_id FOREIGN KEY (contract_premium_id) REFERENCES insurance.contract_premium (contract_premium_id),
    CONSTRAINT fk_production_credit_geographic_unit_id FOREIGN KEY (geographic_unit_id) REFERENCES insurance.geographic_unit (geographic_unit_id),
    CONSTRAINT ck_production_credit_share CHECK (share_percent BETWEEN 0 AND 100)
);

CREATE TABLE insurance.underwriting_review (
    underwriting_review_id BIGINT NOT NULL,
    contract_id BIGINT NOT NULL,
    reviewer_person_id BIGINT NOT NULL,
    reviewed_at TIMESTAMP(0) WITHOUT TIME ZONE NOT NULL,
    decision VARCHAR(96) NOT NULL,
    reference VARCHAR(255) NULL,
    CONSTRAINT pk_underwriting_review PRIMARY KEY (underwriting_review_id),
    CONSTRAINT fk_underwriting_review_contract_id FOREIGN KEY (contract_id) REFERENCES insurance.contract (contract_id),
    CONSTRAINT fk_underwriting_review_reviewer_person_id FOREIGN KEY (reviewer_person_id) REFERENCES insurance.person (party_id)
);

CREATE TABLE insurance.contract_status_event (
    contract_status_event_id BIGINT NOT NULL,
    contract_id BIGINT NOT NULL,
    effective_at TIMESTAMP(0) WITHOUT TIME ZONE NOT NULL,
    status_code VARCHAR(96) NOT NULL,
    reason_code VARCHAR(96) NULL,
    CONSTRAINT pk_contract_status_event PRIMARY KEY (contract_status_event_id),
    CONSTRAINT uq_contract_status_event_1 UNIQUE (contract_id, effective_at),
    CONSTRAINT fk_contract_status_event_contract_id FOREIGN KEY (contract_id) REFERENCES insurance.contract (contract_id)
);

CREATE TABLE insurance.invoice (
    invoice_id BIGINT NOT NULL,
    billing_account_id BIGINT NOT NULL,
    account_id BIGINT NOT NULL,
    invoice_number VARCHAR(96) NOT NULL,
    issued_on DATE NOT NULL,
    due_on DATE NOT NULL,
    currency_code VARCHAR(96) NOT NULL,
    CONSTRAINT pk_invoice PRIMARY KEY (invoice_id),
    CONSTRAINT uq_invoice_1 UNIQUE (invoice_number),
    CONSTRAINT fk_invoice_billing_account_id FOREIGN KEY (billing_account_id) REFERENCES insurance.billing_account (billing_account_id),
    CONSTRAINT fk_invoice_account_id FOREIGN KEY (account_id) REFERENCES insurance.account (account_id)
);

CREATE TABLE insurance.invoice_line (
    invoice_line_id BIGINT NOT NULL,
    invoice_id BIGINT NOT NULL,
    contract_premium_id BIGINT NOT NULL,
    line_number INT NOT NULL,
    billed_amount DECIMAL(19,4) NOT NULL,
    CONSTRAINT pk_invoice_line PRIMARY KEY (invoice_line_id),
    CONSTRAINT uq_invoice_line_1 UNIQUE (invoice_id, line_number),
    CONSTRAINT fk_invoice_line_invoice_id FOREIGN KEY (invoice_id) REFERENCES insurance.invoice (invoice_id),
    CONSTRAINT fk_invoice_line_contract_premium_id FOREIGN KEY (contract_premium_id) REFERENCES insurance.contract_premium (contract_premium_id),
    CONSTRAINT ck_invoice_line_billed_amount CHECK (billed_amount >= 0)
);

CREATE TABLE insurance.payment (
    payment_id BIGINT NOT NULL,
    payer_party_id BIGINT NOT NULL,
    payment_reference VARCHAR(96) NOT NULL,
    received_on DATE NOT NULL,
    amount DECIMAL(19,4) NOT NULL,
    currency_code VARCHAR(96) NOT NULL,
    method_code VARCHAR(96) NOT NULL,
    CONSTRAINT pk_payment PRIMARY KEY (payment_id),
    CONSTRAINT uq_payment_1 UNIQUE (payment_reference),
    CONSTRAINT fk_payment_payer_party_id FOREIGN KEY (payer_party_id) REFERENCES insurance.party (party_id),
    CONSTRAINT ck_payment_amount CHECK (amount >= 0)
);

CREATE TABLE insurance.payment_application (
    payment_application_id BIGINT NOT NULL,
    payment_id BIGINT NOT NULL,
    invoice_id BIGINT NOT NULL,
    applied_amount DECIMAL(19,4) NOT NULL,
    applied_at TIMESTAMP(0) WITHOUT TIME ZONE NOT NULL,
    CONSTRAINT pk_payment_application PRIMARY KEY (payment_application_id),
    CONSTRAINT uq_payment_application_1 UNIQUE (payment_id, invoice_id, applied_at),
    CONSTRAINT fk_payment_application_payment_id FOREIGN KEY (payment_id) REFERENCES insurance.payment (payment_id),
    CONSTRAINT fk_payment_application_invoice_id FOREIGN KEY (invoice_id) REFERENCES insurance.invoice (invoice_id),
    CONSTRAINT ck_payment_application_applied CHECK (applied_amount > 0)
);

CREATE TABLE insurance.claim (
    claim_id BIGINT NOT NULL,
    contract_id BIGINT NOT NULL,
    claimant_party_id BIGINT NOT NULL,
    claim_number VARCHAR(96) NOT NULL,
    filed_on DATE NOT NULL,
    loss_date DATE NOT NULL,
    status_code VARCHAR(96) NOT NULL,
    CONSTRAINT pk_claim PRIMARY KEY (claim_id),
    CONSTRAINT uq_claim_1 UNIQUE (claim_number),
    CONSTRAINT fk_claim_contract_id FOREIGN KEY (contract_id) REFERENCES insurance.contract (contract_id),
    CONSTRAINT fk_claim_claimant_party_id FOREIGN KEY (claimant_party_id) REFERENCES insurance.party (party_id)
);

CREATE TABLE insurance.claim_benefit (
    claim_benefit_id BIGINT NOT NULL,
    claim_id BIGINT NOT NULL,
    contract_benefit_id BIGINT NOT NULL,
    decision_code VARCHAR(96) NULL,
    approved_amount DECIMAL(19,4) NULL,
    CONSTRAINT pk_claim_benefit PRIMARY KEY (claim_benefit_id),
    CONSTRAINT uq_claim_benefit_1 UNIQUE (claim_id, contract_benefit_id),
    CONSTRAINT fk_claim_benefit_claim_id FOREIGN KEY (claim_id) REFERENCES insurance.claim (claim_id),
    CONSTRAINT fk_claim_benefit_contract_benefit_id FOREIGN KEY (contract_benefit_id) REFERENCES insurance.contract_benefit (contract_benefit_id),
    CONSTRAINT ck_claim_benefit_approved_amount CHECK (approved_amount >= 0)
);

CREATE TABLE insurance.claim_event (
    claim_event_id BIGINT NOT NULL,
    claim_id BIGINT NOT NULL,
    occurred_at TIMESTAMP(0) WITHOUT TIME ZONE NOT NULL,
    event_type VARCHAR(96) NOT NULL,
    notes VARCHAR(255) NULL,
    CONSTRAINT pk_claim_event PRIMARY KEY (claim_event_id),
    CONSTRAINT fk_claim_event_claim_id FOREIGN KEY (claim_id) REFERENCES insurance.claim (claim_id)
);

CREATE TABLE insurance.claim_document (
    claim_document_id BIGINT NOT NULL,
    claim_id BIGINT NOT NULL,
    document_ref VARCHAR(96) NOT NULL,
    document_type VARCHAR(96) NOT NULL,
    received_on DATE NOT NULL,
    CONSTRAINT pk_claim_document PRIMARY KEY (claim_document_id),
    CONSTRAINT uq_claim_document_1 UNIQUE (claim_id, document_ref),
    CONSTRAINT fk_claim_document_claim_id FOREIGN KEY (claim_id) REFERENCES insurance.claim (claim_id)
);

CREATE TABLE insurance.billing_service_agreement (
    billing_service_agreement_id BIGINT NOT NULL,
    client_account_id BIGINT NOT NULL,
    provider_account_id BIGINT NOT NULL,
    billing_account_id BIGINT NOT NULL,
    fee_amount DECIMAL(19,4) NULL,
    currency_code VARCHAR(96) NULL,
    fee_frequency VARCHAR(96) NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,
    CONSTRAINT pk_billing_service_agreement PRIMARY KEY (billing_service_agreement_id),
    CONSTRAINT uq_billing_service_agreement_1 UNIQUE (client_account_id, provider_account_id, billing_account_id, valid_from),
    CONSTRAINT fk_billing_service_agreement_client_account_id FOREIGN KEY (client_account_id) REFERENCES insurance.account (account_id),
    CONSTRAINT fk_billing_service_agreement_provider_account_id FOREIGN KEY (provider_account_id) REFERENCES insurance.account (account_id),
    CONSTRAINT fk_billing_service_agreement_billing_account_id FOREIGN KEY (billing_account_id) REFERENCES insurance.billing_account (billing_account_id),
    CONSTRAINT ck_billing_service_agreement_period CHECK (valid_to IS NULL OR valid_to > valid_from),
    CONSTRAINT ck_billing_service_agreement_fee_amount CHECK (fee_amount >= 0)
);

CREATE TABLE insurance.contract_agreement (
    contract_agreement_id BIGINT NOT NULL,
    contract_id BIGINT NOT NULL,
    agreement_type VARCHAR(96) NOT NULL,
    agreement_reference VARCHAR(96) NOT NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,
    CONSTRAINT pk_contract_agreement PRIMARY KEY (contract_agreement_id),
    CONSTRAINT uq_contract_agreement_1 UNIQUE (contract_id, agreement_type, agreement_reference, valid_from),
    CONSTRAINT fk_contract_agreement_contract_id FOREIGN KEY (contract_id) REFERENCES insurance.contract (contract_id),
    CONSTRAINT ck_contract_agreement_period CHECK (valid_to IS NULL OR valid_to > valid_from)
);

CREATE EXTENSION IF NOT EXISTS btree_gist WITH SCHEMA extensions;

ALTER TABLE insurance.account_member ADD CONSTRAINT ex_account_member_period EXCLUDE USING gist (account_id WITH =, member_person_id WITH =, daterange(valid_from,valid_to,'[)') WITH &&);

ALTER TABLE insurance.billing_route ADD CONSTRAINT ex_billing_route_period EXCLUDE USING gist (account_id WITH =, line_of_business_id WITH =, employee_class WITH =, daterange(valid_from,valid_to,'[)') WITH &&);

ALTER TABLE insurance.manager_contract ADD CONSTRAINT ex_manager_contract_period EXCLUDE USING gist (writing_number_id WITH =, sit_code WITH =, daterange(valid_from,valid_to,'[)') WITH &&);

ALTER TABLE insurance.contract_premium ADD CONSTRAINT ex_contract_premium_period EXCLUDE USING gist (contract_benefit_id WITH =, premium_code WITH =, daterange(valid_from,valid_to,'[)') WITH &&);

ALTER TABLE insurance.company ENABLE ROW LEVEL SECURITY;

ALTER TABLE insurance.address ENABLE ROW LEVEL SECURITY;

ALTER TABLE insurance.party ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_person_fk1 ON insurance.person (party_id);

ALTER TABLE insurance.person ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_party_address_fk1 ON insurance.party_address (party_id);

CREATE INDEX ix_party_address_fk2 ON insurance.party_address (address_id);

ALTER TABLE insurance.party_address ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_party_alias_fk1 ON insurance.party_alias (party_id);

ALTER TABLE insurance.party_alias ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_party_relationship_fk1 ON insurance.party_relationship (from_party_id);

CREATE INDEX ix_party_relationship_fk2 ON insurance.party_relationship (to_party_id);

ALTER TABLE insurance.party_relationship ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_account_fk1 ON insurance.account (company_id);

CREATE INDEX ix_account_fk2 ON insurance.account (location_address_id);

ALTER TABLE insurance.account ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_account_alias_fk1 ON insurance.account_alias (account_id);

ALTER TABLE insurance.account_alias ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_account_relationship_fk1 ON insurance.account_relationship (member_account_id);

CREATE INDEX ix_account_relationship_fk2 ON insurance.account_relationship (master_account_id);

ALTER TABLE insurance.account_relationship ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_account_member_fk1 ON insurance.account_member (account_id);

CREATE INDEX ix_account_member_fk2 ON insurance.account_member (member_person_id);

ALTER TABLE insurance.account_member ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_billing_account_fk1 ON insurance.billing_account (mailing_address_id);

CREATE INDEX ix_billing_account_fk2 ON insurance.billing_account (responsible_account_id);

ALTER TABLE insurance.billing_account ENABLE ROW LEVEL SECURITY;

ALTER TABLE insurance.line_of_business ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_billing_route_fk1 ON insurance.billing_route (account_id);

CREATE INDEX ix_billing_route_fk2 ON insurance.billing_route (billing_account_id);

CREATE INDEX ix_billing_route_fk3 ON insurance.billing_route (line_of_business_id);

ALTER TABLE insurance.billing_route ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_administrator_fk1 ON insurance.administrator (person_id);

ALTER TABLE insurance.administrator ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_account_admin_assignment_fk1 ON insurance.account_admin_assignment (account_id);

CREATE INDEX ix_account_admin_assignment_fk2 ON insurance.account_admin_assignment (administrator_id);

CREATE INDEX ix_account_admin_assignment_fk3 ON insurance.account_admin_assignment (line_of_business_id);

ALTER TABLE insurance.account_admin_assignment ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_associate_fk1 ON insurance.associate (person_id);

ALTER TABLE insurance.associate ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_license_fk1 ON insurance.license (associate_id);

CREATE INDEX ix_license_fk2 ON insurance.license (line_of_business_id);

ALTER TABLE insurance.license ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_writing_number_fk1 ON insurance.writing_number (associate_id);

CREATE INDEX ix_writing_number_fk2 ON insurance.writing_number (company_id);

ALTER TABLE insurance.writing_number ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_writing_authorization_fk1 ON insurance.writing_authorization (writing_number_id);

CREATE INDEX ix_writing_authorization_fk2 ON insurance.writing_authorization (license_id);

ALTER TABLE insurance.writing_authorization ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_manager_contract_fk1 ON insurance.manager_contract (writing_number_id);

ALTER TABLE insurance.manager_contract ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_manager_upline_fk1 ON insurance.manager_upline (manager_contract_id);

CREATE INDEX ix_manager_upline_fk2 ON insurance.manager_upline (upline_associate_id);

ALTER TABLE insurance.manager_upline ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_account_service_fk1 ON insurance.account_service (account_id);

CREATE INDEX ix_account_service_fk2 ON insurance.account_service (manager_contract_id);

ALTER TABLE insurance.account_service ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_associate_relationship_fk1 ON insurance.associate_relationship (from_associate_id);

CREATE INDEX ix_associate_relationship_fk2 ON insurance.associate_relationship (to_associate_id);

ALTER TABLE insurance.associate_relationship ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_commission_beneficiary_fk1 ON insurance.commission_beneficiary (associate_id);

CREATE INDEX ix_commission_beneficiary_fk2 ON insurance.commission_beneficiary (beneficiary_party_id);

ALTER TABLE insurance.commission_beneficiary ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_geographic_unit_fk1 ON insurance.geographic_unit (parent_unit_id);

ALTER TABLE insurance.geographic_unit ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_associate_geography_fk1 ON insurance.associate_geography (associate_id);

CREATE INDEX ix_associate_geography_fk2 ON insurance.associate_geography (geographic_unit_id);

ALTER TABLE insurance.associate_geography ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_product_series_fk1 ON insurance.product_series (line_of_business_id);

ALTER TABLE insurance.product_series ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_product_plan_fk1 ON insurance.product_plan (product_series_id);

ALTER TABLE insurance.product_plan ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_product_rider_fk1 ON insurance.product_rider (product_plan_id);

ALTER TABLE insurance.product_rider ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_product_guideline_fk1 ON insurance.product_guideline (product_plan_id);

CREATE INDEX ix_product_guideline_fk2 ON insurance.product_guideline (product_rider_id);

ALTER TABLE insurance.product_guideline ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_account_plan_fk1 ON insurance.account_plan (account_id);

CREATE INDEX ix_account_plan_fk2 ON insurance.account_plan (product_plan_id);

ALTER TABLE insurance.account_plan ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_contract_fk1 ON insurance.contract (company_id);

CREATE INDEX ix_contract_fk2 ON insurance.contract (product_plan_id);

CREATE INDEX ix_contract_fk3 ON insurance.contract (origin_account_id);

ALTER TABLE insurance.contract ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_contract_party_role_fk1 ON insurance.contract_party_role (contract_id);

CREATE INDEX ix_contract_party_role_fk2 ON insurance.contract_party_role (party_id);

ALTER TABLE insurance.contract_party_role ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_contract_benefit_fk1 ON insurance.contract_benefit (contract_id);

CREATE INDEX ix_contract_benefit_fk2 ON insurance.contract_benefit (product_rider_id);

ALTER TABLE insurance.contract_benefit ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_benefit_party_role_fk1 ON insurance.benefit_party_role (contract_benefit_id);

CREATE INDEX ix_benefit_party_role_fk2 ON insurance.benefit_party_role (party_id);

ALTER TABLE insurance.benefit_party_role ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_contract_premium_fk1 ON insurance.contract_premium (contract_benefit_id);

CREATE INDEX ix_contract_premium_fk2 ON insurance.contract_premium (writer_manager_contract_id);

ALTER TABLE insurance.contract_premium ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_commission_allocation_fk1 ON insurance.commission_allocation (contract_premium_id);

CREATE INDEX ix_commission_allocation_fk2 ON insurance.commission_allocation (credited_associate_id);

ALTER TABLE insurance.commission_allocation ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_production_credit_fk1 ON insurance.production_credit (contract_premium_id);

CREATE INDEX ix_production_credit_fk2 ON insurance.production_credit (geographic_unit_id);

ALTER TABLE insurance.production_credit ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_underwriting_review_fk1 ON insurance.underwriting_review (contract_id);

CREATE INDEX ix_underwriting_review_fk2 ON insurance.underwriting_review (reviewer_person_id);

ALTER TABLE insurance.underwriting_review ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_contract_status_event_fk1 ON insurance.contract_status_event (contract_id);

ALTER TABLE insurance.contract_status_event ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_invoice_fk1 ON insurance.invoice (billing_account_id);

CREATE INDEX ix_invoice_fk2 ON insurance.invoice (account_id);

ALTER TABLE insurance.invoice ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_invoice_line_fk1 ON insurance.invoice_line (invoice_id);

CREATE INDEX ix_invoice_line_fk2 ON insurance.invoice_line (contract_premium_id);

ALTER TABLE insurance.invoice_line ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_payment_fk1 ON insurance.payment (payer_party_id);

ALTER TABLE insurance.payment ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_payment_application_fk1 ON insurance.payment_application (payment_id);

CREATE INDEX ix_payment_application_fk2 ON insurance.payment_application (invoice_id);

ALTER TABLE insurance.payment_application ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_claim_fk1 ON insurance.claim (contract_id);

CREATE INDEX ix_claim_fk2 ON insurance.claim (claimant_party_id);

ALTER TABLE insurance.claim ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_claim_benefit_fk1 ON insurance.claim_benefit (claim_id);

CREATE INDEX ix_claim_benefit_fk2 ON insurance.claim_benefit (contract_benefit_id);

ALTER TABLE insurance.claim_benefit ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_claim_event_fk1 ON insurance.claim_event (claim_id);

ALTER TABLE insurance.claim_event ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_claim_document_fk1 ON insurance.claim_document (claim_id);

ALTER TABLE insurance.claim_document ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_billing_service_agreement_fk1 ON insurance.billing_service_agreement (client_account_id);

CREATE INDEX ix_billing_service_agreement_fk2 ON insurance.billing_service_agreement (provider_account_id);

CREATE INDEX ix_billing_service_agreement_fk3 ON insurance.billing_service_agreement (billing_account_id);

ALTER TABLE insurance.billing_service_agreement ENABLE ROW LEVEL SECURITY;

CREATE INDEX ix_contract_agreement_fk1 ON insurance.contract_agreement (contract_id);

ALTER TABLE insurance.contract_agreement ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON SCHEMA insurance, lake, analytics FROM PUBLIC, anon, authenticated;

REVOKE ALL ON ALL TABLES IN SCHEMA insurance FROM PUBLIC, anon, authenticated;

COMMIT;

SELECT 'core_schema_created' AS status, 51 AS business_tables;

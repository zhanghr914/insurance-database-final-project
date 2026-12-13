-- Insurance enterprise data model, Part I
-- Target: Microsoft SQL Server. Use as a script file for Erwin reverse engineering.
-- Cross-row and temporal business rules are documented in the Word report.

-- Company-code namespace for employer and writing-number identities.
CREATE TABLE [dbo].[Company] (
    [CompanyId] BIGINT NOT NULL,
    [CompanyCode] NVARCHAR(96) NOT NULL,
    [CompanyName] NVARCHAR(255) NOT NULL,
    CONSTRAINT [PK_Company] PRIMARY KEY ([CompanyId]),
    CONSTRAINT [UQ_Company_1] UNIQUE ([CompanyCode])
);

-- Reusable normalized location or postal address. AddressKey represents the normalized complete postal tuple.
CREATE TABLE [dbo].[Address] (
    [AddressId] BIGINT NOT NULL,
    [AddressKey] NVARCHAR(96) NOT NULL,
    [Line1] NVARCHAR(255) NOT NULL,
    [Line2] NVARCHAR(255) NULL,
    [City] NVARCHAR(255) NOT NULL,
    [StateCode] NVARCHAR(96) NOT NULL,
    [PostalCode] NVARCHAR(96) NOT NULL,
    [CountryCode] NVARCHAR(96) NOT NULL,
    CONSTRAINT [PK_Address] PRIMARY KEY ([AddressId]),
    CONSTRAINT [UQ_Address_1] UNIQUE ([AddressKey])
);

-- Canonical policy participant. PartyKind is Person, Organization, or Trust.
CREATE TABLE [dbo].[Party] (
    [PartyId] BIGINT NOT NULL,
    [PartyKind] NVARCHAR(96) NOT NULL,
    [DisplayName] NVARCHAR(255) NOT NULL,
    CONSTRAINT [PK_Party] PRIMARY KEY ([PartyId])
);

-- Personal details for a human party. A legal organization or trust may be a party without a Person row.
CREATE TABLE [dbo].[Person] (
    [PartyId] BIGINT NOT NULL,
    [GivenName] NVARCHAR(255) NOT NULL,
    [FamilyName] NVARCHAR(255) NOT NULL,
    [BirthDate] DATE NULL,
    [PreferredLanguage] NVARCHAR(96) NULL,
    CONSTRAINT [PK_Person] PRIMARY KEY ([PartyId]),
    CONSTRAINT [FK_Person_PartyId] FOREIGN KEY ([PartyId]) REFERENCES [dbo].[Party] ([PartyId])
);

-- Dated mailing, residential, or business address of a party.
CREATE TABLE [dbo].[PartyAddress] (
    [PartyAddressId] BIGINT NOT NULL,
    [PartyId] BIGINT NOT NULL,
    [AddressId] BIGINT NOT NULL,
    [AddressUse] NVARCHAR(96) NOT NULL,
    [ValidFrom] DATE NOT NULL,
    [ValidTo] DATE NULL,
    CONSTRAINT [PK_PartyAddress] PRIMARY KEY ([PartyAddressId]),
    CONSTRAINT [UQ_PartyAddress_1] UNIQUE ([PartyId], [AddressId], [AddressUse], [ValidFrom]),
    CONSTRAINT [FK_PartyAddress_PartyId] FOREIGN KEY ([PartyId]) REFERENCES [dbo].[Party] ([PartyId]),
    CONSTRAINT [FK_PartyAddress_AddressId] FOREIGN KEY ([AddressId]) REFERENCES [dbo].[Address] ([AddressId])
);

-- Original customer identifier and values from a source system.
CREATE TABLE [dbo].[PartyAlias] (
    [PartyAliasId] BIGINT NOT NULL,
    [PartyId] BIGINT NOT NULL,
    [SourceSystem] NVARCHAR(96) NOT NULL,
    [SourceRowKey] NVARCHAR(96) NOT NULL,
    [OriginalPayload] NVARCHAR(MAX) NOT NULL,
    CONSTRAINT [PK_PartyAlias] PRIMARY KEY ([PartyAliasId]),
    CONSTRAINT [UQ_PartyAlias_1] UNIQUE ([SourceSystem], [SourceRowKey]),
    CONSTRAINT [FK_PartyAlias_PartyId] FOREIGN KEY ([PartyId]) REFERENCES [dbo].[Party] ([PartyId])
);

-- Directed relationship between parties, such as parent of or establishes trust.
CREATE TABLE [dbo].[PartyRelationship] (
    [PartyRelationshipId] BIGINT NOT NULL,
    [FromPartyId] BIGINT NOT NULL,
    [ToPartyId] BIGINT NOT NULL,
    [RelationshipType] NVARCHAR(96) NOT NULL,
    [ValidFrom] DATE NOT NULL,
    [ValidTo] DATE NULL,
    CONSTRAINT [PK_PartyRelationship] PRIMARY KEY ([PartyRelationshipId]),
    CONSTRAINT [UQ_PartyRelationship_1] UNIQUE ([FromPartyId], [ToPartyId], [RelationshipType], [ValidFrom]),
    CONSTRAINT [FK_PartyRelationship_FromPartyId] FOREIGN KEY ([FromPartyId]) REFERENCES [dbo].[Party] ([PartyId]),
    CONSTRAINT [FK_PartyRelationship_ToPartyId] FOREIGN KEY ([ToPartyId]) REFERENCES [dbo].[Party] ([PartyId])
);

-- Canonical employer or group account in a company namespace. NormalizedName is the standardized legal name.
CREATE TABLE [dbo].[Account] (
    [AccountId] BIGINT NOT NULL,
    [CompanyId] BIGINT NOT NULL,
    [LocationAddressId] BIGINT NOT NULL,
    [AccountName] NVARCHAR(255) NOT NULL,
    [NormalizedName] NVARCHAR(255) NOT NULL,
    [EstablishedOn] DATE NULL,
    [Status] NVARCHAR(96) NOT NULL,
    CONSTRAINT [PK_Account] PRIMARY KEY ([AccountId]),
    CONSTRAINT [UQ_Account_1] UNIQUE ([CompanyId], [NormalizedName], [LocationAddressId]),
    CONSTRAINT [FK_Account_CompanyId] FOREIGN KEY ([CompanyId]) REFERENCES [dbo].[Company] ([CompanyId]),
    CONSTRAINT [FK_Account_LocationAddressId] FOREIGN KEY ([LocationAddressId]) REFERENCES [dbo].[Address] ([AddressId])
);

-- Immutable source row for an account, with original values and the canonical match decision.
CREATE TABLE [dbo].[AccountAlias] (
    [AccountAliasId] BIGINT NOT NULL,
    [AccountId] BIGINT NOT NULL,
    [SourceSystem] NVARCHAR(96) NOT NULL,
    [SourceRowKey] NVARCHAR(96) NOT NULL,
    [OriginalPayload] NVARCHAR(MAX) NOT NULL,
    [MatchDecision] NVARCHAR(96) NOT NULL,
    [ImportedAt] DATETIME2(0) NOT NULL,
    CONSTRAINT [PK_AccountAlias] PRIMARY KEY ([AccountAliasId]),
    CONSTRAINT [UQ_AccountAlias_1] UNIQUE ([SourceSystem], [SourceRowKey]),
    CONSTRAINT [FK_AccountAlias_AccountId] FOREIGN KEY ([AccountId]) REFERENCES [dbo].[Account] ([AccountId])
);

-- Directed relationship from a member account to a master, distinguished by program.
CREATE TABLE [dbo].[AccountRelationship] (
    [AccountRelationshipId] BIGINT NOT NULL,
    [MemberAccountId] BIGINT NOT NULL,
    [MasterAccountId] BIGINT NOT NULL,
    [RelationshipType] NVARCHAR(96) NOT NULL,
    [ProgramCode] NVARCHAR(96) NOT NULL,
    [ValidFrom] DATE NOT NULL,
    [ValidTo] DATE NULL,
    CONSTRAINT [PK_AccountRelationship] PRIMARY KEY ([AccountRelationshipId]),
    CONSTRAINT [UQ_AccountRelationship_1] UNIQUE ([MemberAccountId], [MasterAccountId], [RelationshipType], [ProgramCode], [ValidFrom]),
    CONSTRAINT [FK_AccountRelationship_MemberAccountId] FOREIGN KEY ([MemberAccountId]) REFERENCES [dbo].[Account] ([AccountId]),
    CONSTRAINT [FK_AccountRelationship_MasterAccountId] FOREIGN KEY ([MasterAccountId]) REFERENCES [dbo].[Account] ([AccountId])
);

-- One period of employment or membership linking a person to an account.
CREATE TABLE [dbo].[AccountMember] (
    [AccountMemberId] BIGINT NOT NULL,
    [AccountId] BIGINT NOT NULL,
    [MemberPersonId] BIGINT NOT NULL,
    [MemberClass] NVARCHAR(96) NOT NULL,
    [ValidFrom] DATE NOT NULL,
    [ValidTo] DATE NULL,
    CONSTRAINT [PK_AccountMember] PRIMARY KEY ([AccountMemberId]),
    CONSTRAINT [UQ_AccountMember_1] UNIQUE ([AccountId], [MemberPersonId], [ValidFrom]),
    CONSTRAINT [FK_AccountMember_AccountId] FOREIGN KEY ([AccountId]) REFERENCES [dbo].[Account] ([AccountId]),
    CONSTRAINT [FK_AccountMember_MemberPersonId] FOREIGN KEY ([MemberPersonId]) REFERENCES [dbo].[Person] ([PartyId])
);

-- Billing destination that can be shared across employer accounts. A billing account can have a responsible account.
CREATE TABLE [dbo].[BillingAccount] (
    [BillingAccountId] BIGINT NOT NULL,
    [MailingAddressId] BIGINT NOT NULL,
    [ResponsibleAccountId] BIGINT NULL,
    [BillingName] NVARCHAR(255) NOT NULL,
    [BillingReference] NVARCHAR(96) NOT NULL,
    CONSTRAINT [PK_BillingAccount] PRIMARY KEY ([BillingAccountId]),
    CONSTRAINT [UQ_BillingAccount_1] UNIQUE ([BillingReference]),
    CONSTRAINT [FK_BillingAccount_MailingAddressId] FOREIGN KEY ([MailingAddressId]) REFERENCES [dbo].[Address] ([AddressId]),
    CONSTRAINT [FK_BillingAccount_ResponsibleAccountId] FOREIGN KEY ([ResponsibleAccountId]) REFERENCES [dbo].[Account] ([AccountId])
);

-- Product family such as FSA, Life, or Accident and Health.
CREATE TABLE [dbo].[LineOfBusiness] (
    [LineOfBusinessId] BIGINT NOT NULL,
    [LineCode] NVARCHAR(96) NOT NULL,
    [Name] NVARCHAR(255) NOT NULL,
    CONSTRAINT [PK_LineOfBusiness] PRIMARY KEY ([LineOfBusinessId]),
    CONSTRAINT [UQ_LineOfBusiness_1] UNIQUE ([LineCode])
);

-- Dated routing rule by employer, line of business, and employee class. ALL is the fallback class.
CREATE TABLE [dbo].[BillingRoute] (
    [BillingRouteId] BIGINT NOT NULL,
    [AccountId] BIGINT NOT NULL,
    [BillingAccountId] BIGINT NOT NULL,
    [LineOfBusinessId] BIGINT NOT NULL,
    [EmployeeClass] NVARCHAR(96) NOT NULL,
    [ValidFrom] DATE NOT NULL,
    [ValidTo] DATE NULL,
    CONSTRAINT [PK_BillingRoute] PRIMARY KEY ([BillingRouteId]),
    CONSTRAINT [UQ_BillingRoute_1] UNIQUE ([AccountId], [LineOfBusinessId], [EmployeeClass], [ValidFrom]),
    CONSTRAINT [FK_BillingRoute_AccountId] FOREIGN KEY ([AccountId]) REFERENCES [dbo].[Account] ([AccountId]),
    CONSTRAINT [FK_BillingRoute_BillingAccountId] FOREIGN KEY ([BillingAccountId]) REFERENCES [dbo].[BillingAccount] ([BillingAccountId]),
    CONSTRAINT [FK_BillingRoute_LineOfBusinessId] FOREIGN KEY ([LineOfBusinessId]) REFERENCES [dbo].[LineOfBusiness] ([LineOfBusinessId])
);

-- Individual who administers one or more account or billing operations.
CREATE TABLE [dbo].[Administrator] (
    [AdministratorId] BIGINT NOT NULL,
    [PersonId] BIGINT NOT NULL,
    [BusinessEmail] NVARCHAR(255) NULL,
    CONSTRAINT [PK_Administrator] PRIMARY KEY ([AdministratorId]),
    CONSTRAINT [UQ_Administrator_1] UNIQUE ([PersonId]),
    CONSTRAINT [FK_Administrator_PersonId] FOREIGN KEY ([PersonId]) REFERENCES [dbo].[Person] ([PartyId])
);

-- Dated administrator assignment scoped to account, product line and role.
CREATE TABLE [dbo].[AccountAdminAssignment] (
    [AccountAdminAssignmentId] BIGINT NOT NULL,
    [AccountId] BIGINT NOT NULL,
    [AdministratorId] BIGINT NOT NULL,
    [LineOfBusinessId] BIGINT NOT NULL,
    [AdminRole] NVARCHAR(96) NOT NULL,
    [ValidFrom] DATE NOT NULL,
    [ValidTo] DATE NULL,
    CONSTRAINT [PK_AccountAdminAssignment] PRIMARY KEY ([AccountAdminAssignmentId]),
    CONSTRAINT [UQ_AccountAdminAssignment_1] UNIQUE ([AccountId], [AdministratorId], [LineOfBusinessId], [AdminRole], [ValidFrom]),
    CONSTRAINT [FK_AccountAdminAssignment_AccountId] FOREIGN KEY ([AccountId]) REFERENCES [dbo].[Account] ([AccountId]),
    CONSTRAINT [FK_AccountAdminAssignment_AdministratorId] FOREIGN KEY ([AdministratorId]) REFERENCES [dbo].[Administrator] ([AdministratorId]),
    CONSTRAINT [FK_AccountAdminAssignment_LineOfBusinessId] FOREIGN KEY ([LineOfBusinessId]) REFERENCES [dbo].[LineOfBusiness] ([LineOfBusinessId])
);

-- Insurance producer with a stable identity separate from personal details.
CREATE TABLE [dbo].[Associate] (
    [AssociateId] BIGINT NOT NULL,
    [PersonId] BIGINT NOT NULL,
    [AssociateCode] NVARCHAR(96) NOT NULL,
    [TenureDate] DATE NULL,
    CONSTRAINT [PK_Associate] PRIMARY KEY ([AssociateId]),
    CONSTRAINT [UQ_Associate_1] UNIQUE ([AssociateCode]),
    CONSTRAINT [UQ_Associate_2] UNIQUE ([PersonId]),
    CONSTRAINT [FK_Associate_PersonId] FOREIGN KEY ([PersonId]) REFERENCES [dbo].[Person] ([PartyId])
);

-- Authorization for an associate to sell a product line in a jurisdiction.
CREATE TABLE [dbo].[License] (
    [LicenseId] BIGINT NOT NULL,
    [AssociateId] BIGINT NOT NULL,
    [LineOfBusinessId] BIGINT NOT NULL,
    [StateCode] NVARCHAR(96) NOT NULL,
    [LicenseNumber] NVARCHAR(96) NOT NULL,
    [IssuedOn] DATE NOT NULL,
    [ExpiresOn] DATE NULL,
    CONSTRAINT [PK_License] PRIMARY KEY ([LicenseId]),
    CONSTRAINT [UQ_License_1] UNIQUE ([StateCode], [LicenseNumber], [LineOfBusinessId], [IssuedOn]),
    CONSTRAINT [FK_License_AssociateId] FOREIGN KEY ([AssociateId]) REFERENCES [dbo].[Associate] ([AssociateId]),
    CONSTRAINT [FK_License_LineOfBusinessId] FOREIGN KEY ([LineOfBusinessId]) REFERENCES [dbo].[LineOfBusiness] ([LineOfBusinessId])
);

-- Company-issued writing identifier belonging to one associate.
CREATE TABLE [dbo].[WritingNumber] (
    [WritingNumberId] BIGINT NOT NULL,
    [AssociateId] BIGINT NOT NULL,
    [CompanyId] BIGINT NOT NULL,
    [NumberCode] NVARCHAR(96) NOT NULL,
    [IssuedOn] DATE NOT NULL,
    [TerminatedOn] DATE NULL,
    CONSTRAINT [PK_WritingNumber] PRIMARY KEY ([WritingNumberId]),
    CONSTRAINT [UQ_WritingNumber_1] UNIQUE ([CompanyId], [NumberCode]),
    CONSTRAINT [FK_WritingNumber_AssociateId] FOREIGN KEY ([AssociateId]) REFERENCES [dbo].[Associate] ([AssociateId]),
    CONSTRAINT [FK_WritingNumber_CompanyId] FOREIGN KEY ([CompanyId]) REFERENCES [dbo].[Company] ([CompanyId])
);

-- Link between a writing number and a license that authorizes its use.
CREATE TABLE [dbo].[WritingAuthorization] (
    [WritingAuthorizationId] BIGINT NOT NULL,
    [WritingNumberId] BIGINT NOT NULL,
    [LicenseId] BIGINT NOT NULL,
    [ValidFrom] DATE NOT NULL,
    [ValidTo] DATE NULL,
    CONSTRAINT [PK_WritingAuthorization] PRIMARY KEY ([WritingAuthorizationId]),
    CONSTRAINT [UQ_WritingAuthorization_1] UNIQUE ([WritingNumberId], [LicenseId], [ValidFrom]),
    CONSTRAINT [FK_WritingAuthorization_WritingNumberId] FOREIGN KEY ([WritingNumberId]) REFERENCES [dbo].[WritingNumber] ([WritingNumberId]),
    CONSTRAINT [FK_WritingAuthorization_LicenseId] FOREIGN KEY ([LicenseId]) REFERENCES [dbo].[License] ([LicenseId])
);

-- Effective-dated SitCode version under a writing number, with the relevant selling state.
CREATE TABLE [dbo].[ManagerContract] (
    [ManagerContractId] BIGINT NOT NULL,
    [WritingNumberId] BIGINT NOT NULL,
    [SitCode] NVARCHAR(96) NOT NULL,
    [JurisdictionState] NVARCHAR(96) NOT NULL,
    [ValidFrom] DATE NOT NULL,
    [ValidTo] DATE NULL,
    CONSTRAINT [PK_ManagerContract] PRIMARY KEY ([ManagerContractId]),
    CONSTRAINT [UQ_ManagerContract_1] UNIQUE ([WritingNumberId], [SitCode], [ValidFrom]),
    CONSTRAINT [FK_ManagerContract_WritingNumberId] FOREIGN KEY ([WritingNumberId]) REFERENCES [dbo].[WritingNumber] ([WritingNumberId])
);

-- Named upline for a SitCode version, such as DSC, RSC, SSC or TD.
CREATE TABLE [dbo].[ManagerUpline] (
    [ManagerUplineId] BIGINT NOT NULL,
    [ManagerContractId] BIGINT NOT NULL,
    [UplineAssociateId] BIGINT NOT NULL,
    [LevelCode] NVARCHAR(96) NOT NULL,
    CONSTRAINT [PK_ManagerUpline] PRIMARY KEY ([ManagerUplineId]),
    CONSTRAINT [UQ_ManagerUpline_1] UNIQUE ([ManagerContractId], [LevelCode]),
    CONSTRAINT [FK_ManagerUpline_ManagerContractId] FOREIGN KEY ([ManagerContractId]) REFERENCES [dbo].[ManagerContract] ([ManagerContractId]),
    CONSTRAINT [FK_ManagerUpline_UplineAssociateId] FOREIGN KEY ([UplineAssociateId]) REFERENCES [dbo].[Associate] ([AssociateId])
);

-- Dated servicing role assigned to an account under a particular SitCode version.
CREATE TABLE [dbo].[AccountService] (
    [AccountServiceId] BIGINT NOT NULL,
    [AccountId] BIGINT NOT NULL,
    [ManagerContractId] BIGINT NOT NULL,
    [ServiceRole] NVARCHAR(96) NOT NULL,
    [ValidFrom] DATE NOT NULL,
    [ValidTo] DATE NULL,
    CONSTRAINT [PK_AccountService] PRIMARY KEY ([AccountServiceId]),
    CONSTRAINT [UQ_AccountService_1] UNIQUE ([AccountId], [ManagerContractId], [ServiceRole], [ValidFrom]),
    CONSTRAINT [FK_AccountService_AccountId] FOREIGN KEY ([AccountId]) REFERENCES [dbo].[Account] ([AccountId]),
    CONSTRAINT [FK_AccountService_ManagerContractId] FOREIGN KEY ([ManagerContractId]) REFERENCES [dbo].[ManagerContract] ([ManagerContractId])
);

-- Dated directed broker or recruiter relationship between associates.
CREATE TABLE [dbo].[AssociateRelationship] (
    [AssociateRelationshipId] BIGINT NOT NULL,
    [FromAssociateId] BIGINT NOT NULL,
    [ToAssociateId] BIGINT NOT NULL,
    [RelationshipType] NVARCHAR(96) NOT NULL,
    [ValidFrom] DATE NOT NULL,
    [ValidTo] DATE NULL,
    CONSTRAINT [PK_AssociateRelationship] PRIMARY KEY ([AssociateRelationshipId]),
    CONSTRAINT [UQ_AssociateRelationship_1] UNIQUE ([FromAssociateId], [ToAssociateId], [RelationshipType], [ValidFrom]),
    CONSTRAINT [FK_AssociateRelationship_FromAssociateId] FOREIGN KEY ([FromAssociateId]) REFERENCES [dbo].[Associate] ([AssociateId]),
    CONSTRAINT [FK_AssociateRelationship_ToAssociateId] FOREIGN KEY ([ToAssociateId]) REFERENCES [dbo].[Associate] ([AssociateId])
);

-- Party designated to receive an associate's commission after death.
CREATE TABLE [dbo].[CommissionBeneficiary] (
    [CommissionBeneficiaryId] BIGINT NOT NULL,
    [AssociateId] BIGINT NOT NULL,
    [BeneficiaryPartyId] BIGINT NOT NULL,
    [SharePercent] DECIMAL(7,4) NOT NULL,
    [ValidFrom] DATE NOT NULL,
    [ValidTo] DATE NULL,
    CONSTRAINT [PK_CommissionBeneficiary] PRIMARY KEY ([CommissionBeneficiaryId]),
    CONSTRAINT [UQ_CommissionBeneficiary_1] UNIQUE ([AssociateId], [BeneficiaryPartyId], [ValidFrom]),
    CONSTRAINT [FK_CommissionBeneficiary_AssociateId] FOREIGN KEY ([AssociateId]) REFERENCES [dbo].[Associate] ([AssociateId]),
    CONSTRAINT [FK_CommissionBeneficiary_BeneficiaryPartyId] FOREIGN KEY ([BeneficiaryPartyId]) REFERENCES [dbo].[Party] ([PartyId])
);

-- Effective-dated geographic hierarchy node. UnitType identifies territory, state operation, region, or district.
CREATE TABLE [dbo].[GeographicUnit] (
    [GeographicUnitId] BIGINT NOT NULL,
    [ParentUnitId] BIGINT NULL,
    [UnitCode] NVARCHAR(96) NOT NULL,
    [UnitName] NVARCHAR(255) NOT NULL,
    [UnitType] NVARCHAR(96) NOT NULL,
    [ValidFrom] DATE NOT NULL,
    [ValidTo] DATE NULL,
    CONSTRAINT [PK_GeographicUnit] PRIMARY KEY ([GeographicUnitId]),
    CONSTRAINT [UQ_GeographicUnit_1] UNIQUE ([UnitType], [UnitCode], [ValidFrom]),
    CONSTRAINT [FK_GeographicUnit_ParentUnitId] FOREIGN KEY ([ParentUnitId]) REFERENCES [dbo].[GeographicUnit] ([GeographicUnitId])
);

-- Dated geographic assignment independent of the associate's SitCode hierarchy.
CREATE TABLE [dbo].[AssociateGeography] (
    [AssociateGeographyId] BIGINT NOT NULL,
    [AssociateId] BIGINT NOT NULL,
    [GeographicUnitId] BIGINT NOT NULL,
    [GeoRole] NVARCHAR(96) NOT NULL,
    [ValidFrom] DATE NOT NULL,
    [ValidTo] DATE NULL,
    CONSTRAINT [PK_AssociateGeography] PRIMARY KEY ([AssociateGeographyId]),
    CONSTRAINT [UQ_AssociateGeography_1] UNIQUE ([AssociateId], [GeographicUnitId], [GeoRole], [ValidFrom]),
    CONSTRAINT [FK_AssociateGeography_AssociateId] FOREIGN KEY ([AssociateId]) REFERENCES [dbo].[Associate] ([AssociateId]),
    CONSTRAINT [FK_AssociateGeography_GeographicUnitId] FOREIGN KEY ([GeographicUnitId]) REFERENCES [dbo].[GeographicUnit] ([GeographicUnitId])
);

-- Marketed product series in one line of business.
CREATE TABLE [dbo].[ProductSeries] (
    [ProductSeriesId] BIGINT NOT NULL,
    [LineOfBusinessId] BIGINT NOT NULL,
    [SeriesCode] NVARCHAR(96) NOT NULL,
    [Name] NVARCHAR(255) NOT NULL,
    CONSTRAINT [PK_ProductSeries] PRIMARY KEY ([ProductSeriesId]),
    CONSTRAINT [UQ_ProductSeries_1] UNIQUE ([LineOfBusinessId], [SeriesCode]),
    CONSTRAINT [FK_ProductSeries_LineOfBusinessId] FOREIGN KEY ([LineOfBusinessId]) REFERENCES [dbo].[LineOfBusiness] ([LineOfBusinessId])
);

-- Insurable plan version under a series, with a ratebook reference.
CREATE TABLE [dbo].[ProductPlan] (
    [ProductPlanId] BIGINT NOT NULL,
    [ProductSeriesId] BIGINT NOT NULL,
    [PlanCode] NVARCHAR(96) NOT NULL,
    [PlanName] NVARCHAR(255) NOT NULL,
    [RatebookRef] NVARCHAR(96) NULL,
    [ValidFrom] DATE NOT NULL,
    [ValidTo] DATE NULL,
    CONSTRAINT [PK_ProductPlan] PRIMARY KEY ([ProductPlanId]),
    CONSTRAINT [UQ_ProductPlan_1] UNIQUE ([ProductSeriesId], [PlanCode], [ValidFrom]),
    CONSTRAINT [FK_ProductPlan_ProductSeriesId] FOREIGN KEY ([ProductSeriesId]) REFERENCES [dbo].[ProductSeries] ([ProductSeriesId])
);

-- Optional rider offered under a product plan.
CREATE TABLE [dbo].[ProductRider] (
    [ProductRiderId] BIGINT NOT NULL,
    [ProductPlanId] BIGINT NOT NULL,
    [RiderCode] NVARCHAR(96) NOT NULL,
    [Description] NVARCHAR(255) NOT NULL,
    [RatebookRef] NVARCHAR(96) NULL,
    CONSTRAINT [PK_ProductRider] PRIMARY KEY ([ProductRiderId]),
    CONSTRAINT [UQ_ProductRider_1] UNIQUE ([ProductPlanId], [RiderCode]),
    CONSTRAINT [FK_ProductRider_ProductPlanId] FOREIGN KEY ([ProductPlanId]) REFERENCES [dbo].[ProductPlan] ([ProductPlanId])
);

-- Effective plan guideline with optional rider scope.
CREATE TABLE [dbo].[ProductGuideline] (
    [ProductGuidelineId] BIGINT NOT NULL,
    [ProductPlanId] BIGINT NOT NULL,
    [ProductRiderId] BIGINT NULL,
    [GuidelineCode] NVARCHAR(96) NOT NULL,
    [Description] NVARCHAR(255) NOT NULL,
    [ValidFrom] DATE NOT NULL,
    [ValidTo] DATE NULL,
    CONSTRAINT [PK_ProductGuideline] PRIMARY KEY ([ProductGuidelineId]),
    CONSTRAINT [UQ_ProductGuideline_1] UNIQUE ([ProductPlanId], [GuidelineCode], [ValidFrom]),
    CONSTRAINT [FK_ProductGuideline_ProductPlanId] FOREIGN KEY ([ProductPlanId]) REFERENCES [dbo].[ProductPlan] ([ProductPlanId]),
    CONSTRAINT [FK_ProductGuideline_ProductRiderId] FOREIGN KEY ([ProductRiderId]) REFERENCES [dbo].[ProductRider] ([ProductRiderId])
);

-- Plan available to an employer, including its eligibility terms.
CREATE TABLE [dbo].[AccountPlan] (
    [AccountPlanId] BIGINT NOT NULL,
    [AccountId] BIGINT NOT NULL,
    [ProductPlanId] BIGINT NOT NULL,
    [EligibilityRule] NVARCHAR(255) NULL,
    [ValidFrom] DATE NOT NULL,
    [ValidTo] DATE NULL,
    CONSTRAINT [PK_AccountPlan] PRIMARY KEY ([AccountPlanId]),
    CONSTRAINT [UQ_AccountPlan_1] UNIQUE ([AccountId], [ProductPlanId], [ValidFrom]),
    CONSTRAINT [FK_AccountPlan_AccountId] FOREIGN KEY ([AccountId]) REFERENCES [dbo].[Account] ([AccountId]),
    CONSTRAINT [FK_AccountPlan_ProductPlanId] FOREIGN KEY ([ProductPlanId]) REFERENCES [dbo].[ProductPlan] ([ProductPlanId])
);

-- Insurance policy with one stable identity over renewals and coverage changes.
CREATE TABLE [dbo].[Contract] (
    [ContractId] BIGINT NOT NULL,
    [CompanyId] BIGINT NOT NULL,
    [ProductPlanId] BIGINT NOT NULL,
    [OriginAccountId] BIGINT NULL,
    [ContractNumber] NVARCHAR(96) NOT NULL,
    [IssuedOn] DATE NOT NULL,
    [Status] NVARCHAR(96) NOT NULL,
    [BillingMethod] NVARCHAR(96) NOT NULL,
    CONSTRAINT [PK_Contract] PRIMARY KEY ([ContractId]),
    CONSTRAINT [UQ_Contract_1] UNIQUE ([CompanyId], [ContractNumber]),
    CONSTRAINT [FK_Contract_CompanyId] FOREIGN KEY ([CompanyId]) REFERENCES [dbo].[Company] ([CompanyId]),
    CONSTRAINT [FK_Contract_ProductPlanId] FOREIGN KEY ([ProductPlanId]) REFERENCES [dbo].[ProductPlan] ([ProductPlanId]),
    CONSTRAINT [FK_Contract_OriginAccountId] FOREIGN KEY ([OriginAccountId]) REFERENCES [dbo].[Account] ([AccountId])
);

-- Dated association of one party to a policy as owner, payer or another contracting role.
CREATE TABLE [dbo].[ContractPartyRole] (
    [ContractPartyRoleId] BIGINT NOT NULL,
    [ContractId] BIGINT NOT NULL,
    [PartyId] BIGINT NOT NULL,
    [RoleCode] NVARCHAR(96) NOT NULL,
    [ValidFrom] DATE NOT NULL,
    [ValidTo] DATE NULL,
    CONSTRAINT [PK_ContractPartyRole] PRIMARY KEY ([ContractPartyRoleId]),
    CONSTRAINT [UQ_ContractPartyRole_1] UNIQUE ([ContractId], [PartyId], [RoleCode], [ValidFrom]),
    CONSTRAINT [FK_ContractPartyRole_ContractId] FOREIGN KEY ([ContractId]) REFERENCES [dbo].[Contract] ([ContractId]),
    CONSTRAINT [FK_ContractPartyRole_PartyId] FOREIGN KEY ([PartyId]) REFERENCES [dbo].[Party] ([PartyId])
);

-- Effective base coverage or rider instance under one policy.
CREATE TABLE [dbo].[ContractBenefit] (
    [ContractBenefitId] BIGINT NOT NULL,
    [ContractId] BIGINT NOT NULL,
    [ProductRiderId] BIGINT NULL,
    [BenefitSequence] INT NOT NULL,
    [BenefitKind] NVARCHAR(96) NOT NULL,
    [ValidFrom] DATE NOT NULL,
    [ValidTo] DATE NULL,
    CONSTRAINT [PK_ContractBenefit] PRIMARY KEY ([ContractBenefitId]),
    CONSTRAINT [UQ_ContractBenefit_1] UNIQUE ([ContractId], [BenefitSequence]),
    CONSTRAINT [FK_ContractBenefit_ContractId] FOREIGN KEY ([ContractId]) REFERENCES [dbo].[Contract] ([ContractId]),
    CONSTRAINT [FK_ContractBenefit_ProductRiderId] FOREIGN KEY ([ProductRiderId]) REFERENCES [dbo].[ProductRider] ([ProductRiderId])
);

-- Dated participant at benefit grain. RoleCode distinguishes insured and beneficiary if required.
CREATE TABLE [dbo].[BenefitPartyRole] (
    [BenefitPartyRoleId] BIGINT NOT NULL,
    [ContractBenefitId] BIGINT NOT NULL,
    [PartyId] BIGINT NOT NULL,
    [RoleCode] NVARCHAR(96) NOT NULL,
    [ValidFrom] DATE NOT NULL,
    [ValidTo] DATE NULL,
    CONSTRAINT [PK_BenefitPartyRole] PRIMARY KEY ([BenefitPartyRoleId]),
    CONSTRAINT [UQ_BenefitPartyRole_1] UNIQUE ([ContractBenefitId], [PartyId], [RoleCode], [ValidFrom]),
    CONSTRAINT [FK_BenefitPartyRole_ContractBenefitId] FOREIGN KEY ([ContractBenefitId]) REFERENCES [dbo].[ContractBenefit] ([ContractBenefitId]),
    CONSTRAINT [FK_BenefitPartyRole_PartyId] FOREIGN KEY ([PartyId]) REFERENCES [dbo].[Party] ([PartyId])
);

-- One effective premium component for a benefit, retaining the writing SitCode used at issue.
CREATE TABLE [dbo].[ContractPremium] (
    [ContractPremiumId] BIGINT NOT NULL,
    [ContractBenefitId] BIGINT NOT NULL,
    [WriterManagerContractId] BIGINT NOT NULL,
    [PremiumCode] NVARCHAR(96) NOT NULL,
    [Amount] DECIMAL(19,4) NOT NULL,
    [CurrencyCode] NVARCHAR(96) NOT NULL,
    [ValidFrom] DATE NOT NULL,
    [ValidTo] DATE NULL,
    CONSTRAINT [PK_ContractPremium] PRIMARY KEY ([ContractPremiumId]),
    CONSTRAINT [UQ_ContractPremium_1] UNIQUE ([ContractBenefitId], [PremiumCode], [ValidFrom]),
    CONSTRAINT [FK_ContractPremium_ContractBenefitId] FOREIGN KEY ([ContractBenefitId]) REFERENCES [dbo].[ContractBenefit] ([ContractBenefitId]),
    CONSTRAINT [FK_ContractPremium_WriterManagerContractId] FOREIGN KEY ([WriterManagerContractId]) REFERENCES [dbo].[ManagerContract] ([ManagerContractId])
);

-- A premium's commission allocation to the writer or a SitCode upline.
CREATE TABLE [dbo].[CommissionAllocation] (
    [CommissionAllocationId] BIGINT NOT NULL,
    [ContractPremiumId] BIGINT NOT NULL,
    [CreditedAssociateId] BIGINT NOT NULL,
    [AllocationRole] NVARCHAR(96) NOT NULL,
    [SharePercent] DECIMAL(7,4) NOT NULL,
    [Amount] DECIMAL(19,4) NOT NULL,
    CONSTRAINT [PK_CommissionAllocation] PRIMARY KEY ([CommissionAllocationId]),
    CONSTRAINT [UQ_CommissionAllocation_1] UNIQUE ([ContractPremiumId], [CreditedAssociateId], [AllocationRole]),
    CONSTRAINT [FK_CommissionAllocation_ContractPremiumId] FOREIGN KEY ([ContractPremiumId]) REFERENCES [dbo].[ContractPremium] ([ContractPremiumId]),
    CONSTRAINT [FK_CommissionAllocation_CreditedAssociateId] FOREIGN KEY ([CreditedAssociateId]) REFERENCES [dbo].[Associate] ([AssociateId])
);

-- A premium's independent contest or production allocation to a geographic unit.
CREATE TABLE [dbo].[ProductionCredit] (
    [ProductionCreditId] BIGINT NOT NULL,
    [ContractPremiumId] BIGINT NOT NULL,
    [GeographicUnitId] BIGINT NOT NULL,
    [SharePercent] DECIMAL(7,4) NOT NULL,
    CONSTRAINT [PK_ProductionCredit] PRIMARY KEY ([ProductionCreditId]),
    CONSTRAINT [UQ_ProductionCredit_1] UNIQUE ([ContractPremiumId], [GeographicUnitId]),
    CONSTRAINT [FK_ProductionCredit_ContractPremiumId] FOREIGN KEY ([ContractPremiumId]) REFERENCES [dbo].[ContractPremium] ([ContractPremiumId]),
    CONSTRAINT [FK_ProductionCredit_GeographicUnitId] FOREIGN KEY ([GeographicUnitId]) REFERENCES [dbo].[GeographicUnit] ([GeographicUnitId])
);

-- Review decision and reference for a contract.
CREATE TABLE [dbo].[UnderwritingReview] (
    [UnderwritingReviewId] BIGINT NOT NULL,
    [ContractId] BIGINT NOT NULL,
    [ReviewerPersonId] BIGINT NOT NULL,
    [ReviewedAt] DATETIME2(0) NOT NULL,
    [Decision] NVARCHAR(96) NOT NULL,
    [Reference] NVARCHAR(255) NULL,
    CONSTRAINT [PK_UnderwritingReview] PRIMARY KEY ([UnderwritingReviewId]),
    CONSTRAINT [FK_UnderwritingReview_ContractId] FOREIGN KEY ([ContractId]) REFERENCES [dbo].[Contract] ([ContractId]),
    CONSTRAINT [FK_UnderwritingReview_ReviewerPersonId] FOREIGN KEY ([ReviewerPersonId]) REFERENCES [dbo].[Person] ([PartyId])
);

-- Policy lifecycle transition and optional reason, including activation or reinstatement.
CREATE TABLE [dbo].[ContractStatusEvent] (
    [ContractStatusEventId] BIGINT NOT NULL,
    [ContractId] BIGINT NOT NULL,
    [EffectiveAt] DATETIME2(0) NOT NULL,
    [StatusCode] NVARCHAR(96) NOT NULL,
    [ReasonCode] NVARCHAR(96) NULL,
    CONSTRAINT [PK_ContractStatusEvent] PRIMARY KEY ([ContractStatusEventId]),
    CONSTRAINT [UQ_ContractStatusEvent_1] UNIQUE ([ContractId], [EffectiveAt]),
    CONSTRAINT [FK_ContractStatusEvent_ContractId] FOREIGN KEY ([ContractId]) REFERENCES [dbo].[Contract] ([ContractId])
);

-- Invoice issued to a billing destination for an employer account.
CREATE TABLE [dbo].[Invoice] (
    [InvoiceId] BIGINT NOT NULL,
    [BillingAccountId] BIGINT NOT NULL,
    [AccountId] BIGINT NOT NULL,
    [InvoiceNumber] NVARCHAR(96) NOT NULL,
    [IssuedOn] DATE NOT NULL,
    [DueOn] DATE NOT NULL,
    [CurrencyCode] NVARCHAR(96) NOT NULL,
    CONSTRAINT [PK_Invoice] PRIMARY KEY ([InvoiceId]),
    CONSTRAINT [UQ_Invoice_1] UNIQUE ([InvoiceNumber]),
    CONSTRAINT [FK_Invoice_BillingAccountId] FOREIGN KEY ([BillingAccountId]) REFERENCES [dbo].[BillingAccount] ([BillingAccountId]),
    CONSTRAINT [FK_Invoice_AccountId] FOREIGN KEY ([AccountId]) REFERENCES [dbo].[Account] ([AccountId])
);

-- One charge on an invoice for a premium component.
CREATE TABLE [dbo].[InvoiceLine] (
    [InvoiceLineId] BIGINT NOT NULL,
    [InvoiceId] BIGINT NOT NULL,
    [ContractPremiumId] BIGINT NOT NULL,
    [LineNumber] INT NOT NULL,
    [BilledAmount] DECIMAL(19,4) NOT NULL,
    CONSTRAINT [PK_InvoiceLine] PRIMARY KEY ([InvoiceLineId]),
    CONSTRAINT [UQ_InvoiceLine_1] UNIQUE ([InvoiceId], [LineNumber]),
    CONSTRAINT [FK_InvoiceLine_InvoiceId] FOREIGN KEY ([InvoiceId]) REFERENCES [dbo].[Invoice] ([InvoiceId]),
    CONSTRAINT [FK_InvoiceLine_ContractPremiumId] FOREIGN KEY ([ContractPremiumId]) REFERENCES [dbo].[ContractPremium] ([ContractPremiumId])
);

-- Receipt from a party, with a non-sensitive external reference.
CREATE TABLE [dbo].[Payment] (
    [PaymentId] BIGINT NOT NULL,
    [PayerPartyId] BIGINT NOT NULL,
    [PaymentReference] NVARCHAR(96) NOT NULL,
    [ReceivedOn] DATE NOT NULL,
    [Amount] DECIMAL(19,4) NOT NULL,
    [CurrencyCode] NVARCHAR(96) NOT NULL,
    [MethodCode] NVARCHAR(96) NOT NULL,
    CONSTRAINT [PK_Payment] PRIMARY KEY ([PaymentId]),
    CONSTRAINT [UQ_Payment_1] UNIQUE ([PaymentReference]),
    CONSTRAINT [FK_Payment_PayerPartyId] FOREIGN KEY ([PayerPartyId]) REFERENCES [dbo].[Party] ([PartyId])
);

-- Amount of a payment applied to an invoice. Supports split and partial payments.
CREATE TABLE [dbo].[PaymentApplication] (
    [PaymentApplicationId] BIGINT NOT NULL,
    [PaymentId] BIGINT NOT NULL,
    [InvoiceId] BIGINT NOT NULL,
    [AppliedAmount] DECIMAL(19,4) NOT NULL,
    [AppliedAt] DATETIME2(0) NOT NULL,
    CONSTRAINT [PK_PaymentApplication] PRIMARY KEY ([PaymentApplicationId]),
    CONSTRAINT [UQ_PaymentApplication_1] UNIQUE ([PaymentId], [InvoiceId], [AppliedAt]),
    CONSTRAINT [FK_PaymentApplication_PaymentId] FOREIGN KEY ([PaymentId]) REFERENCES [dbo].[Payment] ([PaymentId]),
    CONSTRAINT [FK_PaymentApplication_InvoiceId] FOREIGN KEY ([InvoiceId]) REFERENCES [dbo].[Invoice] ([InvoiceId])
);

-- Claim filed under a policy by an identified party.
CREATE TABLE [dbo].[Claim] (
    [ClaimId] BIGINT NOT NULL,
    [ContractId] BIGINT NOT NULL,
    [ClaimantPartyId] BIGINT NOT NULL,
    [ClaimNumber] NVARCHAR(96) NOT NULL,
    [FiledOn] DATE NOT NULL,
    [LossDate] DATE NOT NULL,
    [StatusCode] NVARCHAR(96) NOT NULL,
    CONSTRAINT [PK_Claim] PRIMARY KEY ([ClaimId]),
    CONSTRAINT [UQ_Claim_1] UNIQUE ([ClaimNumber]),
    CONSTRAINT [FK_Claim_ContractId] FOREIGN KEY ([ContractId]) REFERENCES [dbo].[Contract] ([ContractId]),
    CONSTRAINT [FK_Claim_ClaimantPartyId] FOREIGN KEY ([ClaimantPartyId]) REFERENCES [dbo].[Party] ([PartyId])
);

-- Coverage reviewed as part of a claim.
CREATE TABLE [dbo].[ClaimBenefit] (
    [ClaimBenefitId] BIGINT NOT NULL,
    [ClaimId] BIGINT NOT NULL,
    [ContractBenefitId] BIGINT NOT NULL,
    [DecisionCode] NVARCHAR(96) NULL,
    [ApprovedAmount] DECIMAL(19,4) NULL,
    CONSTRAINT [PK_ClaimBenefit] PRIMARY KEY ([ClaimBenefitId]),
    CONSTRAINT [UQ_ClaimBenefit_1] UNIQUE ([ClaimId], [ContractBenefitId]),
    CONSTRAINT [FK_ClaimBenefit_ClaimId] FOREIGN KEY ([ClaimId]) REFERENCES [dbo].[Claim] ([ClaimId]),
    CONSTRAINT [FK_ClaimBenefit_ContractBenefitId] FOREIGN KEY ([ContractBenefitId]) REFERENCES [dbo].[ContractBenefit] ([ContractBenefitId])
);

-- Dated event in the claim lifecycle.
CREATE TABLE [dbo].[ClaimEvent] (
    [ClaimEventId] BIGINT NOT NULL,
    [ClaimId] BIGINT NOT NULL,
    [OccurredAt] DATETIME2(0) NOT NULL,
    [EventType] NVARCHAR(96) NOT NULL,
    [Notes] NVARCHAR(255) NULL,
    CONSTRAINT [PK_ClaimEvent] PRIMARY KEY ([ClaimEventId]),
    CONSTRAINT [FK_ClaimEvent_ClaimId] FOREIGN KEY ([ClaimId]) REFERENCES [dbo].[Claim] ([ClaimId])
);

-- External document reference for evidence or claim correspondence.
CREATE TABLE [dbo].[ClaimDocument] (
    [ClaimDocumentId] BIGINT NOT NULL,
    [ClaimId] BIGINT NOT NULL,
    [DocumentRef] NVARCHAR(96) NOT NULL,
    [DocumentType] NVARCHAR(96) NOT NULL,
    [ReceivedOn] DATE NOT NULL,
    CONSTRAINT [PK_ClaimDocument] PRIMARY KEY ([ClaimDocumentId]),
    CONSTRAINT [UQ_ClaimDocument_1] UNIQUE ([ClaimId], [DocumentRef]),
    CONSTRAINT [FK_ClaimDocument_ClaimId] FOREIGN KEY ([ClaimId]) REFERENCES [dbo].[Claim] ([ClaimId])
);

-- Dated agreement for a provider account to perform another account's paperwork, optionally recording its agreed fee.
CREATE TABLE [dbo].[BillingServiceAgreement] (
    [BillingServiceAgreementId] BIGINT NOT NULL,
    [ClientAccountId] BIGINT NOT NULL,
    [ProviderAccountId] BIGINT NOT NULL,
    [BillingAccountId] BIGINT NOT NULL,
    [FeeAmount] DECIMAL(19,4) NULL,
    [CurrencyCode] NVARCHAR(96) NULL,
    [FeeFrequency] NVARCHAR(96) NULL,
    [ValidFrom] DATE NOT NULL,
    [ValidTo] DATE NULL,
    CONSTRAINT [PK_BillingServiceAgreement] PRIMARY KEY ([BillingServiceAgreementId]),
    CONSTRAINT [UQ_BillingServiceAgreement_1] UNIQUE ([ClientAccountId], [ProviderAccountId], [BillingAccountId], [ValidFrom]),
    CONSTRAINT [FK_BillingServiceAgreement_ClientAccountId] FOREIGN KEY ([ClientAccountId]) REFERENCES [dbo].[Account] ([AccountId]),
    CONSTRAINT [FK_BillingServiceAgreement_ProviderAccountId] FOREIGN KEY ([ProviderAccountId]) REFERENCES [dbo].[Account] ([AccountId]),
    CONSTRAINT [FK_BillingServiceAgreement_BillingAccountId] FOREIGN KEY ([BillingAccountId]) REFERENCES [dbo].[BillingAccount] ([BillingAccountId])
);

-- Effective contract agreement, including a Flex agreement when applicable.
CREATE TABLE [dbo].[ContractAgreement] (
    [ContractAgreementId] BIGINT NOT NULL,
    [ContractId] BIGINT NOT NULL,
    [AgreementType] NVARCHAR(96) NOT NULL,
    [AgreementReference] NVARCHAR(96) NOT NULL,
    [ValidFrom] DATE NOT NULL,
    [ValidTo] DATE NULL,
    CONSTRAINT [PK_ContractAgreement] PRIMARY KEY ([ContractAgreementId]),
    CONSTRAINT [UQ_ContractAgreement_1] UNIQUE ([ContractId], [AgreementType], [AgreementReference], [ValidFrom]),
    CONSTRAINT [FK_ContractAgreement_ContractId] FOREIGN KEY ([ContractId]) REFERENCES [dbo].[Contract] ([ContractId])
);

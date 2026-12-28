from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class OfferRules(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, allow_inf_nan=False)
    service_id: int = Field(gt=0)
    availability: Literal['available', 'unavailable', 'unknown'] = 'unknown'
    taxonomies: list[Literal['connectivity', 'cloud', 'security', 'collaboration', 'payment', 'other']] = Field(min_length=1)
    zones: list[str] | None = None
    source_ref: str | None = None
    valid_until: str | None = None
    prerequisites: dict[str, str | int | float | bool] = Field(default_factory=dict)
    exclusions: dict[str, str | int | float | bool] = Field(default_factory=dict)


class CoverageResult(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True,allow_inf_nan=False)
    policy_version: Literal['commercial.g5.v1']
    coverage: float = Field(ge=0,le=1)
    lower: float = Field(ge=0,le=100)
    upper: float = Field(ge=0,le=100)
    observed: float | None = Field(ge=0,le=100)
    missing: list[str]
    suspended: bool


class FitResult(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    offer_version_id: str
    service_id: int
    need_id: str | None
    eligibility: Literal['eligible','unknown','ineligible']
    score: CoverageResult | None
    reason_codes: list[str]
    missing_information: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    counter_evidence_ids: list[str] = Field(default_factory=list)
    branch: str | None = None
    requires_human_validation: bool = True
    need_evaluations: list[dict] = Field(default_factory=list)
    financials: dict


class CommercialDecisionPayload(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    schema_version: Literal['decision.g5.v1']
    policy_version: Literal['commercial.g5.v1']
    enterprise_id: int
    dossier_version: int
    catalog_hash: str
    stage: Literal['LEAD','MQL','SAL','SQL','OPPORTUNITY','WON','LOST']
    qualification_status: Literal['active','waiting','blocked','disqualified']
    offers: list[FitResult]
    bant: CoverageResult
    meddpicc: CoverageResult
    critical_conflicts: list[str]
    requires_human_validation: Literal[True]
    conversion_probability: None
    indices: dict
    financials: dict
    next_action: Literal['human_review','discovery']
    proposal_prerequisites_met: bool
    expires_at: str

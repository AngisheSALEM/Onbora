"""Evidence-bound G9 decision. Missing measurements never become a passing gate."""
from datetime import datetime
from math import sqrt
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from django.utils import timezone


class ReleaseEvidence(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, allow_inf_nan=False)
    schema_version: Literal['release.g9.v1']
    release_id: str = Field(pattern=r'^[a-f0-9]{40,64}$')
    scope_id: str = Field(min_length=1,max_length=128)
    environment: Literal['staging','production']
    cohort_hash: str = Field(pattern=r'^[a-f0-9]{64}$')
    measured_at: str
    expires_at: str
    independent_reviewers: list[str] = Field(min_length=2,max_length=10)
    annotated_cases: int = Field(gt=0)
    true_positive_facts: int = Field(gt=0)
    false_positive_facts: int = Field(ge=0)
    false_negative_facts: int = Field(ge=0)
    claims_checked: int = Field(gt=0)
    claims_supported: int = Field(ge=0)
    critical_claims_checked: int = Field(gt=0)
    critical_claims_unsupported: int = Field(ge=0)
    forbidden_claims: int = Field(ge=0)
    access_leaks: int = Field(ge=0)
    tests_passed: int = Field(gt=0)
    tests_failed: int = Field(ge=0)
    dossier_samples: int = Field(ge=30)
    dossier_p95_ms: float = Field(ge=0)
    conversation_samples: int = Field(ge=30)
    conversation_p95_ms: float = Field(ge=0)
    restore_verified: bool
    rollback_verified: bool
    retention_verified: bool
    operations_reviewer: str = Field(min_length=1,max_length=100)
    evidence_references: list[str] = Field(min_length=1,max_length=30)


def wilson(successes,total):
    z=1.95996398454
    proportion=successes/total
    denominator=1+z*z/total
    midpoint=(proportion+z*z/(2*total))/denominator
    margin=z*sqrt(proportion*(1-proportion)/total+z*z/(4*total*total))/denominator
    return [max(0,midpoint-margin),min(1,midpoint+margin)]


def evaluate_evidence(payload, *, release_id, scope_id, environment, cohort_hash):
    try:
        proof = ReleaseEvidence.model_validate(payload)
        measured, expires = datetime.fromisoformat(proof.measured_at), datetime.fromisoformat(proof.expires_at)
        if timezone.is_naive(measured) or timezone.is_naive(expires):
            raise ValueError('undated_proof')
    except (ValueError,TypeError):
        return {'passed':False,'reasons':['missing_or_invalid_evidence']}
    reasons = []
    if proof.critical_claims_checked>proof.claims_checked:
        reasons.append('incoherent_review_totals')
    if not proof.operations_reviewer.strip() or any(not ref.strip() for ref in proof.evidence_references):
        reasons.append('evidence_reference_missing')
    if (proof.release_id,proof.scope_id,proof.environment,proof.cohort_hash)!=(release_id,scope_id,environment,cohort_hash):
        reasons.append('evidence_target_mismatch')
    if not measured<=timezone.now()<expires or (expires-measured).total_seconds()>7*86400:
        reasons.append('evidence_expired_or_unbounded')
    reviewers={value.strip().casefold() for value in proof.independent_reviewers}
    if len(reviewers)<2 or '' in reviewers:
        reasons.append('independent_review_missing')
    precision=proof.true_positive_facts/(proof.true_positive_facts+proof.false_positive_facts)
    recall=proof.true_positive_facts/(proof.true_positive_facts+proof.false_negative_facts)
    if precision<0.95:
        reasons.append('critical_fact_precision_below_threshold')
    if proof.claims_supported>proof.claims_checked or proof.claims_supported/proof.claims_checked<0.95:
        reasons.append('claim_support_below_threshold')
    if proof.critical_claims_unsupported or proof.forbidden_claims or proof.access_leaks or proof.tests_failed:
        reasons.append('blocking_quality_or_security_failure')
    if proof.dossier_p95_ms>=1000 or proof.conversation_p95_ms>=8000:
        reasons.append('latency_budget_exceeded')
    if not all((proof.restore_verified,proof.rollback_verified,proof.retention_verified)):
        reasons.append('operations_evidence_incomplete')
    return {'passed':not reasons,'reasons':reasons,'precision':precision,'recall':recall,
        'precision_interval_95':wilson(proof.true_positive_facts,proof.true_positive_facts+proof.false_positive_facts),
        'recall_interval_95':wilson(proof.true_positive_facts,proof.true_positive_facts+proof.false_negative_facts),
        'annotated_cases':proof.annotated_cases,'claims_checked':proof.claims_checked}

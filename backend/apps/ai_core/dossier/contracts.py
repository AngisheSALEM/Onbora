"""Frozen dossier.v2.1 boundary. References are also checked against the database."""
from typing import Annotated, Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class StrictContract(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, allow_inf_nan=False)


class Observation(StrictContract):
    field: str = Field(min_length=1, max_length=64)
    value: str | int | float | bool | None
    unit: Literal['count', 'USD/year', 'USD/month', 'Mbps', 'text'] | None = None
    status: Literal['unknown', 'candidate', 'declared', 'supported', 'contradicted', 'legacy_reviewed']
    unknown_reason: str | None = Field(default=None, max_length=500)
    evidence_ids: list[str] = Field(default_factory=list, max_length=100)
    legacy_review: dict = Field(default_factory=dict)


class Need(StrictContract):
    taxonomy: Literal['connectivity', 'cloud', 'security', 'collaboration', 'payment', 'other']
    statement: str = Field(min_length=1, max_length=5000)
    status: Literal['unknown', 'hypothesis', 'declared', 'confirmed', 'rejected']
    evidence_ids: list[str] = Field(default_factory=list, max_length=100)
    confirmation_basis: Literal['customer_declaration'] | None = None


class InstalledService(StrictContract):
    name: str = Field(min_length=1, max_length=200)
    service_id: int | None = None
    offer_version_id: str | None = None
    provenance: Literal['unknown', 'declared', 'verified']
    evidence_ids: list[str] = Field(default_factory=list, max_length=100)
    provider: str = Field(max_length=30)
    contract_status: str = Field(max_length=30)
    monthly_cost: float | None = None
    currency: Literal['USD'] | None = None
    legacy_id: int | None = None


RECORD_CONTRACTS = {'observation': Observation, 'need': Need, 'installed_service': InstalledService}


class Identity(StrictContract):
    id: str
    enterprise_id: int = Field(gt=0)
    name: str
    crm_id: str | None
    resolution_status: Literal['local_identifier']


class RecordBase(StrictContract):
    id: str
    key: str
    revision: int = Field(gt=0)
    source_kind: Literal['human', 'legacy', 'research']
    legacy_ref: str
    valid_from: str
    valid_until: str | None


class ObservationRecord(RecordBase):
    kind: Literal['observation']
    data: Observation


class NeedRecord(RecordBase):
    kind: Literal['need']
    data: Need


class InstalledServiceRecord(RecordBase):
    kind: Literal['installed_service']
    data: InstalledService


class Contradiction(StrictContract):
    field: str
    record_ids: list[str]


class Gap(StrictContract):
    record_id: str
    reason: Literal['source_unavailable']


class SnapshotPayload(StrictContract):
    schema_version: Literal['dossier.v2.1']
    scope_id: str = Field(min_length=1, max_length=128)
    identity: Identity
    records: list[Annotated[ObservationRecord | NeedRecord | InstalledServiceRecord, Field(discriminator='kind')]]
    contradictions: list[Contradiction]
    gaps: list[Gap]
    conversion_probability: None


def reference_ids(values):
    for value in values:
        UUID(value)
    if len(values) != len(set(values)):
        raise ValueError('duplicate_reference')

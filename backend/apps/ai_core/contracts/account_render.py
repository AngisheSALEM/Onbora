"""Public multi-surface envelope; decision payload retains its G5 contract."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class RenderClaim(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    id: str
    text: str
    kind: Literal['observation','need','installed_service']
    status: str
    evidence_ids: list[str]
    as_of: str


class AccountRender(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    schema_version: Literal['render.g6.v1']
    enterprise_id: int = Field(gt=0)
    account_name: str
    dossier_version: int = Field(gt=0)
    decision_id: str
    catalog_version: str
    policy_version: str
    as_of: str
    status: Literal['completed','degraded']
    claims: list[RenderClaim]
    evidence: list[dict]
    decision: dict
    recommendations: list[dict]
    limitations: list[dict]
    overview: str
    research_status: dict
    trace_id: str

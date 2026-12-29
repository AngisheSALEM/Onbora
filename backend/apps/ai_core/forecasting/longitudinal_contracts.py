"""Minimized prospective observations; no free text, closing features or probability."""
from typing import Literal
from uuid import UUID
from pydantic import BaseModel,ConfigDict,Field,model_validator
from .features import vector


class CollectionSpec(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    schema_version: Literal['forecast.collection.g10.v1']
    purpose: Literal['offline_conversion_evaluation']
    retention_days: Literal[540]
    horizon_days: Literal[90]
    partition_days: Literal[120]
    raw_text_retention_days: Literal[90]
    raw_text_stored: Literal[False]
    automatic_training: Literal[False]
    serving_allowed: Literal[False]


class AnchorPayload(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True,allow_inf_nan=False)
    schema_version: Literal['forecast.anchor.g10.v1']
    features: dict[str,float | None]
    review_id: str
    snapshot_hash: str = Field(pattern=r'^[a-f0-9]{64}$')
    decision_hash: str = Field(pattern=r'^[a-f0-9]{64}$')
    document_hash: str = Field(pattern=r'^[a-f0-9]{64}$')

    @model_validator(mode='after')
    def bounded(self):
        vector(self.features); UUID(self.review_id)
        return self


class OutcomePayload(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    schema_version: Literal['forecast.outcome.g10.v1']
    label: Literal[0,1]
    review_id: str
    decision_hash: str = Field(pattern=r'^[a-f0-9]{64}$')
    document_hash: str = Field(pattern=r'^[a-f0-9]{64}$')

    @model_validator(mode='after')
    def reference(self):
        UUID(self.review_id)
        return self

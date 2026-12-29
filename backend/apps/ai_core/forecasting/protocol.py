"""Frozen temporal protocol and feature boundary for conversion experiments."""
from datetime import datetime,timezone
from typing import Literal
from pydantic import BaseModel,ConfigDict,Field,model_validator

FEATURES=('budget_confirmed','decision_maker_verified','timeline_confirmed','sales_accepted',
          'opportunity_opened','confirmed_need_coverage')


def instant(value):
    result=datetime.fromisoformat(value.replace('Z','+00:00'))
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError('aware_timestamp_required')
    return result


class ForecastProtocol(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True,allow_inf_nan=False)
    schema_version: Literal['forecast.protocol.g10.v1']
    target: Literal['documented_win_within_horizon_of_reviewed_proposal']
    horizon_days: int = Field(default=90,ge=1,le=365)
    train_start: str
    train_end: str
    validation_end: str
    calibration_end: str
    test_end: str
    audit_cutoff: str
    account_disjoint: Literal[True] = True
    bootstrap_repetitions: int = Field(default=1000,ge=200,le=5000)
    seed: int = Field(default=1729,ge=0,le=2**32-1)
    max_ece: float = Field(default=0.1,gt=0,le=1)
    max_calibration_interval_width: float = Field(default=0.2,gt=0,le=1)
    minimum_bootstrap_class_coverage: float = Field(default=0.95,gt=0,le=1)
    max_feature_drift: float = Field(default=0.2,gt=0,le=1)

    @model_validator(mode='after')
    def ordered(self):
        dates=[instant(getattr(self,key)) for key in ('train_start','train_end','validation_end','calibration_end','test_end','audit_cutoff')]
        if not all(a<b for a,b in zip(dates[:4],dates[1:5])) or dates[4]>dates[5]:
            raise ValueError('invalid_chronological_windows')
        if dates[5]>datetime.now(timezone.utc):
            raise ValueError('future_audit_cutoff')
        if any((b-a).total_seconds()<=self.horizon_days*86400 for a,b in zip(dates[:4],dates[1:5])):
            raise ValueError('window_shorter_than_horizon')
        return self

    def windows(self):
        boundaries=[instant(getattr(self,key)) for key in ('train_start','train_end','validation_end','calibration_end','test_end')]
        return list(zip(('train','validation','calibration','test'),boundaries,boundaries[1:]))


class LongitudinalProtocol(ForecastProtocol):
    schema_version: Literal['forecast.longitudinal.protocol.g10.v1']
    data_source: Literal['prospective_attestations']
    collection_policy_hash: str = Field(pattern=r'^[a-f0-9]{64}$')
    retention_days: Literal[540]
    horizon_days: Literal[90] = 90

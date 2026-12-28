from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator


class QuotedChange(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True,allow_inf_nan=False)
    key: str = Field(min_length=1,max_length=100,pattern=r'^[\w:.-]+$')
    kind: Literal['need','observation'] = 'need'
    field: str = Field(default='',max_length=64)
    value: str | int | float | bool | None = None
    statement: str = Field(default='',max_length=5000)
    taxonomy: Literal['connectivity','cloud','security','collaboration','payment','other'] = 'other'
    status: Literal['declared','supported','confirmed','hypothesis','rejected','unknown'] = 'declared'
    unit: Literal['text','count','USD/year','USD/month','Mbps'] = 'text'
    quote: str = Field(min_length=1,max_length=5000)
    start: int = Field(ge=0)
    end: int = Field(gt=0)
    speaker: Literal['customer','seller','unknown','interpretation'] = 'unknown'
    start_ms: int | None = Field(default=None,ge=0)
    end_ms: int | None = Field(default=None,ge=0)
    expected_revision: int = Field(default=0,ge=0)

    @model_validator(mode='after')
    def coherent(self):
        if self.end<=self.start or (self.start_ms is None)!=(self.end_ms is None):
            raise ValueError('invalid_source_interval')
        if self.start_ms is not None and self.end_ms<self.start_ms: raise ValueError('invalid_timecode')
        if self.kind=='need' and self.status not in ('declared','confirmed','hypothesis','rejected','unknown'):
            raise ValueError('invalid_need_status')
        if self.kind=='observation' and (not self.field or self.status not in ('declared','supported','unknown')):
            raise ValueError('invalid_observation_status')
        internal=self.kind=='observation' and self.field in ('sales_accepted','opportunity_opened') and self.speaker=='seller'
        if self.status in ('confirmed','supported') and self.speaker!='customer' and not internal:
            raise ValueError('customer_statement_required')
        return self


EVENT_TYPES=('interaction','need_confirmed','proposal','refusal','no_response','won','lost','activation',
             'renewal','termination','correction','incident_opened','incident_resolved')


class ReviewedEvent(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    event_type: Literal['proposal','refusal','no_response','won','lost','activation','renewal','termination','correction','incident_opened','incident_resolved']
    quote: str = Field(min_length=1,max_length=5000)
    start: int = Field(ge=0)
    end: int = Field(gt=0)
    speaker: Literal['customer','seller','unknown','interpretation']
    compensates: str | None = None
    root_incident_id: str | None = Field(default=None, min_length=1, max_length=128)
    severity: Literal['normal','critical'] | None = None
    service_id: int | None = Field(default=None, gt=0)
    proposal_id: str | None = Field(default=None, max_length=64)

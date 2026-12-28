"""Additive evidence transport. Research 2.0 remains byte-for-byte unchanged."""
from datetime import datetime
import hashlib
import json
from jsonschema import Draft202012Validator, FormatChecker
from .http_client import ResearchError


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def obj(properties):
    return {'type': 'object', 'additionalProperties': False, 'properties': properties, 'required': list(properties)}


TEXT = {'type': 'string', 'maxLength': 200000}
ID = {'type': 'string', 'minLength': 1, 'maxLength': 80}
HASH = {'type': 'string', 'pattern': '^[a-f0-9]{64}$'}
DATE = {'type': 'string', 'format': 'date-time'}
SCHEMA = obj({'schema_version': {'const': 'acquisition.v1'}, 'job_id': ID, 'subject_hash': HASH,
    'documents': {'type': 'array', 'maxItems': 20, 'items': obj({'source_id': ID,
        'url': {'type': 'string', 'maxLength': 2048}, 'version': HASH, 'content_hash': HASH,
        'read_state': {'const': 'read'}, 'representation': {'const': 'retained_normalized_text'},
        'text': TEXT, 'collected_at': DATE, 'expires_at': DATE,
        'mime_type': {'type': 'string', 'maxLength': 80}})},
    'passages': {'type': 'array', 'maxItems': 100, 'items': obj({'evidence_id': ID, 'source_id': ID,
        'start': {'type': 'integer', 'minimum': 0}, 'end': {'type': 'integer', 'minimum': 1},
        'quote': {'type': 'string', 'minLength': 1, 'maxLength': 20000}})},
    'reason_codes': {'type': 'array', 'maxItems': 100, 'items': {'type': 'string', 'maxLength': 80}},
    'partial': {'type': 'boolean'}})
SCHEMA['$schema'] = 'https://json-schema.org/draft/2020-12/schema'
SCHEMA['$id'] = 'urn:onbora:research:acquisition:v1'


def validate_acquisition(packet):
    checker = FormatChecker()
    @checker.checks('date-time', raises=ValueError)
    def aware(value):
        return isinstance(value, str) and 'T' in value and datetime.fromisoformat(value).tzinfo is not None
    if next(Draft202012Validator(SCHEMA, format_checker=checker).iter_errors(packet), None):
        raise ResearchError('invalid_acquisition_contract')

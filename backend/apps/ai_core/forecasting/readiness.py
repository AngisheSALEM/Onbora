"""Detect impossible temporal protocols before asking an operator to collect data."""
from ..dossier.policies import MAX_SOURCE_RETENTION_DAYS
from .protocol import instant


def protocol_readiness(protocol):
    # The latest eligible train anchor is train_end minus the complete horizon.
    # Source capture is no later than the anchor; its age can only be greater.
    minimum_age=(instant(protocol.audit_cutoff)-instant(protocol.train_end)).total_seconds()/86400+protocol.horizon_days
    reasons=[]
    retention=getattr(protocol,'retention_days',MAX_SOURCE_RETENTION_DAYS)
    if protocol.horizon_days>=retention:
        reasons.append('horizon_reaches_source_retention')
    if minimum_age>=retention:
        reasons.append('training_window_exceeds_source_retention')
    return {'compatible':not reasons,'reasons':reasons,'source_retention_days':retention,
        'minimum_training_source_age_days':minimum_age,'automatic_retention_extension':False,
        'requires_data_retention_design_review':bool(reasons)}

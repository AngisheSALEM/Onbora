"""Compatibility adapter for the durable canonical account watch scheduler."""
from apps.ai_core.services.account_watch import schedule


def enqueue_portfolio_watch(user, enterprise_id=None):
    return schedule(user, enterprise_id)

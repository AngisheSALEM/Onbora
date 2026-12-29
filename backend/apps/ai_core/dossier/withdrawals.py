"""Durable source-withdrawal intents, kept outside database backup rollback."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
from django.conf import settings
from .validation import require


@contextmanager
def _lock(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix(path.suffix + '.lock').open('a+b') as lock:
        lock.seek(0, 2)
        if not lock.tell():
            lock.write(b'0')
            lock.flush()
        lock.seek(0)
        if os.name == 'nt':
            import msvcrt
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            lock.seek(0)
            if os.name == 'nt':
                msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


def withdrawals():
    path = Path(settings.ONBORA_DOSSIER_WITHDRAWAL_LEDGER)
    if not path.exists():
        require(not settings.ONBORA_DOSSIER_REQUIRE_LEDGER, 'withdrawal_ledger_unavailable')
        return set()
    # Writers append complete records under a process-independent lock. Readers
    # use the same lock, so a partially written intent can never be ignored.
    with _lock(path):
        return _read(path)


def _read(path):
    return set(_read_details(path))


def withdrawal_details():
    path=Path(settings.ONBORA_DOSSIER_WITHDRAWAL_LEDGER)
    if not path.exists():
        require(not settings.ONBORA_DOSSIER_REQUIRE_LEDGER,'withdrawal_ledger_unavailable')
        return {}
    with _lock(path): return _read_details(path)


def _read_details(path):
    entries = {}
    if path.exists():
        for line in path.read_text(encoding='utf-8').splitlines():
            entry = json.loads(line)
            require(entry['scope_id'] == settings.ONBORA_CORE_INSTANCE_ID, 'withdrawal_scope_mismatch')
            reason=entry.get('reason','withdrawal')
            require(reason in ('withdrawal','expiry'),'invalid_withdrawal_reason')
            key=(int(entry['enterprise_id']),entry['source_key'])
            if entries.get(key)!='withdrawal': entries[key]=reason
    return entries


def record_withdrawal(enterprise_id, source_key, *, reason='withdrawal'):
    require(reason in ('withdrawal','expiry'),'invalid_withdrawal_reason')
    path = Path(settings.ONBORA_DOSSIER_WITHDRAWAL_LEDGER)
    require(path.exists() or not settings.ONBORA_DOSSIER_REQUIRE_LEDGER, 'withdrawal_ledger_unavailable')
    with _lock(path):
        existing=_read_details(path).get((enterprise_id,source_key))
        if existing=='withdrawal' or existing==reason:
            return
        payload = {'scope_id': settings.ONBORA_CORE_INSTANCE_ID, 'enterprise_id': enterprise_id,
                   'source_key': source_key,'reason':reason}
        with path.open('ab') as stream:
            stream.write((json.dumps(payload, separators=(',', ':')) + '\n').encode('utf-8'))
            stream.flush()
            os.fsync(stream.fileno())


def replay_withdrawals(principal):
    from .models import DossierDocument, DossierHead
    from .retention import retire_document
    count = 0
    from ..forecasting.longitudinal import erase_withdrawn
    details=withdrawal_details()
    erase_withdrawn(details)
    for (enterprise_id, source_key),reason in details.items():
        doc = DossierDocument.objects.filter(enterprise_id=enterprise_id, source_key=source_key, erased=False).first()
        if doc:
            retire_document(doc.pk, principal, expected_version=DossierHead.objects.get(pk=enterprise_id).version,reason=reason)
            count += 1
    return count

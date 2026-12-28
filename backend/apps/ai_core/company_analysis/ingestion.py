"""Apply a completed observation to its explicit account, preserving CRM and manual edits."""
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_date
from datetime import datetime, time
from copy import deepcopy

from sales.models import Enterprise
from ..models import CompanyResearchJob
from .adapter import supported_facts
from .http_client import ResearchError, validate_contract
from .jobs import PORTFOLIO_NEWS_QUESTION


def validate_target(job, data):
    validate_contract("ResearchJob", data)
    if data["schema_version"] != "2.0":
        raise ResearchError("invalid_research_version")
    result = data.get("result")
    if result is None:
        return
    expected = job.request_data["subject"]
    subject = result["subject"]
    if any(subject.get(key) != value for key, value in expected.items()):
        raise ResearchError("research_target_mismatch")
    indexes = {kind: {item["id"]: item for item in result[kind]}
               for kind in ("facts", "evidence", "sources")}
    if any(len(indexes[kind]) != len(result[kind]) for kind in indexes):
        raise ResearchError("research_duplicate_references")
    for capture in result["evidence"]:
        source = indexes["sources"].get(capture["source_id"])
        if not source or source["access_status"] != "accessible":
            raise ResearchError("research_invalid_evidence")
    for item in [result["identity"], *result["facts"]]:
        if not set(item["evidence_ids"]).issubset(indexes["evidence"]):
            raise ResearchError("research_unresolved_evidence")
    for item in [*result["summary"]["sentences"], *result["contradictions"]]:
        if not set(item["fact_ids"]).issubset(indexes["facts"]):
            raise ResearchError("research_unresolved_facts")
    for field, entry in result["profile"].items():
        if any(fid not in indexes["facts"] or indexes["facts"][fid]["field"] != field
               for fid in entry["fact_ids"]):
            raise ResearchError("research_invalid_profile")


def apply_completed_research(claimed, data, acquisition=None):
    from kam.models import PreCallBriefing
    from kam.commercial_intelligence_service import CommercialIntelligenceService
    with transaction.atomic():
        job = CompanyResearchJob.objects.select_for_update().get(pk=claimed.pk)
        if (not claimed.lease_token or job.lease_token != claimed.lease_token or job.state not in ("queued", "running")
                or not job.lease_expires_at or job.lease_expires_at <= timezone.now()):
            return
        from ..access import visible_enterprises
        if not job.owner.is_active or not visible_enterprises(job.owner).filter(pk=job.enterprise_id).exists():
            job.state, job.error_code = 'failed', 'research_access_revoked'
            job.lease_token, job.lease_expires_at = None, None
            job.save(update_fields=['state', 'error_code', 'lease_token', 'lease_expires_at', 'updated_at'])
            return
        enterprise = Enterprise.objects.select_for_update().get(pk=job.enterprise_id)
        validate_target(job, data)
        result = data["result"]
        from .admission import assess
        from ..dossier.withdrawals import withdrawals
        from ..dossier.validation import digest
        withdrawn_keys = {key for account, key in withdrawals() if account == job.enterprise_id}
        assessment = assess(result, acquisition, remote_job_id=data['job_id'], withdrawn_keys=withdrawn_keys)
        job.response_data = data
        from .dossier_ingestion import project
        snapshot = project(job, assessment)
        job.application_diagnostics = {**assessment['diagnostics'], 'dossier_version': snapshot.version,
            'projection_mode': 'verified_documents' if acquisition is not None else 'legacy_compatibility'}
        facts = assessment['accepted'] if acquisition is not None else supported_facts(result)
        sources = {s['id']: s for s in result['sources']}
        captures = {e['id']: e for e in result['evidence']}
        facts = [f for f in facts if all('public-source:' + digest(sources[captures[eid]['source_id']]['url'])
            not in withdrawn_keys for eid in f['evidence_ids'])]
        job.application_status = "no_supported_facts"
        if job.request_data.get("question") == PORTFOLIO_NEWS_QUESTION:
            published = _publish_news(enterprise, result, facts, include_projects=True)
            job.application_status = "applied" if published else "no_supported_facts"
        elif facts:
            # A cached observation must not overwrite a more recent completed observation.
            newer = CompanyResearchJob.objects.filter(enterprise=enterprise, applied_at__isnull=False,
                created_at__gt=job.created_at).exists()
            if not newer:
                projection = deepcopy(result)
                if acquisition is not None:
                    projection['facts'] = deepcopy(facts)
                    for fact in projection['facts']:
                        fact['statement'] = assessment['passages'][fact['evidence_ids'][0]]['quote']
                    allowed = {fact['id'] for fact in facts}
                    projection['summary'] = {'status': 'available', 'sentences': [
                        {'text': fact['statement'], 'fact_ids': [fact['id']]} for fact in projection['facts']]}
                    for entry in projection['profile'].values():
                        entry['fact_ids'] = [fid for fid in entry['fact_ids'] if fid in allowed]
                        if entry['requested'] and not entry['fact_ids']:
                            entry['status'] = 'not_found'
                    projection['contradictions'] = []
                enterprise.scraped_data = projection
                enterprise.last_sync_date = timezone.now()
                enterprise.save(update_fields=["scraped_data", "last_sync_date"])
                from ..vector_search.documents import persist_enterprise_document
                persist_enterprise_document(enterprise)
                brief = PreCallBriefing.objects.select_for_update().filter(
                    enterprise=enterprise, kam=job.owner).first()
                if brief and brief.updated_at > job.created_at:
                    job.application_status = "preserved_manual_edits"
                else:
                    CommercialIntelligenceService.generate_pre_call_briefing(enterprise, job.owner, use_ai=False)
                    job.application_status = "applied"
                _publish_news(enterprise, result, facts)
            else:
                job.application_status = "skipped_older_request"
        job.remote_job_id, job.state = data["job_id"], "completed"
        job.response_data, job.applied_at = data, timezone.now()
        job.lease_token, job.lease_expires_at = None, None
        job.error_code = ""
        job.ingestion_phase = 'done'
        job.save()
        from ..services.account_watch import settle
        settle(job)


def _publish_news(enterprise, result, facts, *, include_projects=False):
    from kam.models import B2BNewsFeedItem
    fields = ("news", "projects_partnerships") if include_projects else ("news",)
    news = [fact for fact in facts if fact["field"] in fields]
    if not news:
        return 0
    evidence = {item["id"]: item for item in result["evidence"]}
    sources = {item["id"]: item for item in result["sources"]}
    published = 0
    from .news_content import complete_news_text, news_headline
    for fact in news:
        statement = complete_news_text(fact, evidence)
        if statement is None:
            continue
        source = sources[evidence[fact["evidence_ids"][0]]["source_id"]]
        source_date = parse_date((source.get("published_at") or "")[:10])
        published_at = timezone.make_aware(datetime.combine(source_date, time.min)) if source_date else timezone.now()
        item, created = B2BNewsFeedItem.objects.get_or_create(enterprise=enterprise, is_web_discovery=False,
            title=news_headline(statement), source_url=source["url"], defaults={
                "summary": statement, "source_name": source["publisher"][:100],
                "category": "TECH_PROJECT" if fact["field"] == "projects_partnerships" else "UNKNOWN",
                "priority": "NORMAL", "signal_strength": "WEAK", "signal_score": 0,
                "signal_rationale": "Information sourcée ; impact commercial à qualifier.",
                "discovered_signals": [fact], "published_at": published_at})
        if created:
            from ..services.news_analysis import enrich_news_item
            enrich_news_item(item)
        published += int(created)
    return published

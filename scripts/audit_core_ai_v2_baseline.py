"""Aggregate a local Core AI baseline using SQLite read-only connections only.

No Django initialization, environment credentials, network, or source text export.
Run from the repository root; pass the intended Analysis checkout explicitly.
"""
import argparse
import ast
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import subprocess


ROOT = Path(__file__).resolve().parents[1]


def current_fact_filter():
    # Importing company_analysis runs its __init__ and loads Django models.
    # Load only this pure function from the trusted checked-out source instead.
    source = ROOT / "backend/apps/ai_core/company_analysis/adapter.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "supported_facts")
    namespace = {"re": re}
    exec(compile(ast.Module(body=[function], type_ignores=[]), str(source), "exec"), namespace)
    return namespace["supported_facts"]


supported_facts = current_fact_filter()


def revision(path):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(path), *args], text=True).strip()
    return {"commit": git("rev-parse", "HEAD"), "branch": git("branch", "--show-current"),
            "dirty": bool(git("status", "--porcelain"))}


def count(connection, table):
    # All table names originate in the fixed lists below, never user input.
    return connection.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]


def groups(connection, table, column):
    return {str(value): n for value, n in connection.execute(
        f'SELECT "{column}", COUNT(*) FROM "{table}" GROUP BY "{column}"')}


def database_baseline(path, label, checkout):
    path = path.resolve(strict=True)
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=10)) as connection:
        connection.execute("PRAGMA query_only=ON")
        connection.execute("BEGIN")  # One consistent read snapshot for all aggregates.
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        wanted = ["sales_enterprise", "sales_sourceobservation", "sales_evidence",
                  "ai_core_companyprofilesnapshot", "ai_core_recommendationrecord", "ai_core_aiexecution",
                  "ai_core_companyresearchjob", "kam_accountmemoryevent", "kam_sectorofferevent",
                  "kam_analysissignalobservation", "accounts_dynamicsimportedrecord",
                  "research_company", "research_researchjob", "research_sourcedocument", "research_providercall"]
        result = {"label": label, "file_name": path.name, "scope": "explicit_local_sqlite_file",
                  "read_only": connection.execute("PRAGMA query_only").fetchone()[0] == 1,
                  "integrity_ok": connection.execute("PRAGMA quick_check").fetchone()[0] == "ok",
                  "foreign_key_violations": len(connection.execute("PRAGMA foreign_key_check").fetchall()),
                  "counts": {table: count(connection, table) for table in wanted if table in tables}}
        if "django_migrations" in tables:
            applied = {}
            for app, name in connection.execute("SELECT app, name FROM django_migrations ORDER BY app,name"):
                applied.setdefault(app, []).append(name)
            result["applied_migrations"] = applied
            pending = {}
            for app in applied:
                directory = checkout / ("backend/apps" if label == "Onbora" else "") / app / "migrations"
                if directory.is_dir():
                    missing = sorted(p.stem for p in directory.glob("[0-9]*.py") if p.stem not in applied[app])
                    if missing:
                        pending[app] = missing
            result["unapplied_files_in_existing_local_apps"] = pending
        table = "ai_core_companyresearchjob" if label == "Onbora" else "research_researchjob"
        if table in tables:
            result["job_states"] = groups(connection, table, "state")
            if label == "Onbora":
                result["application_statuses"] = groups(connection, table, "application_status")
                result["job_error_codes"] = groups(connection, table, "error_code")
                column = "response_data"
            else:
                result["pipeline_versions"] = groups(connection, table, "pipeline_version")
                column = "result"
            outcomes, identities = Counter(), Counter()
            positive = invalid = accepted = 0
            per_pipeline = {}
            selected = f'"{column}", pipeline_version' if label == "Analysis" else f'"{column}", \'core_remote_jobs\''
            for raw, pipeline in connection.execute(f'SELECT {selected} FROM "{table}" WHERE state=\'completed\''):
                try:
                    payload = json.loads(raw or "{}")
                    payload = payload.get("result", payload) if isinstance(payload, dict) else None
                    if not isinstance(payload, dict):
                        invalid += 1
                        continue
                    facts = supported_facts(payload)
                    group = per_pipeline.setdefault(pipeline, {"completed": 0, "with_supported_facts": 0})
                    group["completed"] += 1
                    group["with_supported_facts"] += bool(facts)
                    positive += bool(facts)
                    accepted += len(facts)
                    outcomes[str(payload.get("outcome", "missing"))] += 1
                    identities[str(payload.get("identity", {}).get("status", "missing"))] += 1
                except (ValueError, TypeError, KeyError, AttributeError):
                    invalid += 1
            result["completed_job_results"] = {
                "outcomes": dict(outcomes), "identity_statuses": dict(identities),
                "with_supported_facts_using_current_core_adapter": positive,
                "supported_fact_occurrences_not_unique": accepted, "unreadable_results": invalid,
                "by_pipeline": per_pipeline}
        if "sales_enterprise_installed_offer" in tables:
            result["installed_offers"] = {"by_demo_marker": groups(connection, "sales_enterprise_installed_offer", "is_demo"),
                                          "by_contract_status": groups(connection, "sales_enterprise_installed_offer", "contract_status")}
        if "sales_enterprise" in tables:
            profiles = with_facts = invalid = 0
            for raw, in connection.execute("SELECT scraped_data FROM sales_enterprise"):
                try:
                    payload = json.loads(raw or "{}")
                    if isinstance(payload, dict) and "identity" in payload:
                        profiles += 1
                        with_facts += bool(supported_facts(payload))
                except (ValueError, TypeError, KeyError, AttributeError):
                    invalid += 1
            result["enterprise_research_profiles"] = {"v2_results": profiles, "with_supported_facts": with_facts,
                                                       "unreadable_payloads": invalid}
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--analysis-root", type=Path, required=True)
    parser.add_argument("--analysis-db", type=Path, help="Explicit file; defaults to checkout/db.sqlite3. No .env is loaded.")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    analysis = args.analysis_root.resolve(strict=True)
    analysis_db = (args.analysis_db or analysis / "db.sqlite3").resolve(strict=True)
    onbora_schema = json.loads((ROOT / "backend/resources/contracts/research-v2.schema.json").read_text(encoding="utf-8"))
    analysis_schema = json.loads((analysis / "docs/schema-v2.json").read_text(encoding="utf-8"))
    canonical = lambda data: json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    report = {"report_version": "core-ai-v2.baseline.1", "measured_at_utc": datetime.now(timezone.utc).isoformat(),
              "limitations": ["Local files only; does not establish active server configuration or production parity.",
                              "Supported facts are counted by the current adapter, not by expert truth annotation.",
                              "No network, providers, cloud inventory or raw business content exported."],
              "revisions": {"onbora": revision(ROOT), "analysis": revision(analysis)},
              "research_contract": {"structurally_equal": onbora_schema == analysis_schema,
                                    "onbora_sha256": hashlib.sha256(canonical(onbora_schema)).hexdigest(),
                                    "analysis_sha256": hashlib.sha256(canonical(analysis_schema)).hexdigest()},
              "databases": [database_baseline(ROOT / "backend/db.sqlite3", "Onbora", ROOT),
                            database_baseline(analysis_db, "Analysis", analysis)]}
    if analysis_db != (analysis / "db.sqlite3").resolve():
        report["analysis_default_file_comparison"] = database_baseline(analysis / "db.sqlite3", "Analysis", analysis)
    output = args.output.resolve()
    if output in {(ROOT / "backend/db.sqlite3").resolve(), analysis_db, (analysis / "db.sqlite3").resolve()}:
        raise ValueError("Output must not replace a source database")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print("Local aggregate baseline written; no application data changed.")


if __name__ == "__main__":
    main()

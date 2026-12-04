"""Derived-knowledge health: completeness is reported apart from synchronization success."""

import json
from datetime import datetime, timezone

import pytest
from test_api import OPENAPI_PAGE
from test_transactions import PublicSources, snapshot

from jev_docs import sync
from jev_docs.health import (
    attempt_health,
    claim_counts,
    health_report,
    knowledge_claims,
    knowledge_transitions,
    render_health,
)
from jev_docs.sync import knowledge_health, synchronize

NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)


def practice(ident, status, verdicts, historical=False, changed="2026-11-01"):
    return {
        "id": ident,
        "status": status,
        "last_changed": changed,
        "evidence_reviews": [
            {"source_id": source, "verdict": verdict} for source, verdict in verdicts.items()
        ],
        "historical_sources": [{"source_id": "docs:old"}] if historical else [],
    }


STATE = {
    "practices": {
        "items": [
            practice("supported", "recommended", {"docs:a": "supported"}),
            practice("changed", "unknown", {"docs:a": "unreviewed", "docs:b": "non_conflicting"}),
            practice("passages", "unknown", {"docs:c": "unverified_passages"}),
            practice("withdrawn", "unknown", {"docs:gone": "unavailable"}, historical=True),
            practice("rejected", "unknown", {"docs:a": "rejected"}),
            practice(
                "contradicted",
                "unknown",
                {"docs:a": "rejected", "docs:b": "non_conflicting"},
                historical=True,
            ),
        ]
    },
    "model-limitations": {
        "items": [
            {"id": "m:a", "status": "documented", "summary_kind": "repository-interpretation"},
            {
                "id": "m:b",
                "status": "documented",
                "summary_kind": "unknown",
                "provenance": [{"source_id": "docs:limits"}],
            },
            {
                "id": "m:c",
                "status": "unknown",
                "summary_kind": "repository-interpretation",
                "provenance": [{"source_id": "docs:removed"}],
            },
        ]
    },
    "api": {
        "provenance": [{"source_id": "docs:api/system-one"}],
        "missing_sources": [{"source_id": "docs:api"}],
        "properties": {
            "endpoint": {"status": "verified"},
            "request_fields": {"status": "unknown", "last_known": {"status": "verified"}},
            "model_default": {"status": "unknown", "last_known": {"status": "curated_unverified"}},
        },
    },
    "primitives": {"items": [{"id": "noul", "source": {"source_id": "docs:n", "sha256": None}}]},
    "sdk-python": {
        "capabilities": [
            {"id": "http2", "status": "documented"},
            {"id": "old", "status": "unknown"},
        ]
    },
    "sdk-javascript": {"capabilities": []},
    "freshness": {
        "python": {"status": "up_to_date"},
        "javascript": {
            "status": "discrepancy",
            "discrepancy_first_observed": "2026-11-29T01:00:00Z",
        },
    },
}


def test_every_derived_claim_is_classified_by_its_evidence_not_its_label():
    claims = {(claim["layer"], claim["id"]): claim for claim in knowledge_claims(STATE)}
    assert {key: claim["status"] for key, claim in claims.items()} == {
        ("practices", "supported"): "verified",
        # Fetched but unreviewed or unmatched evidence awaits review.
        ("practices", "changed"): "unknown",
        ("practices", "passages"): "unknown",
        # Earlier support with nothing current to review is stale, not pending.
        ("practices", "withdrawn"): "stale",
        ("practices", "rejected"): "unsupported",
        # Earlier support does not soften a reviewed contradiction into staleness.
        ("practices", "contradicted"): "unsupported",
        ("model-limitations", "m:a"): "verified",
        ("model-limitations", "m:b"): "unknown",
        ("model-limitations", "m:c"): "stale",
        ("api", "endpoint"): "verified",
        ("api", "request_fields"): "stale",
        # A never-verified curated value is not a lost fact.
        ("api", "model_default"): "unsupported",
        ("primitives", "noul"): "stale",
        ("sdk-python", "release"): "verified",
        ("sdk-python", "capability:http2"): "verified",
        ("sdk-python", "capability:old"): "stale",
        ("sdk-javascript", "release"): "stale",
    }
    # Only sources a reviewer can act on are named.
    assert claims[("practices", "changed")]["review"] == ["docs:a"]
    assert claims[("model-limitations", "m:b")]["review"] == ["docs:limits"]
    assert claims[("model-limitations", "m:c")]["review"] == []
    assert claims[("api", "request_fields")]["review"] == ["docs:api", "docs:api/system-one"]
    assert claim_counts(claims.values())["practices"] == {
        "verified": 1,
        "unknown": 2,
        "stale": 1,
        "unsupported": 2,
    }
    assert knowledge_claims({}) == [] and knowledge_claims({"practices": None, "api": []}) == []


def test_transitions_report_only_lost_or_regained_verification():
    def claims(**statuses):
        return [
            {"layer": "practices", "id": ident, "status": status, "review": ["docs:a"]}
            for ident, status in statuses.items()
        ]

    before = claims(lost="verified", regained="unknown", worse="unknown", same="verified")
    after = claims(
        lost="unknown", regained="verified", worse="stale", same="verified", new="unknown"
    )
    transitions = knowledge_transitions(before, after)
    assert [(item["id"], item["from"], item["to"]) for item in transitions["degraded"]] == [
        ("lost", "verified", "unknown")
    ]
    assert transitions["degraded"][0]["review"] == ["docs:a"]
    assert [item["id"] for item in transitions["recovered"]] == ["regained"]
    # A first observation has nothing to lose.
    assert knowledge_transitions([], after) == {"degraded": [], "recovered": []}
    many = claims(**{f"rule-{index}": "verified" for index in range(40)})
    lost = claims(**{f"rule-{index}": "stale" for index in range(40)})
    bounded = attempt_health(many, lost)
    assert bounded["degraded_total"] == 40 and len(bounded["degraded"]) == 10
    # Publication rejects diagnostics above 16 KiB; health must never cause that.
    assert len(json.dumps(bounded)) < 4096


def test_report_dates_gaps_from_history_and_marks_only_regressions_sustained():
    events = [
        {"category": "model_limitation", "entity": "m:b", "observed_at": "2026-11-28T00:00:00Z"},
        {"category": "model_limitation", "entity": "m:c", "observed_at": "2026-10-01T00:00:00Z"},
        {"category": "model_limitation", "entity": "m:c", "observed_at": "2026-11-03T09:00:00Z"},
        {"category": "api", "entity": "api", "observed_at": "2026-10-20T00:00:00Z"},
    ]
    report = health_report(STATE, events, NOW)
    attention = {(claim["layer"], claim["id"]): claim for claim in report["attention"]}
    assert ("practices", "supported") not in attention
    assert attention[("practices", "changed")]["age_days"] == 30
    assert attention[("model-limitations", "m:b")]["sustained"] is False  # 3 days
    recent = attention[("model-limitations", "m:c")]
    assert (recent["since"], recent["age_days"], recent["sustained"]) == ("2026-11-03", 28, True)
    assert attention[("sdk-javascript", "release")]["since"] == "2026-11-29"
    # Never supported is a legitimate permanent state, however old.
    assert attention[("api", "model_default")]["sustained"] is False
    assert attention[("primitives", "noul")]["since"] is None
    assert report["review_required"]["docs:a"] == ["practices/changed"]
    assert "docs:removed" not in report["review_required"]
    rendered = render_health(report)
    assert "| practices | 1 | 2 | 1 | 2 |" in rendered
    assert "model-limitations/m:c: stale since 2026-11-03 (28 days)" in rendered
    assert "Verification lost" not in rendered


class Reference(PublicSources):
    def __init__(self):
        super().__init__()
        self.pages["api/system-one"] = OPENAPI_PAGE


def test_lost_api_verification_publishes_and_is_reported_for_review(tmp_path, monkeypatch):
    upstream = Reference()
    monkeypatch.setenv("JEVDOCS_OBSERVED_AT", "2026-11-01T00:00:00Z")
    first = {}
    synchronize(tmp_path, upstream, strict=True, attempt=first)
    assert first["knowledge_health"]["counts"]["api"]["verified"] == 6
    assert first["knowledge_health"]["degraded_total"] == 0

    # Upstream appends a second specification: every declaration becomes ambiguous.
    upstream.pages["api/system-one"] = OPENAPI_PAGE + OPENAPI_PAGE.split("## OpenAPI")[1]
    monkeypatch.setenv("JEVDOCS_OBSERVED_AT", "2026-11-02T00:00:00Z")
    attempt = {}
    result = synchronize(tmp_path, upstream, strict=True, attempt=attempt)
    # Synchronization succeeds and is publishable; completeness is a separate fact.
    assert attempt["publication_eligible"] and "last_successful_sync" in attempt
    health = attempt["knowledge_health"]
    assert health == result["knowledge_health"]
    assert health["counts"]["api"] == {"verified": 0, "unknown": 0, "stale": 6, "unsupported": 1}
    assert {(item["id"], item["to"]) for item in health["degraded"]} == {
        (name, "stale")
        for name in (
            "endpoint",
            "request_fields",
            "required_fields",
            "model_required",
            "question_types",
            "response_shape",
        )
    }
    assert all(item["review"] == ["docs:api/system-one"] for item in health["degraded"])

    diagnostics = tmp_path.parent / "attempt.json"
    diagnostics.write_text(json.dumps(attempt))
    later = datetime(2026, 11, 12, tzinfo=timezone.utc)
    before = snapshot(tmp_path)
    report = knowledge_health(tmp_path, diagnostics, later)
    assert snapshot(tmp_path) == before  # Reporting never writes generated state.
    assert report["degraded_total"] == 6
    assert len(report["review_required"]["docs:api/system-one"]) == 6
    stale = next(claim for claim in report["attention"] if claim["id"] == "endpoint")
    assert (stale["since"], stale["age_days"], stale["sustained"]) == ("2026-11-02", 10, True)
    # An unchanged later observation reports the same gap without a new transition.
    quiet = {}
    synchronize(tmp_path, upstream, strict=True, attempt=quiet)
    assert quiet["knowledge_health"]["degraded_total"] == 0
    assert quiet["knowledge_health"]["counts"] == health["counts"]

    upstream.pages["api/system-one"] = OPENAPI_PAGE
    recovered = {}
    synchronize(tmp_path, upstream, strict=True, attempt=recovered)
    assert recovered["knowledge_health"]["recovered_total"] == 6


def test_transitions_of_an_unpromoted_attempt_are_not_reported(tmp_path):
    synchronize(tmp_path, Reference(), strict=True)
    degraded = {"layer": "api", "id": "endpoint", "from": "verified", "to": "stale", "review": []}
    attempt = {
        "phase": "validation",
        "knowledge_health": {"degraded_total": 1, "degraded": [degraded]},
    }
    diagnostics = tmp_path.parent / "attempt.json"
    diagnostics.write_text(json.dumps(attempt))
    assert knowledge_health(tmp_path, diagnostics, NOW)["degraded_total"] == 0
    diagnostics.write_text(json.dumps({**attempt, "phase": "sync-complete"}))
    assert knowledge_health(tmp_path, diagnostics, NOW)["degraded_total"] == 1
    assert knowledge_health(tmp_path, tmp_path.parent / "absent.json", NOW)["degraded_total"] == 0


@pytest.mark.parametrize("degraded", [0, 2])
def test_command_reports_to_the_job_without_failing_for_incomplete_knowledge(
    tmp_path, monkeypatch, capsys, degraded
):
    synchronize(tmp_path / "tree", PublicSources(), strict=True)
    item = {"layer": "api", "id": "endpoint", "from": "verified", "to": "stale", "review": []}
    diagnostics = tmp_path / "attempt.json"
    diagnostics.write_text(
        json.dumps(
            {
                "phase": "sync-complete",
                "knowledge_health": {"degraded_total": degraded, "degraded": [item] * degraded},
            }
        )
    )
    summary, output = tmp_path / "summary.md", tmp_path / "output"
    monkeypatch.setattr(sync, "ROOT", tmp_path / "tree")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    # Unknown API claims exist in this tree, yet completeness never fails the command.
    assert sync.main(["health", "--github", "--diagnostics", str(diagnostics)]) == 0
    printed = capsys.readouterr().out
    assert output.read_text() == f"knowledge_degraded={'true' if degraded else 'false'}\n"
    assert summary.read_text().startswith("# Derived knowledge health")
    assert ("::error title=Derived knowledge degraded::2 verified" in printed) is bool(degraded)
    assert sync.main(["health", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["counts"]["primitives"]["stale"] == 3

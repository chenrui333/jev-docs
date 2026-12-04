"""Semantic completeness of derived evidence, separate from synchronization success.

A synchronization can fetch, validate and publish every source while the claims
derived from them quietly lose support. This module only reads generated state:
it never changes evidence requirements, and `unknown` remains a legitimate status.

Claim statuses:

- ``verified``: current evidence supports the claim under its review policy.
- ``unknown``: current evidence exists but awaits review of a new or changed context.
- ``stale``: only last-known evidence remains; the source or its support is gone.
- ``unsupported``: no current or earlier verified evidence.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import datetime, timezone
from typing import Any

STATUSES = ("verified", "unknown", "stale", "unsupported")
PENDING_VERDICTS = frozenset({"unreviewed", "unverified_passages"})
SUSTAINED_DAYS = 7
# Event category and whether events name each claim (or the whole layer).
_EVENT_SCOPE = {
    "practices": ("practice", True),
    "model-limitations": ("model_limitation", True),
    "api": ("api", False),
    "primitives": ("primitive", True),
    "sdk-python": ("sdk", False),
    "sdk-javascript": ("sdk", False),
}


def _claim(layer, ident, status, review=(), since=None):
    return {
        "layer": layer,
        "id": str(ident),
        "status": status,
        "review": sorted({source for source in review if isinstance(source, str)}),
        "since": since,
    }


def _source_ids(records: Any) -> list[str]:
    return [
        record["source_id"]
        for record in records or []
        if isinstance(record, dict) and isinstance(record.get("source_id"), str)
    ]


def _items(value: Any, key: str = "items") -> list[dict[str, Any]]:
    records = value.get(key, []) if isinstance(value, dict) else []
    return [item for item in records if isinstance(item, dict) and "id" in item]


def knowledge_claims(state: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Classify every derived claim in a mapping of state name to parsed snapshot."""
    claims = []
    for item in _items(state.get("practices")):
        pending = [
            review.get("source_id")
            for review in item.get("evidence_reviews", [])
            if isinstance(review, dict) and review.get("verdict") in PENDING_VERDICTS
        ]
        verdicts = {
            review.get("verdict")
            for review in item.get("evidence_reviews", [])
            if isinstance(review, dict)
        }
        if item.get("status") == "recommended":
            status = "verified"
        elif pending:
            status = "unknown"
        elif "rejected" in verdicts:
            # A reviewed current context contradicts the claim: earlier support does
            # not make it merely stale.
            status = "unsupported"
        else:
            status = "stale" if item.get("historical_sources") else "unsupported"
        claims.append(_claim("practices", item["id"], status, pending, item.get("last_changed")))
    for item in _items(state.get("model-limitations")):
        if item.get("status") != "documented":
            status = "stale"
        elif item.get("summary_kind") in {None, "repository-interpretation"}:
            # Legacy items predate the interpretation marker and carried reviewed text.
            status = "verified"
        else:
            status = "unknown"
        # A withdrawn section has nothing current to review.
        review = _source_ids(item.get("provenance")) if status == "unknown" else []
        claims.append(_claim("model-limitations", item["id"], status, review))
    api = state.get("api")
    properties = api.get("properties") if isinstance(api, dict) else None
    for name, fact in sorted(properties.items()) if isinstance(properties, dict) else []:
        if not isinstance(fact, dict):
            continue
        last_known = fact.get("last_known")
        if fact.get("status") == "verified":
            status = "verified"
        elif isinstance(last_known, dict) and last_known.get("status") == "verified":
            status = "stale"
        else:
            status = "unsupported"
        review = (
            _source_ids(api.get("provenance")) + _source_ids(api.get("missing_sources"))
            if status == "stale"
            else []
        )
        claims.append(_claim("api", name, status, review))
    for item in _items(state.get("primitives")):
        source = item.get("source") if isinstance(item.get("source"), dict) else {}
        status = "verified" if source.get("sha256") else "stale"
        claims.append(_claim("primitives", item["id"], status, _source_ids([source])))
    freshness = state.get("freshness") if isinstance(state.get("freshness"), dict) else {}
    for kind in ("python", "javascript"):
        layer = f"sdk-{kind}"
        if not isinstance(state.get(layer), dict):
            continue
        entry = freshness.get(kind) if isinstance(freshness.get(kind), dict) else {}
        healthy = entry.get("status") == "up_to_date"
        since = None if healthy else str(entry.get("discrepancy_first_observed") or "")[:10]
        claims.append(_claim(layer, "release", "verified" if healthy else "stale", (), since))
        for item in _items(state[layer], "capabilities"):
            status = "verified" if item.get("status") == "documented" else "stale"
            claims.append(_claim(layer, f"capability:{item['id']}", status))
    return claims


def claim_counts(claims: Iterable[Mapping[str, Any]]) -> dict[str, dict[str, int]]:
    counts: dict[str, dict[str, int]] = {}
    for claim in claims:
        layer = counts.setdefault(claim["layer"], dict.fromkeys(STATUSES, 0))
        layer[claim["status"]] += 1
    return dict(sorted(counts.items()))


def knowledge_transitions(
    before: Iterable[Mapping[str, Any]], after: Iterable[Mapping[str, Any]]
) -> dict[str, list[dict[str, Any]]]:
    """Claims present in both observations whose verification was lost or regained."""
    previous = {(claim["layer"], claim["id"]): claim["status"] for claim in before}
    result: dict[str, list[dict[str, Any]]] = {"degraded": [], "recovered": []}
    for claim in after:
        old = previous.get((claim["layer"], claim["id"]))
        if old is None or old == claim["status"] or "verified" not in (old, claim["status"]):
            continue
        kind = "recovered" if claim["status"] == "verified" else "degraded"
        result[kind].append(
            {
                "layer": claim["layer"],
                "id": claim["id"],
                "from": old,
                "to": claim["status"],
                "review": claim["review"],
            }
        )
    return result


def attempt_health(before, after, limit: int = 10) -> dict[str, Any]:
    """Bounded per-attempt summary; publication rejects oversized diagnostics."""
    transitions = knowledge_transitions(before, after)
    return {
        "counts": claim_counts(after),
        "degraded_total": len(transitions["degraded"]),
        "recovered_total": len(transitions["recovered"]),
        "degraded": transitions["degraded"][:limit],
        "recovered": [
            {"layer": item["layer"], "id": item["id"]} for item in transitions["recovered"][:limit]
        ],
    }


def _day(value: Any) -> datetime | None:
    try:
        return datetime.fromisoformat(str(value)[:10]).replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def health_report(
    state: Mapping[str, Any],
    events: Iterable[Mapping[str, Any]] = (),
    now: datetime | None = None,
    attempt: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Describe current completeness, how long each gap has lasted and what to review."""
    now = now or datetime.now(timezone.utc)
    latest: dict[tuple[str, str], str] = {}
    for event in events:
        key = (str(event.get("category")), str(event.get("entity")))
        observed = str(event.get("observed_at") or "")
        latest[key] = max(latest.get(key, ""), observed)
    claims = knowledge_claims(state)
    attention = []
    for claim in claims:
        if claim["status"] == "verified":
            continue
        category, per_claim = _EVENT_SCOPE[claim["layer"]]
        since = claim["since"] or latest.get(
            (category, claim["id"] if per_claim else claim["layer"]), ""
        )
        started = _day(since)
        age = (now - started).days if started else None
        attention.append(
            {
                **claim,
                "since": since[:10] or None,
                "age_days": age,
                # Never-supported claims (no declared default, say) are not a regression.
                "sustained": claim["status"] != "unsupported"
                and age is not None
                and age >= SUSTAINED_DAYS,
            }
        )
    review: dict[str, list[str]] = {}
    for claim in attention:
        for source in claim["review"]:
            review.setdefault(source, []).append(f"{claim['layer']}/{claim['id']}")
    # Transitions describe a completed, promoted synchronization only.
    promoted = isinstance(attempt, Mapping) and attempt.get("phase") == "sync-complete"
    observed = attempt.get("knowledge_health") if promoted else None
    observed = observed if isinstance(observed, Mapping) else {}
    return {
        "counts": claim_counts(claims),
        "attention": attention,
        "review_required": {source: sorted(ids) for source, ids in sorted(review.items())},
        "degraded": list(observed.get("degraded", [])),
        "degraded_total": int(observed.get("degraded_total", 0)),
        "recovered": list(observed.get("recovered", [])),
    }


def render_health(report: Mapping[str, Any]) -> str:
    lines = [
        "# Derived knowledge health",
        "",
        "Synchronization success is reported separately; `unknown` is a legitimate status.",
        "",
        "| Layer | " + " | ".join(STATUSES) + " |",
        "| --- |" + " ---: |" * len(STATUSES),
    ]
    for layer, counts in report["counts"].items():
        lines.append(f"| {layer} | " + " | ".join(str(counts[s]) for s in STATUSES) + " |")
    if report["degraded"]:
        lines += ["", f"## Verification lost in this synchronization ({report['degraded_total']})"]
        lines += [
            f"- {item['layer']}/{item['id']}: {item['from']} → {item['to']}"
            + (f" (review {', '.join(item['review'])})" if item["review"] else "")
            for item in report["degraded"]
        ]
    if report["recovered"]:
        lines += ["", "## Verification regained in this synchronization"]
        lines += [f"- {item['layer']}/{item['id']}" for item in report["recovered"]]
    if report["review_required"]:
        lines += ["", "## Sources whose changes require review"]
        lines += [
            f"- {source}: {', '.join(claims)}"
            for source, claims in report["review_required"].items()
        ]
    sustained = [claim for claim in report["attention"] if claim["sustained"]]
    if sustained:
        lines += ["", f"## Unverified for at least {SUSTAINED_DAYS} days"]
        lines += [
            f"- {claim['layer']}/{claim['id']}: {claim['status']} since {claim['since']} "
            f"({claim['age_days']} days)"
            for claim in sustained
        ]
    return "\n".join(lines) + "\n"

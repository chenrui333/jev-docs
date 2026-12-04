import copy
import json
from pathlib import Path

import pytest

from jev_docs import sync
from jev_docs.practice_reviews import practice_context

# Mechanism tests run against a frozen rule table and matching passage fixtures.
# The production table is editorial data that changes with upstream guidance; only
# tests marked `production_rules` read it.
FROZEN_PRACTICE_RULES = tuple(
    {**rule, "claims": [tuple(claim) for claim in rule["claims"]]}
    for rule in json.loads(
        (Path(__file__).parent / "fixtures/practice-rules.json").read_text(encoding="utf-8")
    )
)


@pytest.fixture(autouse=True)
def frozen_practice_rules(request, monkeypatch):
    if request.node.get_closest_marker("production_rules") is None:
        monkeypatch.setattr(sync, "PRACTICE_RULES", FROZEN_PRACTICE_RULES)


@pytest.fixture
def review_contexts(monkeypatch):
    """Explicitly review authored fixture snapshots; never approve mutated inputs implicitly."""
    registry = copy.deepcopy(sync.REVIEWED_PRACTICE_CONTEXTS)
    monkeypatch.setattr(sync, "REVIEWED_PRACTICE_CONTEXTS", registry)

    def approve(contents, artifacts, verdicts):
        for sid, text in contents.items():
            _context, digest = practice_context(text)
            artifact = artifacts[sid]
            registry.setdefault(sid, {})[digest] = {
                "source_url": artifact.url,
                "source_sha256": artifact.sha256,
                "verdicts": dict(verdicts[sid]),
            }

    return approve

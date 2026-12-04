import copy
import hashlib
import json
import re
from pathlib import Path

import pytest

from jev_docs import inventories
from jev_docs.inventories import cookbooks, model_limitations, render_limitations
from jev_docs.sync import Artifact, derive_practices, semantic_events
from jev_docs.text import excerpt


def evidence(sid, text):
    return {
        sid: Artifact(
            sid, "documentation", "https://docs.typesafe.ai/" + sid[5:] + ".md", text.encode()
        )
    }


def limitations(model="jev-1.13", mitigation="Count in code."):
    return f"Applies to `{model}`. Last reviewed 2026-09-17.\n\n## Counting\n\nThe model cannot count reliably.\n\n**Instead:** {mitigation}\n"


def test_model_applicability_identity_mitigation_and_conservative_absence():
    sid = "docs:model-jaggedness/jev-1.13"
    text = limitations()
    old = model_limitations({sid: text}, evidence(sid, text), None)
    assert old["items"][0]["id"] == "jev-1.13:counting"
    changed = limitations(mitigation="Parse and count in code.")
    new = model_limitations({sid: changed}, evidence(sid, changed), old)
    events = semantic_events({"model-limitations": old}, {"model-limitations": new}, "today")
    assert [(e["category"], e["change"]) for e in events] == [("model_limitation", "modified")]
    absent = model_limitations({}, {}, old)
    assert absent["items"][0]["status"] == "unknown"
    assert absent["items"][0]["provenance"] == old["items"][0]["provenance"]
    later_sid = "docs:model-jaggedness/jev-1.14"
    later = limitations("jev-1.14", "This version has different guidance.")
    both = model_limitations(
        {sid: text, later_sid: later}, evidence(sid, text) | evidence(later_sid, later), old
    )
    assert {item["model"] for item in both["items"]} == {"jev-1.13", "jev-1.14"}
    assert both["items"][0] == old["items"][0]
    with pytest.raises(RuntimeError, match="applicability"):
        model_limitations({sid: later}, evidence(sid, later), old)
    with pytest.raises(RuntimeError, match="empty limitations"):
        model_limitations({sid: text.split("##")[0]}, evidence(sid, text), old)


def test_limitations_unknown_sections_do_not_copy_or_invent_guidance():
    sid = "docs:model-jaggedness/jev-1.13"
    text = limitations(mitigation="Private-looking upstream prose. " * 100)
    state = model_limitations({sid: text}, evidence(sid, text), None)
    item = state["items"][0]
    assert item["summary_kind"] == "unknown"
    assert item["summary"].startswith("Unknown:")
    assert len(item["summary"]) <= 160
    assert item["mitigation"] is None
    assert item["provenance"] == [
        {
            "source_id": sid,
            "url": evidence(sid, text)[sid].url + "#counting",
            "sha256": hashlib.sha256(text.encode()).hexdigest(),
        }
    ]
    assert "Private-looking" not in render_limitations(state)
    assert model_limitations({sid: text}, evidence(sid, text), state) == state
    novel = text.replace("## Counting", "## Never reviewed")
    novel_state = model_limitations({sid: novel}, evidence(sid, novel), None)
    assert novel_state["items"][0]["summary_kind"] == "unknown"


UNVERSIONED = (
    "# Model jaggedness\n\nJev is not perfect.\n\n## The failure modes in detail\n\n"
    "| 1 | [Counting](#counting) |\n\n## Counting\n\nThe model cannot count reliably.\n\n"
    '```python\nclient = TypeSafeClient(model="jev-latest")\n```\n\n'
    "## Math and Numbers\n\nKeep arithmetic in code.\n"
)


def test_limitations_page_without_a_stated_version_is_tracked_as_unversioned():
    sid = "docs:model-jaggedness"
    versioned_sid = "docs:model-jaggedness/jev-1.13"
    previous = model_limitations(
        {versioned_sid: limitations()}, evidence(versioned_sid, limitations()), None
    )
    state = model_limitations({sid: UNVERSIONED}, evidence(sid, UNVERSIONED), previous)
    by_id = {item["id"]: item for item in state["items"]}
    # The moved page's sections are current evidence; the withdrawn versioned page is not.
    assert sorted(by_id) == [
        "jev-1.13:counting",
        "unversioned:counting",
        "unversioned:math-and-numbers",
    ]
    assert by_id["jev-1.13:counting"]["status"] == "unknown"
    current = by_id["unversioned:math-and-numbers"]
    assert (current["model"], current["status"], current["last_reviewed"]) == (
        "unversioned",
        "documented",
        None,
    )
    assert current["provenance"][0]["url"].endswith("/model-jaggedness.md#math-and-numbers")
    # An example's alias is not applicability, and a reviewed jev-1.13 interpretation
    # of an identically named section is not inherited.
    assert {by_id[key]["summary_kind"] for key in by_id if key.startswith("unversioned:")} == {
        "unknown"
    }
    rendered = render_limitations(state)
    assert "## unversioned / Math and Numbers" in rendered
    assert "Upstream last reviewed: not stated." in rendered
    assert "Upstream last reviewed: 2026-09-17." in rendered
    assert model_limitations({sid: UNVERSIONED}, evidence(sid, UNVERSIONED), state) == state

    stated = "Applies to `jev-1.14`. Last reviewed 2026-11-30.\n\n" + UNVERSIONED
    scoped = model_limitations({sid: stated}, evidence(sid, stated), None)
    assert {(item["model"], item["last_reviewed"]) for item in scoped["items"]} == {
        ("jev-1.14", "2026-11-30")
    }
    index_only = "# Model jaggedness\n\n- [Jev 1.13](/model-jaggedness/jev-1.13)\n"
    assert model_limitations({sid: index_only}, evidence(sid, index_only), None)["items"] == []


def test_first_unversioned_limitations_are_a_tracking_baseline_not_additions():
    sid = "docs:model-jaggedness"
    versioned_sid = "docs:model-jaggedness/jev-1.13"
    old = model_limitations(
        {versioned_sid: limitations()}, evidence(versioned_sid, limitations()), None
    )
    new = model_limitations({sid: UNVERSIONED}, evidence(sid, UNVERSIONED), old)
    events = semantic_events({"model-limitations": old}, {"model-limitations": new}, "today")
    changes = {event["entity"]: event for event in events}
    # The page predates this extraction: its sections were not just added upstream.
    assert {key: event["change"] for key, event in changes.items()} == {
        "jev-1.13:counting": "modified",
        "unversioned:counting": "baseline",
        "unversioned:math-and-numbers": "baseline",
    }
    assert "not an upstream addition" in changes["unversioned:counting"]["summary"]
    assert not semantic_events({"model-limitations": new}, {"model-limitations": new}, "later")

    grown = UNVERSIONED + "\n## Generation\n\nFree text is out of scope.\n"
    grown = grown.replace("Keep arithmetic in code.", "Compute exactly in code.")
    later = model_limitations({sid: grown}, evidence(sid, grown), new)
    events = semantic_events({"model-limitations": new}, {"model-limitations": later}, "later")
    # Once tracked, new and edited sections are ordinary upstream transitions.
    assert {event["entity"]: event["change"] for event in events} == {
        "unversioned:generation": "added",
        "unversioned:math-and-numbers": "modified",
    }


def test_local_limitation_review_is_a_verification_change_not_an_upstream_edit(monkeypatch):
    sid = "docs:model-jaggedness/jev-1.13"
    text = limitations()
    unreviewed = model_limitations({sid: text}, evidence(sid, text), None)
    item = unreviewed["items"][0]
    assert item["summary_kind"] == "unknown"
    # Approving the exact observed section changes only the local interpretation.
    monkeypatch.setitem(
        inventories._COMPLETE_LIMITATION_HASHES, "counting", item["complete_section_sha256"]
    )
    reviewed = model_limitations({sid: text}, evidence(sid, text), unreviewed)
    assert reviewed["items"][0]["summary_kind"] == "repository-interpretation"
    [event] = semantic_events(
        {"model-limitations": unreviewed}, {"model-limitations": reviewed}, "today"
    )
    assert (event["change"], event["entity"]) == ("verification_changed", "jev-1.13:counting")
    assert "unknown → repository-interpretation" in event["summary"]
    assert "not an upstream limitation change" in event["summary"]
    [withdrawn] = semantic_events(
        {"model-limitations": reviewed}, {"model-limitations": unreviewed}, "later"
    )
    assert withdrawn["change"] == "verification_changed" and withdrawn["id"] != event["id"]

    # An upstream edit stays an ordinary modification, even if a review lands with it.
    edited = limitations(mitigation="Parse and count in code.")
    changed = model_limitations({sid: edited}, evidence(sid, edited), reviewed)
    [upstream] = semantic_events(
        {"model-limitations": reviewed}, {"model-limitations": changed}, "later"
    )
    assert upstream["change"] == "modified"
    removed = model_limitations({}, {}, reviewed)
    [absent] = semantic_events({"model-limitations": reviewed}, {"model-limitations": removed}, "x")
    assert absent["change"] == "modified"  # Status changed: the section disappeared.


def test_authored_interpretation_change_regenerates_instead_of_blocking_sync(tmp_path, monkeypatch):
    from test_transactions import PublicSources

    from jev_docs.sync import synchronize, validate_tree

    upstream = PublicSources()
    upstream.pages["model-jaggedness/jev-1.13"] = limitations()
    synchronize(tmp_path, upstream, strict=True)
    state_path = tmp_path / "state/model-limitations.json"
    item = json.loads(state_path.read_text())["items"][0]
    assert item["summary_kind"] == "unknown"
    validate_tree(tmp_path, strict=True)

    # A maintainer approves the exact observed section in the authored table.
    monkeypatch.setitem(
        inventories._COMPLETE_LIMITATION_HASHES, "counting", item["complete_section_sha256"]
    )
    # The committed tree is consistent but predates the table: say how to proceed.
    with pytest.raises(RuntimeError, match="interpretations are outdated; run sync"):
        validate_tree(tmp_path, strict=True)
    # Supplied text that the recorded state does not explain is still rejected.
    guide = tmp_path / "MODEL_LIMITATIONS.md"
    original = guide.read_text()
    guide.write_text(original.replace("Unknown: this section", "Injected: this section"))
    with pytest.raises(RuntimeError, match="rendering disagrees with state"):
        synchronize(tmp_path, upstream, strict=True)
    guide.write_text(original)

    result = synchronize(tmp_path, upstream, strict=True)
    assert result["events"] == 1
    regenerated = json.loads(state_path.read_text())["items"][0]
    assert regenerated["summary_kind"] == "repository-interpretation"
    assert regenerated["summary"] in guide.read_text()
    validate_tree(tmp_path, strict=True)
    assert synchronize(tmp_path, upstream, strict=True)["events"] == 0


def test_unversioned_interpretation_applies_only_to_its_reviewed_complete_section(monkeypatch):
    sid = "docs:model-jaggedness"

    def counting(text):
        state = model_limitations({sid: text}, evidence(sid, text), None)
        return next(item for item in state["items"] if item["section"] == "counting")

    observed = counting(UNVERSIONED)
    assert observed["summary_kind"] == "unknown"
    monkeypatch.setitem(
        inventories._UNVERSIONED_LIMITATION_INTERPRETATIONS,
        "counting",
        (observed["complete_section_sha256"], "Reviewed fixture interpretation."),
    )
    reviewed = counting(UNVERSIONED)
    assert (reviewed["summary"], reviewed["summary_kind"]) == (
        "Reviewed fixture interpretation.",
        "repository-interpretation",
    )
    # Any edit to the section, including its example, withdraws the interpretation.
    assert counting(UNVERSIONED.replace("jev-latest", "jev-preview"))["summary_kind"] == "unknown"
    # The approval is not inherited by a versioned page with the same section.
    assert (
        inventories._limitation_summary(
            "jev-1.13", "counting", None, observed["complete_section_sha256"]
        )[1]
        == "unknown"
    )


def test_authored_unversioned_interpretations_are_short_and_hash_bound():
    for section, (digest, summary) in inventories._UNVERSIONED_LIMITATION_INTERPRETATIONS.items():
        assert re.fullmatch(r"[a-z0-9-]+", section) and re.fullmatch(r"[0-9a-f]{64}", digest)
        assert 0 < len(summary) <= 240 and not summary.startswith("Unknown")


@pytest.fixture
def legacy_limitations():
    # Frozen historical schema with synthetic prose; never the mutable generated tree.
    path = Path(__file__).parent / "fixtures/legacy-limitations.json"
    return json.loads(path.read_text())


def test_legacy_migration_preserves_evidence_without_republishing_quotes(legacy_limitations):
    recorded = legacy_limitations
    original = copy.deepcopy(recorded)
    retained = model_limitations({}, {}, recorded)
    assert all(item["status"] == "unknown" for item in retained["items"])
    assert all(item["mitigation"] is None for item in retained["items"])
    assert all(item["summary_kind"] == "repository-interpretation" for item in retained["items"])
    for before, after in zip(recorded["items"], retained["items"], strict=True):
        for field in ("id", "model", "section_text_sha256", "provenance", "last_reviewed"):
            assert before[field] == after[field]
    # Historical rendering remains available, but migrated output drops its quotations.
    legacy_rendering = render_limitations(recorded)
    rendered = render_limitations(retained)
    for item in recorded["items"]:
        assert item["summary"] in legacy_rendering
        assert item["summary"] not in rendered
        assert item["mitigation"] not in rendered
    assert recorded == original
    for field, value in (("model", "jev-1.14"), ("section_text_sha256", "0" * 64)):
        changed = copy.deepcopy(retained)
        changed["items"][0][field] = value
        assert retained["items"][0]["summary"] not in render_limitations(changed)


def test_limitation_quotation_policy_migration_is_local_baseline(legacy_limitations):
    recorded = legacy_limitations
    upgraded = model_limitations({}, {}, recorded)
    # Isolate the local format migration from absence/status transitions.
    for before, after in zip(recorded["items"], upgraded["items"], strict=True):
        after["status"] = before["status"]
        assert after["section_text_sha256"] == before["section_text_sha256"]
    old = {"model-limitations": recorded}
    new = {"model-limitations": upgraded}
    events = semantic_events(old, new, "today")
    assert len(events) == len(recorded["items"])
    assert all(event["change"] == "baseline" for event in events)
    assert semantic_events(old, new, "tomorrow") == [
        dict(event, observed_at="tomorrow") for event in events
    ]
    assert semantic_events(new, new, "tomorrow") == []
    changed = copy.deepcopy(new)
    changed["model-limitations"]["items"][0]["section_text_sha256"] = "0" * 64
    assert semantic_events(new, changed, "tomorrow")[0]["change"] == "modified"
    changed = copy.deepcopy(new)
    changed["model-limitations"]["items"][0]["status"] = "unknown"
    assert semantic_events(new, changed, "tomorrow")[0]["change"] == "modified"
    for field, value in (
        ("section_text_sha256", "0" * 64),
        ("status", "unknown"),
        ("model", "jev-1.14"),
        ("id", "jev-1.14:adversarial-content"),
    ):
        concurrent = copy.deepcopy(new)
        concurrent["model-limitations"]["items"][0][field] = value
        concurrent_events = semantic_events(old, concurrent, "today")
        if field == "id":
            # An identity change is separate removed/added tracking, not migration.
            assert {event["change"] for event in concurrent_events} >= {"removed", "added"}
            continue
        event = concurrent_events[0]
        assert event["change"] == "modified"
        assert semantic_events(concurrent, concurrent, "tomorrow") == []


@pytest.mark.parametrize(
    "suffix", ["```python\npass\n```", "<Info>Example</Info>", "<Tip>Example</Tip>"]
)
def test_complete_section_hash_includes_examples_and_callouts(monkeypatch, suffix):
    sid = "docs:model-jaggedness/jev-1.13"
    text = limitations() + suffix
    body = text.split("## Counting", 1)[1]
    complete_hash = hashlib.sha256(re.sub(r"\s+", " ", body).strip().encode()).hexdigest()
    monkeypatch.setitem(inventories._COMPLETE_LIMITATION_HASHES, "counting", complete_hash)
    old = model_limitations({sid: text}, evidence(sid, text), None)
    assert old["items"][0]["complete_section_sha256"] == complete_hash
    assert old["items"][0]["summary_kind"] == "repository-interpretation"
    changed = text + "\nThis section now requires additional review."
    new = model_limitations({sid: changed}, evidence(sid, changed), old)
    assert new["items"][0]["section_text_sha256"] == old["items"][0]["section_text_sha256"]
    assert new["items"][0]["complete_section_sha256"] != complete_hash
    assert new["items"][0]["summary_kind"] == "unknown"
    assert "Repository interpretation (unknown)" in render_limitations(new)
    events = semantic_events({"model-limitations": old}, {"model-limitations": new}, "today")
    assert len(events) == 1 and events[0]["change"] == "modified"
    legacy = copy.deepcopy(old)
    del legacy["items"][0]["complete_section_sha256"]
    baseline = semantic_events({"model-limitations": legacy}, {"model-limitations": old}, "today")
    assert baseline[0]["change"] == "baseline"
    concurrent = semantic_events({"model-limitations": legacy}, {"model-limitations": new}, "today")
    assert concurrent[0]["change"] == "modified"
    assert "evidence or status also changed" in concurrent[0]["summary"]


INDEX = "## Extraction\n\n| [Dates](/cookbooks/dates) | Extract date parts. | Beginner |\n"


def test_cookbook_category_level_and_independent_discovery():
    contents = {"docs:cookbooks": INDEX, "docs:cookbooks/early": "# Early"}
    artifacts = evidence("docs:cookbooks", INDEX) | evidence("docs:cookbooks/early", "# Early")
    state = cookbooks(
        contents,
        artifacts,
        [("https://docs.typesafe.ai/cookbooks/early", "Early", "Not indexed yet.")],
        None,
    )
    dates, early = state["items"]
    assert (dates["id"], dates["category"], dates["level"]) == (
        "cookbooks/dates",
        "extraction",
        "Beginner",
    )
    assert dates["indexed"] and not dates["discovered"]
    assert early["discovered"] and not early["indexed"] and early["level"] is None
    changed = cookbooks(
        {"docs:cookbooks": INDEX.replace("Beginner", "Advanced")},
        evidence("docs:cookbooks", INDEX),
        [],
        state,
    )
    events = semantic_events({"cookbooks": state}, {"cookbooks": changed}, "today")
    assert {(e["entity"], e["change"]) for e in events} == {
        ("cookbooks/dates", "modified"),
        ("cookbooks/early", "removed"),
    }
    added = semantic_events({"cookbooks": {"items": []}}, {"cookbooks": state}, "today")
    assert all(e["change"] == "added" for e in added)
    assert semantic_events({"cookbooks": state}, {"cookbooks": state}, "tomorrow") == []


@pytest.mark.parametrize(
    "text",
    [
        "# Changed format",
        INDEX.replace("Beginner", "Unrecognized"),
        INDEX.replace("| Beginner |", "|"),
        INDEX + INDEX,
    ],
)
def test_malformed_cookbook_index_fails_conservatively(text):
    with pytest.raises(RuntimeError):
        cookbooks({"docs:cookbooks": text}, evidence("docs:cookbooks", text), [], None)


@pytest.mark.parametrize(
    "link",
    [
        "https://example.com/cookbooks/dates",
        "http://docs.typesafe.ai.example/cookbooks/dates",
        "/patterns/dates",
    ],
)
def test_cookbook_index_links_must_stay_canonical_cookbooks(link):
    text = INDEX.replace("/cookbooks/dates", link)
    with pytest.raises(RuntimeError, match="noncanonical cookbook index link"):
        cookbooks({"docs:cookbooks": text}, evidence("docs:cookbooks", text), [], None)


def test_disappeared_cookbook_index_keeps_last_known_good_inventory():
    previous = cookbooks({"docs:cookbooks": INDEX}, evidence("docs:cookbooks", INDEX), [], None)
    # Losing the index is missing evidence, not proof that every cookbook was removed.
    with pytest.raises(RuntimeError, match="cookbook index disappeared"):
        cookbooks({}, {}, [], previous)
    assert cookbooks({}, {}, [], None)["items"] == []


def test_limitation_section_without_prose_is_not_promoted():
    sid = "docs:model-jaggedness/jev-1.13"
    text = limitations() + "\n## Counting dates\n\n```python\nlen(dates)\n```\n"
    with pytest.raises(RuntimeError, match="empty limitation section: .*#counting-dates"):
        model_limitations({sid: text}, evidence(sid, text), None)


def test_new_layer_establishes_baseline_not_historical_additions():
    events = semantic_events(
        {}, {"model-limitations": {"items": [{"id": "jev-1.13:counting"}]}}, "today"
    )
    assert len(events) == 1 and events[0]["change"] == "baseline"


def test_agent_practice_identity_survives_presentation_and_absence_is_unknown(review_contexts):
    sid = "docs:introduction/coding-agents"
    fixture = json.loads((Path(__file__).parent / "fixtures/practice-passages.json").read_text())
    text = fixture[sid]["text"]
    verdicts = {sid: {rule_id: "supported" for rule_id in fixture[sid]["recommended"]}}
    review_contexts({sid: text}, evidence(sid, text), verdicts)
    old = derive_practices({sid: text}, evidence(sid, text), None)
    wrapped = "<Note>\n" + text + "\n</Note>"
    unreviewed = derive_practices({sid: wrapped}, evidence(sid, wrapped), old)
    assert all(
        item["status"] == "unknown"
        for item in unreviewed["items"]
        if item["category"] == "agent-integration"
    )
    review_contexts({sid: wrapped}, evidence(sid, wrapped), verdicts)
    new = derive_practices({sid: wrapped}, evidence(sid, wrapped), old)
    agent_items = [i for i in new["items"] if i["category"] == "agent-integration"]
    assert len(agent_items) == 2 and all(i["status"] == "recommended" for i in agent_items)
    assert semantic_events({"practices": old}, {"practices": new}, "today") == []
    absent = derive_practices({}, {}, old)
    assert all(i["status"] == "unknown" for i in absent["items"])


def test_excerpt_boundaries_cleanliness_meaning_and_size():
    text = "<Note>\nThe first sentence wraps\nonto another line. The target uses x < 3 and y > 1, never equality.\n</Note>"
    result = excerpt(text, "target", 70)
    assert result == "The target uses x < 3 and y > 1, never equality."
    assert excerpt(text, "target", 70) == result
    assert (
        excerpt("* A list item with `target` and **meaning**.", "target")
        == "A list item with target and meaning."
    )
    long = "Target " + "word " * 100
    bounded = excerpt(long, "Target", 50)
    assert len(bounded) <= 50 and bounded.endswith("word …")
    assert excerpt("Do not " + "word " * 100 + "target", "target", 50) is None


def test_excerpt_from_jsx_prose_preserves_math_and_avoids_demo_state():
    text = '<div>{selected ? "Selected" : other}</div><details><summary>Demo</summary><p>The target computes x * y and x < 3.</p></details>'
    assert excerpt(text, "target") == "The target computes x * y and x < 3."


def test_new_evaluation_layer_baseline_id_ignores_observation_time():
    state = {
        "version": "0.2.1",
        "source_commit": "a" * 40,
        "observed_at": "today",
        "provenance": [],
    }
    first = semantic_events({}, {"evaluation-tool": state}, "today")[0]
    second = semantic_events(
        {}, {"evaluation-tool": {**state, "observed_at": "tomorrow"}}, "tomorrow"
    )[0]
    assert first["change"] == "baseline" and first["id"] == second["id"]

"""Interrupt promotion at every durable step; recovery must converge on one tree."""

import os
import shutil
from datetime import datetime, timedelta, timezone

import pytest
from test_transactions import PublicSources, snapshot

from jev_docs import sync, transactions
from jev_docs.sync import actionable_discrepancies, synchronize, validate_tree

PRIMITIVES = (("os", "replace"), ("os", "fsync"), ("shutil", "rmtree"))


class Interruption(OSError):
    pass


def changed_upstream():
    upstream = PublicSources()
    upstream.pages["page"] = "# A public page\n\nRevised evidence.\n"
    upstream.pages["added"] = "# A later page\n\nNew evidence.\n"
    return upstream


def tree(root):
    return {name: data for name, data in snapshot(root).items() if name != ".jev-docs.lock"}


def interrupted_sync(root, monkeypatch, fail_at=None):
    """Run the changing synchronization, failing the Nth durable primitive call."""
    calls = 0

    def counted(original):
        def call(*args, **kwargs):
            nonlocal calls
            calls += 1
            if calls == fail_at:
                raise Interruption("injected")
            return original(*args, **kwargs)

        return call

    with monkeypatch.context() as patch:
        for module, name in PRIMITIVES:
            target = os if module == "os" else shutil
            patch.setattr(target, name, counted(getattr(target, name)))
        if fail_at is None:
            synchronize(root, changed_upstream(), strict=True)
        else:
            with pytest.raises(Interruption):
                synchronize(root, changed_upstream(), strict=True)
    return calls


def test_interruption_at_every_durable_step_recovers_to_the_uninterrupted_tree(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("JEVDOCS_OBSERVED_AT", "2026-10-01T00:00:00Z")
    reference = tmp_path / "reference"
    synchronize(reference, PublicSources(), strict=True)
    before = tree(reference)
    monkeypatch.setenv("JEVDOCS_OBSERVED_AT", "2026-10-02T00:00:00Z")
    steps = interrupted_sync(reference, monkeypatch)
    expected = tree(reference)
    assert expected != before and "events/2026-10-02.json" in expected
    assert steps > 40  # Every file and directory flush, replacement and cleanup.

    outcomes = set()
    for step in range(1, steps + 1):
        root = tmp_path / f"step-{step}"
        monkeypatch.setenv("JEVDOCS_OBSERVED_AT", "2026-10-01T00:00:00Z")
        synchronize(root, PublicSources(), strict=True)
        monkeypatch.setenv("JEVDOCS_OBSERVED_AT", "2026-10-02T00:00:00Z")
        interrupted_sync(root, monkeypatch, fail_at=step)
        ready = (root / ".jev-docs-pending/READY").exists()
        partial = {
            name: data for name, data in tree(root).items() if not name.startswith(".jev-docs-")
        }
        if ready:
            # A committed batch may be half applied, and validation must say so
            # rather than judge (or bless) the intermediate tree.
            with pytest.raises(RuntimeError, match="pending synchronization promotion"):
                validate_tree(root, strict=True)
            outcomes.add("committed")
        elif partial == before:
            outcomes.add("untouched")
        else:
            # After the commit marker is cleared every target is already durable.
            assert partial == expected, f"step {step} left a torn tree without a journal"
            outcomes.add("applied")
        # A later observation at a different time must not rewrite a committed batch.
        monkeypatch.setenv("JEVDOCS_OBSERVED_AT", "2026-10-02T06:00:00Z")
        assert synchronize(root, changed_upstream(), strict=True)["events"] in {0, 2}
        recovered = tree(root)
        if ready or partial == expected:
            assert recovered == expected, f"step {step} did not roll the original batch forward"
        assert not (root / ".jev-docs-pending").exists()
        validate_tree(root, strict=True)
        assert synchronize(root, changed_upstream(), strict=True)["events"] == 0
        assert tree(root) == recovered
    assert outcomes == {"untouched", "committed", "applied"}


def test_interrupted_journal_cleanup_cannot_strand_a_committed_batch(tmp_path, monkeypatch):
    synchronize(tmp_path, PublicSources(), strict=True)
    remove = shutil.rmtree

    def torn_cleanup(path, *args, **kwargs):
        if os.path.basename(path) != transactions.PENDING:
            return remove(path, *args, **kwargs)
        # Lose candidate files, then die before the journal directory is gone.
        remove(os.path.join(path, "files"))
        raise Interruption("injected")

    with monkeypatch.context() as patch:
        patch.setattr(transactions.shutil, "rmtree", torn_cleanup)
        with pytest.raises(Interruption):
            synchronize(tmp_path, changed_upstream(), strict=True)
    # The commit marker was cleared first, so the leftovers are discardable rather
    # than a checksum failure needing operator repair.
    assert (tmp_path / ".jev-docs-pending").exists()
    assert not (tmp_path / ".jev-docs-pending/READY").exists()
    promoted = tree(tmp_path)
    assert synchronize(tmp_path, changed_upstream(), strict=True)["events"] == 0
    assert {k: v for k, v in promoted.items() if not k.startswith(".jev-docs-")} == tree(tmp_path)


def test_staged_rendering_fault_is_caught_before_promotion(tmp_path, monkeypatch):
    synchronize(tmp_path, PublicSources(), strict=True)
    before = tree(tmp_path)
    render = sync.render_daily_report
    calls = []

    def corrupt_first(day, events):
        calls.append(day)
        text = render(day, events)
        return text.replace("Semantic changes", "Torn write") if len(calls) == 1 else text

    monkeypatch.setattr(sync, "render_daily_report", corrupt_first)
    # Only strict validation of the stage compares each report with its events.
    with pytest.raises(RuntimeError, match="daily report disagrees with events"):
        synchronize(tmp_path, changed_upstream(), strict=False)
    assert tree(tmp_path) == before and len(calls) >= 2


def test_sdk_discrepancy_becomes_actionable_exactly_at_the_grace_period():
    first = datetime(2026, 10, 1, 12, 0, tzinfo=timezone.utc)
    freshness = {
        "grace_period_days": 3,
        "python": {
            "status": "discrepancy",
            "discrepancy_first_observed": first.isoformat().replace("+00:00", "Z"),
        },
    }
    expiry = first + timedelta(days=3)
    assert actionable_discrepancies(freshness, expiry - timedelta(seconds=1)) == []
    assert actionable_discrepancies(freshness, expiry) == ["python"]

import json

import pytest
from test_transactions import PublicSources, snapshot

from jev_docs.sync import Response, sha256_bytes, synchronize, validate_tree


class DelayedRelease(PublicSources):
    delayed = False

    def get(self, url):
        if self.delayed and "pypi.org" in url:
            return Response(
                url,
                json.dumps(
                    {
                        "info": {"name": "typesafe-sdk", "version": "0.2.0"},
                        "releases": {"0.1.0": [], "0.2.0": []},
                    }
                ).encode(),
                {},
            )
        return super().get(url)


def test_expired_sdk_mismatch_preserves_trusted_sdk_but_publishes_docs(tmp_path, monkeypatch):
    upstream = DelayedRelease()
    monkeypatch.setenv("JEVDOCS_OBSERVED_AT", "2026-10-01T00:00:00Z")
    synchronize(tmp_path, upstream, strict=True)
    trusted = (tmp_path / "state/sdk-python.json").read_bytes()
    upstream.delayed = True
    synchronize(tmp_path, upstream, strict=True)
    assert (tmp_path / "state/sdk-python.json").read_bytes() == trusted
    monkeypatch.setenv("JEVDOCS_OBSERVED_AT", "2026-10-05T00:00:00Z")
    upstream.pages["independent"] = "# Independently valid evidence"
    attempt = {}
    with pytest.raises(RuntimeError, match="release discrepancy"):
        synchronize(tmp_path, upstream, strict=True, attempt=attempt)
    assert attempt["publication_eligible"] is True
    assert attempt["health_errors"] == ["python"]
    assert (tmp_path / "state/sdk-python.json").read_bytes() == trusted
    coverage = json.loads((tmp_path / "state/source-coverage.json").read_text())
    assert "docs:independent" in {p["source_id"] for p in coverage["pages"]}
    validate_tree(tmp_path, strict=True)
    before = snapshot(tmp_path)
    with pytest.raises(RuntimeError, match="release discrepancy"):
        synchronize(tmp_path, upstream, strict=True)
    assert snapshot(tmp_path) == before
    upstream.delayed = False
    assert synchronize(tmp_path, upstream, strict=True)["health_errors"] == []
    validate_tree(tmp_path, strict=True)


def test_fetch_failure_never_grants_publication_eligibility(tmp_path, monkeypatch):
    upstream = DelayedRelease()
    monkeypatch.setenv("JEVDOCS_OBSERVED_AT", "2026-10-01T00:00:00Z")
    attempt = {}
    synchronize(tmp_path, upstream, strict=True, attempt=attempt)
    assert attempt["publication_eligible"]
    before = snapshot(tmp_path)
    upstream.fail_page = True
    with pytest.raises(RuntimeError, match="last-known-good"):
        synchronize(tmp_path, upstream, strict=True, attempt=attempt)
    assert not attempt.get("publication_eligible")
    assert snapshot(tmp_path) == before


def test_all_expired_sdks_are_reported_and_candidate_hashes_are_checked(tmp_path, monkeypatch):
    class BothDelayed(DelayedRelease):
        def get(self, url):
            if self.delayed and "registry.npmjs.org" in url:
                return Response(
                    url, b'{"name":"@typesafe-ai/sdk","dist-tags":{"latest":"0.2.0"}}', {}
                )
            return super().get(url)

    upstream = BothDelayed()
    monkeypatch.setenv("JEVDOCS_OBSERVED_AT", "2026-10-01T00:00:00Z")
    synchronize(tmp_path, upstream, strict=True)
    upstream.delayed = True
    synchronize(tmp_path, upstream, strict=True)
    monkeypatch.setenv("JEVDOCS_OBSERVED_AT", "2026-10-05T00:00:00Z")
    attempt = {}
    with pytest.raises(RuntimeError, match="python, javascript"):
        synchronize(tmp_path, upstream, strict=True, attempt=attempt)
    assert attempt["health_errors"] == ["python", "javascript"]
    freshness = json.loads((tmp_path / "state/freshness.json").read_text())
    assert all(freshness[k]["state_retained"] for k in ("python", "javascript"))
    freshness["python"]["candidate_provenance"][0]["sha256"] = "0" * 64
    (tmp_path / "state/freshness.json").write_text(json.dumps(freshness))
    with pytest.raises(RuntimeError, match="Candidate SDK provenance"):
        validate_tree(tmp_path, strict=True)


@pytest.mark.parametrize("kind", ["python", "javascript"])
def test_held_sdk_keeps_old_changelog_citations_while_navigation_updates(
    tmp_path, monkeypatch, kind
):
    class OneDelayed(PublicSources):
        delayed = False

        def get(self, url):
            if self.delayed and kind == "python" and "pypi.org" in url:
                return Response(
                    url,
                    b'{"info":{"name":"typesafe-sdk","version":"0.2.0"},"releases":{"0.2.0":[]}}',
                    {},
                )
            if self.delayed and kind == "javascript" and "registry.npmjs.org" in url:
                return Response(
                    url, b'{"name":"@typesafe-ai/sdk","dist-tags":{"latest":"0.2.0"}}', {}
                )
            return super().get(url)

    upstream = OneDelayed()
    page = f"sdk/{kind}/changelog"
    upstream.pages[page] = "## v0.1.0 (2026-09-01)\n- Original release notes."
    monkeypatch.setenv("JEVDOCS_OBSERVED_AT", "2026-10-01T00:00:00Z")
    synchronize(tmp_path, upstream, strict=True)
    sdk_path = tmp_path / f"state/sdk-{kind}.json"
    original = json.loads(sdk_path.read_text())
    original_citation = original["release_history"][0]["documented_changes_provenance"][0]
    upstream.delayed = True
    upstream.pages[page] = "## v0.1.0 (2026-09-01)\n- Rewritten mutable release notes."
    synchronize(tmp_path, upstream, strict=True)
    retained = json.loads(sdk_path.read_text())
    assert retained["release_history"][0]["documented_changes"] == ["Original release notes."]
    citation = retained["release_history"][0]["documented_changes_provenance"][0]
    sources = {
        s["source_id"]: s
        for s in json.loads((tmp_path / "state/sources.json").read_text())["artifacts"]
    }
    assert sources[citation["source_id"]]["sha256"] == original_citation["sha256"]
    assert sources[f"docs:{page}"]["sha256"] != citation["sha256"]
    validate_tree(tmp_path, strict=True)
    before = snapshot(tmp_path)
    synchronize(tmp_path, upstream, strict=True)
    assert snapshot(tmp_path) == before
    retained["release_history"][0]["documented_changes_provenance"][0]["sha256"] = "0" * 64
    sdk_path.write_text(json.dumps(retained))
    with pytest.raises(RuntimeError, match="SDK changelog provenance"):
        validate_tree(tmp_path, strict=True)


class NextRelease(PublicSources):
    """Publish 0.2.0 of one SDK at a new commit whose tagged configuration is given.

    A commit-pinned URL is content-addressed, so a defective release is a new
    commit; different bytes at an already observed commit are a corrupt fetch.
    """

    def __init__(self, kind, config):
        super().__init__()
        self.repo = "typesafe-sdk-python" if kind == "python" else "typesafe-sdk-js"
        self.config = config

    def get(self, url):
        if f"/{self.repo}/{'c' * 40}/" in url:
            return Response(url, self.config, {})
        if f"/{self.repo}/tags?" in url:
            body = [
                {"name": "v0.1.0", "commit": {"sha": "b" * 40}},
                {"name": "v0.2.0", "commit": {"sha": "c" * 40}},
            ]
        elif f"/{self.repo}/releases?" in url:
            body = [
                {"tag_name": tag, "published_at": published, "html_url": f"https://x.test/{tag}"}
                for tag, published in (("v0.1.0", "2026-09-01"), ("v0.2.0", "2026-10-02"))
            ]
        elif "pypi.org" in url and self.repo.endswith("python"):
            body = {
                "info": {"name": "typesafe-sdk", "version": "0.2.0"},
                "releases": {"0.1.0": [], "0.2.0": []},
            }
        elif "registry.npmjs.org" in url and self.repo.endswith("js"):
            body = {"name": "@typesafe-ai/sdk", "dist-tags": {"latest": "0.2.0"}}
        else:
            return super().get(url)
        return Response(url, json.dumps(body).encode(), {})


@pytest.mark.parametrize("kind", ["python", "javascript"])
@pytest.mark.parametrize("missing", [False, True])
def test_wrong_config_package_identity_retains_trusted_sdk(tmp_path, monkeypatch, kind, missing):
    upstream = PublicSources()
    monkeypatch.setenv("JEVDOCS_OBSERVED_AT", "2026-10-01T00:00:00Z")
    synchronize(tmp_path, upstream, strict=True)
    sdk_path = tmp_path / f"state/sdk-{kind}.json"
    trusted = sdk_path.read_bytes()

    if kind == "python":
        config = '[project]\nversion = "0.2.0"\nrequires-python = ">=3.10"\n'
        if not missing:
            config += 'name = "unrelated-package"\n'
    else:
        package = {"version": "0.2.0", "engines": {"node": ">=18"}}
        if not missing:
            package["name"] = "@typesafe-ai/other"
        config = json.dumps(package)

    monkeypatch.setenv("JEVDOCS_OBSERVED_AT", "2026-10-02T00:00:00Z")
    synchronize(tmp_path, NextRelease(kind, config.encode()), strict=True)
    assert sdk_path.read_bytes() == trusted
    freshness = json.loads((tmp_path / "state/freshness.json").read_text())[kind]
    assert freshness["state_retained"] is True
    assert freshness["tag"] is None
    discrepancy = "release_config_name_missing" if missing else "release_config_name_mismatch"
    assert freshness["discrepancies"] == [discrepancy]


@pytest.mark.parametrize("kind", ["python", "javascript"])
def test_malformed_tagged_config_keeps_trusted_sdk_and_publishes_independent_evidence(
    tmp_path, monkeypatch, kind
):
    upstream = PublicSources()
    monkeypatch.setenv("JEVDOCS_OBSERVED_AT", "2026-10-01T00:00:00Z")
    synchronize(tmp_path, upstream, strict=True)
    sdk_path = tmp_path / f"state/sdk-{kind}.json"
    trusted = sdk_path.read_bytes()
    changed = NextRelease(kind, b"\xff not configuration")
    changed.pages["page"] = "# A public page\n\nRevised evidence.\n"
    monkeypatch.setenv("JEVDOCS_OBSERVED_AT", "2026-10-02T00:00:00Z")
    assert synchronize(tmp_path, changed, strict=True)["events"]
    assert sdk_path.read_bytes() == trusted
    freshness = json.loads((tmp_path / "state/freshness.json").read_text())[kind]
    assert freshness["state_retained"] is True
    assert freshness["discrepancies"] == ["release_config_malformed"]
    docs = json.loads((tmp_path / "sources/docs.typesafe.ai/manifest.json").read_text())
    page = next(item for item in docs["artifacts"] if item["source_id"] == "docs:page")
    assert page["sha256"] == sha256_bytes(changed.pages["page"].encode())
    validate_tree(tmp_path, strict=True)

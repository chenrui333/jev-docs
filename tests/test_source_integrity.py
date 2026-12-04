"""Successful responses that are not the requested evidence must not become history."""

import json

import pytest
from test_transactions import PublicSources, snapshot

from jev_docs import sync
from jev_docs.sync import FetchError, Response, require_text_source, synchronize

HTML = b"<!DOCTYPE html>\n<html><head><title>Page not found</title></head><body>404</body></html>"


def substituted(matches, body, headers=None):
    upstream = PublicSources()
    original = upstream.get

    def get(url):
        response = original(url)
        return Response(url, body, headers or {}) if matches(url) else response

    upstream.get = get
    return upstream


@pytest.mark.parametrize(
    "marker,body,headers",
    [
        ("/page.md", HTML, {}),
        ("/page.md", b"\xef\xbb\xbf \n<html lang='en'><body>Sign in</body></html>", {}),
        ("/page.md", b"<HTML>\n<body>Maintenance</body>", {}),
        # A declared HTML document is not the Markdown representation, whatever it holds.
        (
            "/page.md",
            b"# A public page\n\nOriginal evidence.\n",
            {"content-type": "Text/HTML; charset=utf-8"},
        ),
        ("/page.md", b"# A public page\x00\x00binary", {}),
        ("/llms.txt", HTML, {}),
        ("/SKILL.md", HTML, {}),
        ("system-one-adapter-python/" + "b" * 40 + "/README.md", HTML, {}),
    ],
    ids=[
        "page-error-document",
        "page-html-after-bom",
        "page-html-without-doctype",
        "page-declared-html",
        "page-binary",
        "index-error-document",
        "skill-error-document",
        "tool-readme-error-document",
    ],
)
def test_successful_response_with_the_wrong_document_is_a_failed_observation(
    tmp_path, marker, body, headers
):
    synchronize(tmp_path, PublicSources(), strict=True)
    before = snapshot(tmp_path)
    upstream = substituted(lambda url: url.endswith(marker), body, headers)
    with pytest.raises(RuntimeError):
        synchronize(tmp_path, upstream, strict=True)
    # No modification, removal or withdrawn evidence is recorded for an error page.
    assert snapshot(tmp_path) == before


@pytest.mark.parametrize(
    "body,content_type",
    [
        (b"<Note>Markdown pages may open with components.</Note>\n\n# Title\n", "text/markdown"),
        (b'<div align="center">logo</div>\n\n# Title\n', "text/plain; charset=utf-8"),
        (b"# Serving HTML\n\nStart documents with `<!DOCTYPE html>` and `<html>`.\n", ""),
        (
            b"<!-- generated -->\n# Title\n\n<html-like> prose is not a document.\n",
            "text/x-markdown",
        ),
        (b"> ## Documentation Index\n\n# Title\n", "application/octet-stream"),
    ],
)
def test_text_source_validation_does_not_judge_upstream_formatting(body, content_type):
    headers = {"content-type": content_type} if content_type else {}
    response = Response("https://docs.typesafe.ai/page.md", body, headers)
    assert require_text_source(response) is response


def test_rejection_names_the_source_without_echoing_its_body():
    response = Response("https://docs.typesafe.ai/page.md?token=secret", HTML, {})
    with pytest.raises(FetchError) as caught:
        require_text_source(response)
    assert caught.value.code == "unexpected_document"
    assert "docs.typesafe.ai/page.md" in str(caught.value)
    assert "secret" not in str(caught.value) and "not found" not in str(caught.value)


def test_page_form_is_still_accepted_when_markdown_is_missing(tmp_path):
    upstream = PublicSources()
    original = upstream.get

    def get(url):
        if url.endswith("/page.md"):
            raise FetchError("missing", 404)
        if url.endswith("/page"):
            return Response(url, HTML, {"content-type": "text/html"})
        return original(url)

    upstream.get = get
    # The HTML form is the documented fallback for an absent Markdown representation.
    synchronize(tmp_path, upstream, strict=True)
    sources = json.loads((tmp_path / "state/sources.json").read_text())["artifacts"]
    page = next(item for item in sources if item["source_id"] == "docs:page")
    assert page["fetch_url"] == "https://docs.typesafe.ai/page" and page["bytes"] == len(HTML)


PINNED = {
    "skill:typesafe-ai": (
        lambda url: "/skills/" in url and url.endswith("SKILL.md"),
        b"# Skill\nMove deterministic work into the model.",
    ),
    # Each replacement is well-formed and would otherwise be a plausible change.
    "github:typesafe-ai/typesafe-sdk-python:v0.1.0:pyproject.toml": (
        lambda url: "typesafe-sdk-python/" in url and url.endswith("pyproject.toml"),
        b'[project]\nname = "typesafe-sdk"\nversion = "0.1.0"\nrequires-python = ">=3.13"\n',
    ),
    "github:typesafe-ai/typesafe-sdk-js:v0.1.0:package.json": (
        lambda url: url.endswith("package.json"),
        b'{"name": "@typesafe-ai/sdk", "version": "0.1.0", "engines": {"node": ">=24"}}',
    ),
    "github:typesafe-ai/system-one-adapter-python:pyproject.toml": (
        lambda url: "system-one-adapter-python/" in url and url.endswith("pyproject.toml"),
        b'[project]\nname = "system-one-adapter"\nversion = "0.1.0"\nrequires-python = ">=3.12"\n',
    ),
}


@pytest.mark.parametrize("source_id", sorted(PINNED))
def test_changed_bytes_at_an_observed_commit_are_investigated_not_accepted(tmp_path, source_id):
    matches, body = PINNED[source_id]
    synchronize(tmp_path, PublicSources(), strict=True)
    before = snapshot(tmp_path)
    upstream = substituted(matches, body)
    with pytest.raises(RuntimeError, match="commit-pinned source differs") as caught:
        synchronize(tmp_path, upstream, strict=True)
    assert source_id in str(caught.value)
    # In particular, no SDK runtime "change" or skill revision enters history.
    assert snapshot(tmp_path) == before
    # The recorded bytes are still accepted, so a transient corruption heals itself.
    assert synchronize(tmp_path, PublicSources(), strict=True)["events"] == 0
    assert snapshot(tmp_path) == before

    # After investigation an operator can replace the suspect record explicitly.
    synchronize(tmp_path, upstream, strict=True, accept_pinned_changes=[source_id])
    sources = json.loads((tmp_path / "state/sources.json").read_text())["artifacts"]
    record = next(item for item in sources if item["source_id"] == source_id)
    assert record["bytes"] == len(body)
    with pytest.raises(RuntimeError, match="commit-pinned source differs"):
        synchronize(tmp_path, PublicSources(), strict=True)


def test_new_commit_with_new_bytes_remains_an_ordinary_observation(tmp_path):
    synchronize(tmp_path, PublicSources(), strict=True)

    class Revised(PublicSources):
        def get(self, url):
            if "/skills/commits?" in url:
                return Response(url, json.dumps([{"sha": "d" * 40}]).encode(), {})
            if "/skills/" in url and url.endswith("SKILL.md"):
                assert "d" * 40 in url
                return Response(url, b"# Skill\nA revised skill at a new commit.", {})
            return super().get(url)

    result = synchronize(tmp_path, Revised(), strict=True)
    assert result["events"] == 1
    skill = json.loads((tmp_path / "state/skill.json").read_text())
    assert skill["commit"] == "d" * 40


def test_command_line_passes_the_explicit_pinned_override(monkeypatch):
    seen = {}

    def record(*args, **kwargs):
        seen.update(kwargs)
        return {"events": 0}

    monkeypatch.setattr(sync, "synchronize", record)
    assert sync.main(["sync", "--accept-pinned-change", "skill:typesafe-ai"]) == 0
    assert seen["accept_pinned_changes"] == ["skill:typesafe-ai"]
    assert sync.main(["sync"]) == 0 and seen["accept_pinned_changes"] == []


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"default_branch": "main"},
        {"full_name": "typesafe-ai/another-project", "default_branch": "main"},
        {"full_name": "typesafe-ai/typesafe-sdk-python"},
        {"full_name": "typesafe-ai/typesafe-sdk-python", "default_branch": ""},
    ],
    ids=["empty", "anonymous", "foreign", "no-default-branch", "blank-default-branch"],
)
@pytest.mark.parametrize(
    "repository", ["typesafe-ai/typesafe-sdk-python", "typesafe-ai/system-one-adapter-python"]
)
def test_repository_metadata_must_identify_the_requested_repository(tmp_path, repository, body):
    synchronize(tmp_path, PublicSources(), strict=True)
    before = snapshot(tmp_path)
    if body.get("full_name") == "typesafe-ai/typesafe-sdk-python" and "adapter" in repository:
        body = {**body, "full_name": repository}
    upstream = substituted(
        lambda url: url == f"https://api.github.com/repos/{repository}", json.dumps(body).encode()
    )
    # Previously recorded as this repository's metadata, with `main` assumed.
    with pytest.raises(RuntimeError, match="metadata schema invalid"):
        synchronize(tmp_path, upstream, strict=True)
    assert snapshot(tmp_path) == before


def test_repository_identity_comparison_ignores_case_only(tmp_path):
    upstream = substituted(
        lambda url: url == "https://api.github.com/repos/typesafe-ai/typesafe-sdk-js",
        json.dumps({"full_name": "TypeSafe-AI/typesafe-sdk-js", "default_branch": "main"}).encode(),
    )
    synchronize(tmp_path, upstream, strict=True)

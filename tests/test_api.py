import hashlib

import pytest
from test_transactions import PublicSources, snapshot

from jev_docs.sync import Artifact, derive_state, semantic_events, synchronize

REFERENCE = """# API reference
## Evaluation endpoint
```http
POST https://api.typesafe.ai/v1/systemone
```
## Request body
<ParamField body="state" type="string | object | array" required>Content</ParamField>
<ParamField body="model" type="string" required>Use "jev-latest".</ParamField>
<ParamField body="questions" type="map<string, Question>" required>
<Expandable title="entries"><ParamField body="id" type="Question">Nested</ParamField></Expandable>
</ParamField>
## Question types
### Choice
<ParamField body="type" type="&#x22;choice&#x22;" required />
### Noul
<ParamField body="type" type="&#x22;noul&#x22;" required />
### Score
<ParamField body="type" type="&#x22;score&#x22;" required />
"""
# Exact, bounded Response body section from the reviewed official API page.
RESPONSE = """
One answer per question, returned under the same ids you provided.

<ResponseField name="model" type="string" required>
  The model that performed the evaluation.
</ResponseField>

<ResponseField name="answers" type="map<string, Answer>" required>
  One [Answer](#answer-types) per question, keyed by the same ids you used in questions.

  <Expandable title="map entries">
    <ResponseField name="‹question id›" type="Answer">
      The same id you chose in questions.
    </ResponseField>
  </Expandable>
</ResponseField>

<ResponseField name="usage" type="object" required>
  Token usage for the request.

  <Expandable title="properties">
    <ResponseField name="input_tokens" type="integer" />

    <ResponseField name="output_tokens" type="integer" />
  </Expandable>
</ResponseField>

```json Example response theme={null}
{
  "model": "jev-1.13.0",
  "answers": {
    "is_urgent": {
      "type": "noul",
      "noul": 0.95
    }
  },
  "usage": { "input_tokens": 296, "output_tokens": 20 }
}
```
"""
REFERENCE += "## Response body\n" + RESPONSE


def derive(text=REFERENCE, previous=None):
    artifacts = (
        {}
        if text is None
        else {
            "docs:api": Artifact(
                "docs:api", "documentation", "https://docs.typesafe.ai/api.md", text.encode()
            )
        }
    )
    return derive_state({} if text is None else {"docs:api": text}, artifacts, {"api": previous})[
        "api"
    ]


def test_required_model_is_not_a_default_inferred_from_an_example():
    api = derive()
    assert api["model_default"] is None
    assert api["model_required"] is True
    assert api["required_fields"] == ["model", "questions", "state"]
    assert api["request_fields"] == ["model", "questions", "state"]
    assert api["response_shape"] == "answers map keyed by question id"
    assert api["properties"]["model_required"]["status"] == "verified"
    assert api["properties"]["model_default"]["status"] == "unknown"
    assert api["question_types"] == ["choice", "noul", "score"]
    # Extraction normalizes entity-encoded literals, but evidence stays verbatim.
    for evidence in api["properties"]["question_types"]["evidence"]:
        assert evidence["excerpt"] in REFERENCE
        assert "&#x22;" in evidence["excerpt"]
    response_evidence = api["properties"]["response_shape"]["evidence"]
    assert all(e["excerpt"] in REFERENCE for e in response_evidence)
    assert any("same ids" in e["excerpt"].lower() for e in response_evidence)


def test_optional_default_requires_an_explicit_declaration():
    optional = REFERENCE.replace(
        'body="model" type="string" required', 'body="model" type="string" default="jev-optional"'
    )
    api = derive(optional)
    assert api["model_required"] is False
    assert api["model_default"] == "jev-optional"
    assert api["endpoint"] == derive()["endpoint"]
    assert api["question_types"] == derive()["question_types"]


def test_conflicting_declarations_are_unknown_not_arbitrarily_selected():
    page = REFERENCE.replace(
        "## Question types",
        '<ParamField body="model" type="string">Optional</ParamField>\n## Question types',
    )
    api = derive(page)
    assert api["model_required"] is None
    assert api["model_default"] is None
    assert api["properties"]["model_required"]["status"] == "unknown"
    assert api["endpoint"] == derive()["endpoint"]
    assert api["request_fields"] == ["model", "questions", "state"]
    assert api["required_fields"] is None


@pytest.mark.parametrize(
    "declaration",
    [
        'body="type" type="string"',
        'body="type"',
        "body='type' type='\"unknown\"'",
        'body="type" type={questionType}',
        'body="type" type="&#x22;other&#x22;" extra=\'unsupported\'',
        'body="type" type="&#x22;other&#x22;" type="&#x22;duplicate&#x22;"',
        'body="type" type="unterminated',
    ],
)
def test_unknown_type_declaration_does_not_verify_a_partial_list(declaration):
    page = REFERENCE.replace("## Response body", f"<ParamField {declaration} />\n## Response body")
    api = derive(page)
    assert api["question_types"] is None
    assert any("question_types is unknown" in w for w in api["warnings"])


@pytest.mark.parametrize(
    ("attribute", "expected"),
    [
        ('type="string required value"', False),
        ('type="string" required={true}', True),
        ('type="string" required={false}', False),
        ('type="string" required={isRequired}', None),
        ('type="string" required="false"', None),
        ("type='string' required", None),
    ],
)
def test_requiredness_uses_attributes_not_quoted_words(attribute, expected):
    page = REFERENCE.replace('type="string" required>Use', f"{attribute}>Use")
    api = derive(page)
    assert api["model_required"] is expected
    assert api["model_default"] is None
    if expected is None:
        assert any("model_required is unknown" in w for w in api["warnings"])


@pytest.mark.parametrize(
    "sentence",
    [
        "Answers do not use the same ids you provided.",
        "Not the same ids you provided.",
        "Same ids you provided are not guaranteed.",
        "One answer per question, not returned under the same ids you provided.",
        "Do not assume: Same ids you provided.",
        'An example says "Same ids you provided."',
    ],
)
def test_nonaffirmative_response_correlation_is_unknown(sentence):
    api = derive(REFERENCE.replace("returned under the same ids you provided.", sentence))
    assert api["response_shape"] is None
    assert any("response_shape is unknown" in w for w in api["warnings"])


def test_fenced_examples_do_not_establish_declarations_or_correlation():
    page = REFERENCE.replace(
        "## Question types",
        '```mdx\n<ParamField body="example" required />\n```\n## Question types',
    ).replace(
        "## Response body",
        '~~~mdx\n<ParamField body="type" type="&#x22;example&#x22;" />\n~~~\n## Response body',
    )
    api = derive(page)
    assert api["request_fields"] == ["model", "questions", "state"]
    assert api["question_types"] == ["choice", "noul", "score"]
    fenced = REFERENCE.replace(
        "returned under the same ids you provided.", "\n```text\nSame ids you provided.\n```\n"
    )
    assert derive(fenced)["response_shape"] is None


@pytest.mark.parametrize(
    "addition",
    [
        "Answer IDs differ from question IDs.",
        "Answers aren't keyed by question IDs.",
        "Same ids you provided.",
        "An unrelated usage note.",
    ],
)
def test_unreviewed_response_context_is_unknown_even_with_familiar_affirmation(addition):
    page = REFERENCE + "\n" + addition + "\n"
    api = derive(page)
    assert api["response_shape"] is None
    prop = api["properties"]["response_shape"]
    assert prop["method"] == "reviewed_reference_interpretation"
    assert "review" in prop["reason"].lower()
    assert any("response_shape is unknown" in w for w in api["warnings"])
    for name in (
        "endpoint",
        "request_fields",
        "required_fields",
        "model_required",
        "question_types",
    ):
        assert api[name] == derive()[name]


def test_reviewed_response_interpretation_has_verbatim_evidence_and_section_hash():
    api = derive()
    prop = api["properties"]["response_shape"]
    assert prop["method"] == "reviewed_reference_interpretation"
    normalized = "\n".join(line.rstrip() for line in RESPONSE.splitlines()).strip()
    assert prop["reviewed_section_sha256"] == hashlib.sha256(normalized.encode()).hexdigest()
    assert prop["observed_section_sha256"] == prop["reviewed_section_sha256"]
    assert "repository interpretation" in prop["interpretation"]
    assert api["response_shape"] == "answers map keyed by question id"
    assert all(e["excerpt"] in REFERENCE and len(e["excerpt"]) <= 240 for e in prop["evidence"])


def test_review_scope_includes_fenced_response_examples_but_not_other_sections():
    page = REFERENCE.replace('"output_tokens": 20', '"output_tokens": 21')
    assert derive(page)["response_shape"] is None
    assert (
        derive(REFERENCE + "\n## Other section\nUnreviewed prose.")["response_shape"]
        == derive()["response_shape"]
    )
    whitespace_only = REFERENCE.replace("\n", "  \r\n")
    assert derive(whitespace_only)["response_shape"] == derive()["response_shape"]


def test_missing_citations_remain_historical_and_warn_until_restored():
    old = derive()
    old["provenance"].append(
        {
            "source_id": "docs:migrating-to-v1",
            "url": "https://docs.typesafe.ai/migrating-to-v1",
            "sha256": "a" * 64,
        }
    )
    api = derive(previous=old)
    assert api["missing_sources"][0]["source_id"] == "docs:migrating-to-v1"
    assert any("disappeared" in w for w in api["warnings"])
    assert derive(previous=api)["warnings"] == api["warnings"]
    missing = derive(None, api)
    assert missing["endpoint"] is None
    assert missing["properties"]["endpoint"]["last_known"]["value"] == old["endpoint"]
    assert derive(None, missing)["properties"] == missing["properties"]
    restored = derive(previous=missing)
    assert restored["properties"]["endpoint"]["status"] == "verified"


def test_legacy_curated_default_is_not_promoted_to_verified_history():
    api = derive(previous={"model_default": "jev-latest", "provenance": []})
    known = api["properties"]["model_default"]["last_known"]
    assert known["status"] == "curated_unverified"
    assert api["model_default"] is None


def test_curated_to_verified_migration_is_tracking_not_upstream_history():
    current = derive()
    legacy = {
        "endpoint": current["endpoint"],
        "request_fields": ["model", "state", "questions"],
        "question_types": current["question_types"],
        "model_default": "jev-latest",
        "response_shape": current["response_shape"],
        "provenance": current["provenance"],
    }
    events = semantic_events({"api": legacy}, {"api": current}, "2026-10-18")
    assert len(events) == 1
    assert events[0]["change"] == "baseline"
    assert "corrected repository assumptions" in events[0]["summary"]
    assert semantic_events({"api": current}, {"api": derive(previous=current)}, "later") == []


@pytest.mark.parametrize("old_hash", ["a" * 64, None])
def test_first_verified_snapshot_does_not_deny_unknown_upstream_contract_changes(old_hash):
    current = derive()
    source = {**current["provenance"][0], "sha256": old_hash}
    legacy = {"model_default": "jev-latest", "provenance": [source]}
    events = semantic_events({"api": legacy}, {"api": current}, "2026-10-18")
    assert len(events) == 1
    assert events[0]["change"] == "baseline"
    summary = events[0]["summary"]
    assert "first verified snapshot" in summary
    assert "no historical API behavior inferred" in summary
    assert "not an upstream" not in summary
    if old_hash:
        assert "upstream source changed" in summary


@pytest.mark.parametrize(
    "page",
    [
        None,
        REFERENCE.replace(
            'body="model" type="string" required',
            'body="model" type="string" required={unsupported}',
        ),
    ],
)
def test_api_verification_loss_and_recovery_are_not_contract_changes(page):
    verified = derive()
    unknown = derive(page, verified)
    events = semantic_events({"api": verified}, {"api": unknown}, "loss")
    assert len(events) == 1
    assert events[0]["change"] == "verification_changed"
    assert "verification" in events[0]["summary"].lower()
    historical = [s for s in events[0]["sources"] if s.get("role") == "historical"]
    assert historical
    assert historical[0]["sha256"] == verified["provenance"][0]["sha256"]
    repeated = derive(page, unknown)
    assert semantic_events({"api": unknown}, {"api": repeated}, "repeat") == []
    recovery = semantic_events({"api": repeated}, {"api": derive(previous=repeated)}, "recovery")
    assert len(recovery) == 1
    assert recovery[0]["change"] == "verification_changed"
    changed = derive(
        REFERENCE.replace(
            "https://api.typesafe.ai/v1/systemone", "https://api.typesafe.ai/v2/systemone"
        )
    )
    assert semantic_events({"api": verified}, {"api": changed}, "change")[0]["change"] == "modified"


@pytest.mark.parametrize(
    "negative",
    [
        "Answers do not use the same ids you provided.",
        "The same ids you provided are not guaranteed.",
        "Answers use different keys from the questions.",
    ],
)
def test_conflicting_response_correlation_is_unknown(negative):
    page = REFERENCE.replace("## Response body", "## Response body\n" + negative + "\n")
    assert derive(page)["response_shape"] is None


def test_long_declarations_cannot_verify_with_clipped_evidence():
    padding = 'description="' + "x" * 250 + '" '
    page = REFERENCE.replace('<ParamField body="model"', "<ParamField " + padding + 'body="model"')
    page = page.replace('<ParamField body="type"', "<ParamField " + padding + 'body="type"')
    page = page.replace(
        '<ResponseField name="answers"', "<ResponseField " + padding + 'name="answers"'
    )
    api = derive(page)
    for name in (
        "model_required",
        "request_fields",
        "required_fields",
        "question_types",
        "response_shape",
    ):
        assert api["properties"][name]["status"] == "unknown"
        assert any(name + " is unknown" in w for w in api["warnings"])
    assert all(e["excerpt"] in page for p in api["properties"].values() for e in p["evidence"])


def test_api_transaction_is_idempotent_and_fetch_failure_preserves_tree(tmp_path):
    upstream = PublicSources()
    upstream.pages["api"] = REFERENCE
    synchronize(tmp_path, upstream, strict=True)
    before = snapshot(tmp_path)
    assert synchronize(tmp_path, upstream, strict=True)["events"] == 0
    assert snapshot(tmp_path) == before
    upstream.fail_page = True
    with pytest.raises(RuntimeError, match="last-known-good"):
        synchronize(tmp_path, upstream, strict=True)
    assert snapshot(tmp_path) == before


@pytest.mark.parametrize(
    "title,claim",
    [("Request body", "request_fields"), ("Response body", "response_shape")],
)
def test_duplicate_authoritative_sections_do_not_hide_conflicts(title, claim):
    page = REFERENCE + f"\n## {title}\nConflicting, unreviewed declarations.\n"
    api = derive(page)
    assert api["properties"][claim]["status"] == "unknown"
    assert api[claim] is None
    assert api["endpoint"] == derive()["endpoint"]


def test_nested_map_entries_are_not_promoted_to_request_parameters():
    nested = (
        '<Expandable title="entries"><Expandable title="inner">'
        '<ParamField body="nested" type="string" /></Expandable>'
    )
    page = REFERENCE.replace('<Expandable title="entries">', nested)
    api = derive(page)
    assert api["request_fields"] == ["model", "questions", "state"]
    assert api["required_fields"] == ["model", "questions", "state"]


def test_unbalanced_map_entry_markup_makes_request_contract_unknown():
    api = derive(REFERENCE.replace("</Expandable>", "", 1))
    assert api["request_fields"] is None
    assert api["model_required"] is None
    assert api["endpoint"] == derive()["endpoint"]


@pytest.mark.parametrize("text", [None, "# Unrecognized API reference layout\n"])
def test_migration_without_verified_facts_is_unknown_evidence_not_verified_baseline(text):
    original = derive()
    legacy = {
        "endpoint": original["endpoint"],
        "model_default": "jev-latest",
        "provenance": original["provenance"],
    }
    unknown = derive(text, legacy)
    assert all(p["status"] == "unknown" for p in unknown["properties"].values())
    events = semantic_events({"api": legacy}, {"api": unknown}, "2026-10-18")
    assert len(events) == 1
    assert events[0]["change"] == "verification_changed"
    assert any(s["role"] == "historical" for s in events[0]["sources"])
    assert semantic_events({"api": unknown}, {"api": derive(text, unknown)}, "later") == []


@pytest.mark.parametrize(
    "wrap",
    [
        lambda tag: f"<!-- {tag} -->",
        lambda tag: f"`{tag}`",
        lambda tag: f"\n    {tag}\n",
        lambda tag: f"\n\t{tag}\n",
        lambda tag: f"<code>{tag}</code>",
        lambda tag: f'<PRE class="example">{tag}</PRE>',
        lambda tag: f"<script>{tag}</script>",
        lambda tag: f"<style>{tag}</style>",
        lambda tag: f"<template>{tag}</template>",
        lambda tag: f"<blockquote>{tag}</blockquote>",
        lambda tag: f'<BLOCKQUOTE class="example">{tag}</BLOCKQUOTE>',
        lambda tag: f"<blockquote><blockquote>{tag}</blockquote></blockquote>",
        lambda tag: f"[legacy](https://example.test '{tag}')",
        lambda tag: f"![legacy](https://example.test '{tag}')",
        lambda tag: f"[legacy]: https://example.test '{tag}'\n\n[legacy]",
        lambda tag: f"[legacy]: https://example.test\n[legacy]: https://example.test '{tag}'",
        lambda tag: f"<span title='{tag}'>legacy label</span>",
        lambda tag: f"<Note description='{tag}' />",
        lambda tag: f"<span data-details='{tag}'><strong>label</strong></span>",
        lambda tag: f'<code title="/>">{tag}</code>',
        lambda tag: f"> {tag}",
        lambda tag: f"> ~~~mdx\n> {tag}\n> ~~~",
        lambda tag: f"  >> ~~~mdx\n  >> {tag}\n  >> ~~~",
        lambda tag: f"> > ```mdx\n> > {tag}\n> > ```",
        lambda tag: f"- ~~~mdx\n  {tag}\n  ~~~",
        lambda tag: f"1. ~~~mdx\n   {tag}\n   ~~~",
        lambda tag: f"123) ```mdx\n     {tag}\n     ```",
        lambda tag: f"- outer\n  - ~~~mdx\n    {tag}\n    ~~~",
    ],
)
def test_inactive_parameter_examples_do_not_manufacture_request_contract(wrap):
    ghost = '<ParamField body="ghost" type="string" required />'
    # Terminate containers before the active declarations; otherwise an ordinary
    # blockquote can legitimately include a lazy continuation paragraph.
    page = REFERENCE.replace("## Request body", "## Request body\n" + wrap(ghost) + "\n")
    api = derive(page)
    assert api["request_fields"] == ["model", "questions", "state"]
    assert api["required_fields"] == ["model", "questions", "state"]


def test_commented_discriminator_does_not_invalidate_current_question_types():
    page = REFERENCE.replace(
        "## Question types",
        '## Question types\n<!-- <ParamField body="type" type="string" /> -->',
    )
    assert derive(page)["question_types"] == ["choice", "noul", "score"]


def test_commented_endpoint_does_not_override_active_http_declaration():
    page = REFERENCE.replace(
        "## Evaluation endpoint",
        "## Evaluation endpoint\n<!--\nPOST https://retired.example/api\n-->",
    )
    assert derive(page)["endpoint"] == derive()["endpoint"]


def test_unclosed_comment_cannot_verify_inactive_reference_sections():
    page = REFERENCE.replace("## Request body", "<!--\n## Request body")
    api = derive(page)
    assert api["request_fields"] is None
    assert api["question_types"] is None
    assert api["response_shape"] is None
    assert api["endpoint"] == derive()["endpoint"]


def test_complete_reference_quoted_as_code_is_not_current_api_evidence():
    api = derive("````markdown\n" + REFERENCE + "\n````")
    assert all(prop["status"] == "unknown" for prop in api["properties"].values())


@pytest.mark.parametrize(
    "recovered_text",
    [
        REFERENCE.replace("/v1/systemone", "/v2/systemone"),
        REFERENCE.replace('body="model" type="string" required', 'body="model" type="string"'),
    ],
)
def test_recovery_compares_with_last_verified_facts_across_unknown_gap(recovered_text):
    original = derive()
    unavailable = derive(None, original)
    recovered = derive(recovered_text, unavailable)
    events = semantic_events({"api": unavailable}, {"api": recovered}, "2026-10-18")
    assert len(events) == 1
    assert events[0]["change"] == "modified"
    assert any(
        s["role"] == "historical" and s["sha256"] == original["provenance"][0]["sha256"]
        for s in events[0]["sources"]
    )
    assert (
        semantic_events({"api": recovered}, {"api": derive(recovered_text, recovered)}, "later")
        == []
    )


def test_ambiguous_lazy_quote_continuation_cannot_verify_active_parameters():
    page = REFERENCE.replace(
        "## Request body",
        '## Request body\n> <ParamField body="ghost" type="string" required />',
    )
    api = derive(page)
    assert api["request_fields"] is None
    assert api["model_required"] is None


@pytest.mark.parametrize("depth", [40, 80])
def test_excessive_markdown_nesting_cannot_leak_unparsed_example_fields(depth):
    lines = ["  " * level + "- nested" for level in range(depth)]
    prefix = "  " * depth
    lines += [
        prefix + "~~~mdx",
        prefix + '<ParamField body="ghost" type="string" required />',
        prefix + "~~~",
    ]
    page = REFERENCE.replace("## Request body", "## Request body\n" + "\n".join(lines) + "\n\n")
    api = derive(page)
    assert all(prop["status"] == "unknown" for prop in api["properties"].values())


def test_supported_nested_fence_preserves_only_active_contract_fields():
    depth = 10
    lines = ["  " * level + "- nested" for level in range(depth)]
    prefix = "  " * depth
    lines += [
        prefix + "~~~mdx",
        prefix + '<ParamField body="ghost" type="string" required />',
        prefix + "~~~",
    ]
    page = REFERENCE.replace("## Request body", "## Request body\n" + "\n".join(lines) + "\n\n")
    assert derive(page)["request_fields"] == ["model", "questions", "state"]


@pytest.mark.parametrize(
    "example",
    [
        "```html\n<code>\n```\n\n",
        "~~~html\n<pre>\n~~~\n\n",
        "    <script>\n\n",
        "```markdown\n<!--\n```\n\n",
        "`<code>`\n\n",
    ],
)
def test_unmatched_example_html_cannot_consume_later_active_contract(example):
    page = REFERENCE.replace("## Request body", "## Request body\n" + example)
    api = derive(page)
    assert api["request_fields"] == ["model", "questions", "state"]
    assert api["model_required"] is True
    assert api["question_types"] == ["choice", "noul", "score"]


@pytest.mark.parametrize("container", ["pre", "code", "script", "style", "blockquote"])
def test_inactive_endpoint_cannot_override_current_http_declaration(container):
    page = REFERENCE.replace(
        "## Evaluation endpoint",
        f"## Evaluation endpoint\n<{container}>\nPOST https://obsolete.example/v0\n</{container}>",
    )
    assert derive(page)["endpoint"] == "POST https://api.typesafe.ai/v1/systemone"
    inactive = REFERENCE.replace(
        "```http\nPOST https://api.typesafe.ai/v1/systemone\n```",
        f"<{container}>\nPOST https://obsolete.example/v0\n</{container}>",
    )
    assert derive(inactive)["properties"]["endpoint"]["status"] == "unknown"


def test_unclosed_http_fence_does_not_verify_partial_endpoint_contract():
    page = REFERENCE.replace(
        "```http\nPOST https://api.typesafe.ai/v1/systemone\n```",
        "```http\nPOST https://api.typesafe.ai/v1/systemone",
    )
    assert derive(page)["properties"]["endpoint"]["status"] == "unknown"


def test_canonical_http_fence_metadata_and_headers_preserve_endpoint_evidence():
    page = REFERENCE.replace(
        "```http\nPOST https://api.typesafe.ai/v1/systemone\n```",
        "```http theme={null}\nPOST https://api.typesafe.ai/v1/systemone\n"
        "Authorization: Bearer <API_KEY>\nContent-Type: application/json\n```",
    )
    claim = derive(page)
    assert claim["endpoint"] == "POST https://api.typesafe.ai/v1/systemone"
    assert claim["properties"]["endpoint"]["status"] == "verified"


@pytest.mark.parametrize("slashes", [1, 2, 3, 4])
def test_component_backslash_escapes_follow_commonmark_parity(slashes):
    tag = '<ParamField body="ghost" type="string" required />'
    page = REFERENCE.replace("## Request body", "## Request body\n" + "\\" * slashes + tag + "\n")
    fields = derive(page)["request_fields"]
    assert fields == (
        ["ghost", "model", "questions", "state"]
        if slashes % 2 == 0
        else ["model", "questions", "state"]
    )


@pytest.mark.parametrize("balanced", [False, True])
def test_expandable_delimiters_in_other_element_attributes_do_not_hide_fields(balanced):
    start = REFERENCE.index('<ParamField body="model"')
    end = REFERENCE.index("</ParamField>", start) + len("</ParamField>")
    declaration = REFERENCE[start:end]
    metadata = '<span title="<Expandable>">Metadata only</span>\n'
    if balanced:
        metadata += declaration + '\n<span title="</Expandable>">Metadata only</span>'
    else:
        metadata += declaration
    api = derive(REFERENCE.replace(declaration, metadata))
    assert api["request_fields"] == ["model", "questions", "state"]
    assert api["required_fields"] == ["model", "questions", "state"]
    assert api["model_required"] is True


def test_element_attributes_cannot_establish_or_conflict_with_active_endpoint():
    metadata = '<span title="\nPOST https://obsolete.example/v0\n">Endpoint tooltip</span>'
    canonical = "```http\nPOST https://api.typesafe.ai/v1/systemone\n```"
    only_metadata = derive(REFERENCE.replace(canonical, metadata))
    assert only_metadata["properties"]["endpoint"]["status"] == "unknown"
    assert only_metadata["model_required"] is True
    with_real = derive(
        REFERENCE.replace("## Evaluation endpoint", "## Evaluation endpoint\n" + metadata)
    )
    assert with_real["endpoint"] == "POST https://api.typesafe.ai/v1/systemone"


@pytest.mark.parametrize(
    "opening,closing",
    [
        ("<blockquote>", "</blockquote>"),
        ("<code>", "</code>"),
        ("<pre>", "</pre>"),
        ("<script>", "</script>"),
        ("<style>", "</style>"),
        ("<!--", "-->"),
    ],
)
def test_inactive_container_literals_in_attributes_cannot_remove_real_parameters(opening, closing):
    start = REFERENCE.index('<ParamField body="model"')
    end = REFERENCE.index("</ParamField>", start) + len("</ParamField>")
    declaration = REFERENCE[start:end]
    wrapped = (
        f"<span title='{opening}'>Metadata</span>\n"
        + declaration
        + f"\n<span title='{closing}'>Metadata</span>"
    )
    api = derive(REFERENCE.replace(declaration, wrapped))
    assert api["request_fields"] == ["model", "questions", "state"]
    assert api["required_fields"] == ["model", "questions", "state"]
    assert api["model_required"] is True


def test_request_heading_inside_generic_attributes_is_not_authoritative():
    metadata = '<span title="\n## Request body\n">Metadata only</span>'
    api = derive(REFERENCE.replace("## Request body", metadata))
    assert api["request_fields"] is None
    assert api["required_fields"] is None
    assert api["model_required"] is None
    assert api["endpoint"] == "POST https://api.typesafe.ai/v1/systemone"
    assert api["question_types"] == ["choice", "noul", "score"]


def test_metadata_heading_does_not_conflict_with_real_request_section():
    metadata = '<span title="\n## Request body\n">Metadata only</span>'
    api = derive(REFERENCE.replace("## Request body", metadata + "\n\n## Request body"))
    assert api["request_fields"] == ["model", "questions", "state"]
    assert api["model_required"] is True


@pytest.mark.parametrize(
    "container",
    ["noscript", "textarea", "xmp", "iframe", "noembed", "noframes", "title", "plaintext"],
)
def test_raw_text_and_fallback_containers_cannot_define_contract_fields(container):
    ghost = '<ParamField body="ghost" type="string" required />'
    page = REFERENCE.replace(
        "## Request body", f"## Request body\n<{container}>{ghost}</{container}>\n"
    )
    expected = None if container == "plaintext" else ["model", "questions", "state"]
    assert derive(page)["request_fields"] == expected


# A trimmed OpenAPI reference page in the Mintlify layout of docs.typesafe.ai/api/system-one.
# The SystemOneResponse.answers schema is the exact reviewed official declaration.
OPENAPI_PAGE = """# System One

> Answer one or more questions about the content supplied in `state`.

## OpenAPI

````yaml https://api.typesafe.ai/openapi.json post /v1/systemone
openapi: 3.1.0
info:
  title: TypeSafe
  version: 0.2.0
servers:
  - url: https://api.typesafe.ai
security: []
paths:
  /v1/systemone:
    post:
      summary: System One
      operationId: systemone_v1_systemone_post
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SystemOneRequest'
            examples:
              noul:
                value:
                  model: jev-latest
                  temperature: 0
        required: true
      responses:
        '200':
          description: Successful Response
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/SystemOneResponse'
components:
  schemas:
    SystemOneRequest:
      properties:
        model:
          type: string
          title: Model
          examples:
            - jev-latest
        state:
          title: State
        questions:
          additionalProperties:
            $ref: '#/components/schemas/Question'
          type: object
        assets:
          type: object
      type: object
      required:
        - model
        - state
        - questions
      title: SystemOneRequest
    SystemOneResponse:
      properties:
        model:
          type: string
        answers:
          additionalProperties:
            $ref: '#/components/schemas/Answer'
          type: object
          minProperties: 1
          title: Answers
          description: >-
            Answers keyed by the question names supplied in the request. Each
            answer's type matches its question's type.
          examples:
            - billing:
                noul: 0.98
                type: noul
      type: object
      required:
        - model
        - answers
        - usage
      title: SystemOneResponse
    Question:
      oneOf:
        - $ref: '#/components/schemas/NoulQuestion'
        - $ref: '#/components/schemas/ChoiceQuestion'
      discriminator:
        propertyName: type
        mapping:
          noul: '#/components/schemas/NoulQuestion'
          choice: '#/components/schemas/ChoiceQuestion'
    NoulQuestion:
      properties:
        type:
          type: string
          const: noul
      type: object
      required:
        - type
    ChoiceQuestion:
      properties:
        type:
          type: string
          const: choice
      type: object
      required:
        - type
````
"""
OPENAPI_SID = "docs:api/system-one"


def openapi_api(page=OPENAPI_PAGE, previous=None):
    from jev_docs.api import extract_api

    artifact = Artifact(
        OPENAPI_SID, "documentation", "https://docs.typesafe.ai/api/system-one.md", page.encode()
    )
    return extract_api({OPENAPI_SID: page}, {OPENAPI_SID: artifact}, previous)


def test_moved_openapi_reference_restores_evidence_backed_claims():
    api = openapi_api()
    assert {name: api[name] for name in api["properties"]} == {
        "endpoint": "POST https://api.typesafe.ai/v1/systemone",
        "request_fields": ["assets", "model", "questions", "state"],
        "required_fields": ["model", "questions", "state"],
        "model_required": True,
        # Examples ("jev-latest") never establish a default for a required field.
        "model_default": None,
        "question_types": ["choice", "noul"],
        "response_shape": "answers map keyed by question id",
    }
    assert api["properties"]["model_default"]["status"] == "unknown"
    assert api["provenance"] == [
        {
            "source_id": OPENAPI_SID,
            "url": "https://docs.typesafe.ai/api/system-one.md",
            "sha256": hashlib.sha256(OPENAPI_PAGE.encode()).hexdigest(),
        }
    ]
    for name, fact in api["properties"].items():
        if name == "model_default":
            continue
        assert fact["status"] == "verified" and fact["evidence"], name
        assert all(
            e["excerpt"] in OPENAPI_PAGE and e["source_id"] == OPENAPI_SID for e in fact["evidence"]
        )
    # Example-only fields ("temperature") are not request fields.
    assert "temperature" not in api["request_fields"]
    assert not any("is missing" in warning for warning in api["warnings"])
    assert openapi_api() == api


def _replace(old, new):
    assert old in OPENAPI_PAGE
    return OPENAPI_PAGE.replace(old, new, 1)


@pytest.mark.parametrize(
    "page,unknown",
    [
        # Ambiguous or unsafe documents establish nothing.
        (_replace("servers:\n", "servers: &shared\n"), "all"),
        (_replace("      title: SystemOneRequest\n", "      title: X\n      type: array\n"), "all"),
        (OPENAPI_PAGE + OPENAPI_PAGE.split("## OpenAPI")[1], "all"),
        (_replace("post /v1/systemone", "get /v1/models"), "all"),
        (
            _replace(
                "components:\n", "  /v1/other:\n    get:\n      summary: Other\ncomponents:\n"
            ),
            "all",
        ),
        (_replace("- url: https://api.typesafe.ai", "- url: http://api.typesafe.ai"), "endpoint"),
        # A discriminator that disagrees with its schemas is not a question type list.
        (_replace("const: choice", "const: score"), "question_types"),
        # The answers-correlation interpretation is gated by its reviewed declaration.
        (_replace("Answers keyed by the question names", "Answers listed by position"), "response"),
        (_replace("        - answers\n", ""), "response"),
    ],
    ids=[
        "yaml-anchor",
        "duplicate-key",
        "two-specs",
        "other-operation",
        "undeclared-extra-path",
        "insecure-server",
        "discriminator-mismatch",
        "unreviewed-answers",
        "answers-optional",
    ],
)
def test_ambiguous_openapi_reference_stays_unknown(page, unknown):
    api = openapi_api(page)
    statuses = {name: fact["status"] for name, fact in api["properties"].items()}
    if unknown == "all":
        assert set(statuses.values()) == {"unknown"}
    else:
        name = "response_shape" if unknown == "response" else unknown
        assert statuses.pop(name) == "unknown" and api[name] is None
        statuses.pop("model_default")
        assert set(statuses.values()) == {"verified"}


def test_openapi_model_default_requires_an_explicitly_optional_field():
    declared = _replace(
        "          title: Model\n", "          title: Model\n          default: jev-latest\n"
    )
    # Required and default at once is contradictory, not permission to omit the model.
    contradictory = openapi_api(declared)
    assert contradictory["model_required"] is True and contradictory["model_default"] is None
    assert contradictory["properties"]["model_default"]["status"] == "unknown"

    assert "        - model\n        - state\n" in declared
    optional = openapi_api(
        declared.replace("        - model\n        - state\n", "        - state\n", 1)
    )
    assert optional["model_required"] is False and optional["model_default"] == "jev-latest"
    assert optional["required_fields"] == ["questions", "state"]
    evidence = [row["excerpt"] for row in optional["properties"]["model_default"]["evidence"]]
    assert evidence == ["model:", "default: jev-latest"]


def test_openapi_restoration_is_a_dated_contract_change_not_history(tmp_path):
    from jev_docs.api import extract_api

    legacy = {"docs:api": REFERENCE + "## Response body\n" + RESPONSE}
    old = extract_api(legacy, {}, None)  # Unavailable legacy reference, then the move.
    old["properties"]["request_fields"]["last_known"] = {
        "status": "verified",
        "value": ["model", "questions", "state"],
        "evidence": [],
    }
    new = openapi_api(previous=old)
    [event] = semantic_events({"api": old}, {"api": new}, "2026-11-17T00:00:00Z")
    assert event["change"] == "modified"
    assert "exact upstream change time is unknown" in event["summary"]
    assert {source["source_id"] for source in event["sources"]} >= {OPENAPI_SID}

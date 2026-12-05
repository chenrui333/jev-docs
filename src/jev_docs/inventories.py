"""Conservative inventories extracted from official documentation structure."""

import copy
import hashlib
import re
from urllib.parse import urlsplit

from jev_docs.text import clean_text


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def provenance(artifact, section=None):
    return [
        {
            "source_id": artifact.source_id,
            "url": artifact.url + (f"#{section}" if section else ""),
            "sha256": artifact.sha256,
        }
    ]


# Independently authored interpretations of reviewed, model-specific evidence.
# Exact section hashes prevent a familiar heading from endorsing changed prose.
_LIMITATION_INTERPRETATIONS = {
    "adversarial-content": (
        "55575a729128f6bbe95d0838d34ea232cc90955469a11aba1e77d3d1eb599559",
        "Untrusted state may influence decisions; specify adversarial cases in criteria and test the integration.",
    ),
    "choice-option-order": (
        "34dc9e81163307bf55f1bebcbf9bcda15c751dbf990b06674644eba6ecac2967",
        "Choice results may depend on option position. Check decisions after permuting candidates.",
    ),
    "common-sense-structural-invariants": (
        "f5d18200f162450a87dba7a85f0d0a0b8c3fd94d665e008ff917cc8b3d62ea8f",
        "Similar wording does not guarantee algebraic relationships across questions. Calibrate Choice and Noul decisions separately.",
    ),
    "contradictory-instructions-and-criteria": (
        "7f5456c18c04af6e6c4f5bd2364cecf33670e07694c4f7331ea96f79bf84b9a1",
        "Conflicting instructions and criteria can impair decisions; make their requirements agree.",
    ),
    "counting": (
        "88eeb3d33ed56e2abd0b5535bc06f64ddbb5a964815b9d81db81dc495b68e32e",
        "Do not delegate tallying to this model. Classify individual candidates if needed, then aggregate programmatically.",
    ),
    "date-and-time-comparison": (
        "6b530f8d3222d718ed74cbc5eec8cc1272166d17758743abdabc02d0d7e7b7f4",
        "Date text is not reliably ordered by the model. Separate semantic extraction from programmatic date calculations.",
    ),
    "generation": (
        "909fe1da53fa433f3dd367dcab2d5b5119e6b7865ce6095a0086a81cffa72c31",
        "Free-text production is outside this model's training. For bounded extraction, obtain candidates elsewhere and use Choice to select.",
    ),
    "indirection": (
        "c55e59fc8850bd46b652d644b75775216b182c700124475cd125c4640dbedaa4",
        "Nested reasoning and double negation reduce reliability. Ask directly about explicitly named state fields.",
    ),
    "large-state-full-of-irrelevant-detail": (
        "2c143c92dc1d093ab96ead10fae277fa744e9e32674381cdfaea750b9b35125b",
        "Irrelevant input can reduce accuracy and obscure error causes. Select relevant fields before evaluation.",
    ),
    "literal-reading": (
        "77fc11629b076dfbd74ab69cbde6bb42a75c60ef250beb0888ec51bf50d8930d",
        "Implicit intent may not be followed. Specify exact conditions and boundary cases, splitting ambiguous decisions when needed.",
    ),
    "math-and-numbers": (
        "8ece3ff21025bd592c76709de12f7015f5ab7acdd343131167c5a7adfc0d96d8",
        "Reserve the model for semantic judgments; implement numerical operations programmatically.",
    ),
    "math-using-score": (
        "afc388f9a43dd79780da058f7389457d593ad6637370c04250dcba3c76e3d52f",
        "A score is not an exact numerical measurement interpolated between criterion levels.",
    ),
    "numeric-representations": (
        "722c47f75f08f4f40eec13a4fe5266cba6d8568beb657a13109a40c888024ead",
        "Encoded numeric values are weaker inputs than semantic labels. Perform conversions outside the model before asking for judgment.",
    ),
}


# Complete whitespace-normalized Markdown, including examples and callouts.
# The absent historical structural-invariants section has no complete hash.
_COMPLETE_LIMITATION_HASHES = {
    "literal-reading": "34c20247a2d76c3fe321cafd64e31e025ef49a81fdc8bd479aaf87561698c9e0",
    "math-and-numbers": "8ece3ff21025bd592c76709de12f7015f5ab7acdd343131167c5a7adfc0d96d8",
    "counting": "25a01c5272ca4c04fb29a5f8bc4c7c2b27d0205f9adfb0a1c8f0d57dfa68af08",
    "numeric-representations": "8423237188c11f5a0f798ad63c42d48906397f53adc33fbb28b57a9a3734ae5e",
    "math-using-score": "73f8cf27d8f911922e4d65ef7017e1dc00ce3ef93eb9130747b02816576ef28b",
    "date-and-time-comparison": "7d78de7d897c99207632269abfbc8f3c40e34b31a33bb9a1d2e5d2ff4ceba464",
    "indirection": "c554fabdedd5a52e327ef2a151181bdf9f1683a6723d734255b74c89f5c2e698",
    "large-state-full-of-irrelevant-detail": "c7663e838ae089d77db44b32e7a13f51ee59df8be4d7459cb6caf39efcef6e14",
    "adversarial-content": "438b17d8cf4be2e8fbe8cb37783ae3ef66f36781d2b2a3528a72c6b51ff07aed",
    "contradictory-instructions-and-criteria": "0dad9206f001fead3e7112d36b233bf71013d058189558298db66eaf3477ceba",
    "choice-option-order": "776665b432a8c0a46235b7dc948552b5aaae29c9398fab73931837f0c153db61",
    "generation": "d5c645ff98bc6f5a6d6cf6f5be94d5ac05320667611d07ee6a4f4075cdd98a1e",
}


# Reviewed sections of the limitations page that states no model version, keyed by
# the complete whitespace-normalized section hash. Authored separately from the
# jev-1.13 table: an interpretation is never inherited across scopes.
_UNVERSIONED_LIMITATION_INTERPRETATIONS = {
    "literal-reading": (
        "58d093162cea4926cd7b50d159817ca98bdc2f5de60bd774930806cc7a2e091a",
        "Questions are answered as written, not as intended. State the exact condition, put boundary cases in the criteria, and split unavoidable interpretation into literal questions combined in code.",
    ),
    "math-and-numbers": (
        "8ece3ff21025bd592c76709de12f7015f5ab7acdd343131167c5a7adfc0d96d8",
        "Reserve the model for semantic judgments; implement numerical operations programmatically.",
    ),
    "counting": (
        "10658440d8947519ab2e53bfda7a09f8d6438756f57638b537a7538ab7a6aeb9",
        "Counting is unreliable and degrades as the counted thing grows. Count in code, or ask one question per candidate and total the answers in code.",
    ),
    "numeric-representations": (
        "e3e2d90b6ff1614f04ba9ce90c9357b7ffbaefe3f92474a70a272d345fda31b0",
        "Numeric encodings such as hex colours or low-level code are weaker inputs than semantic names. Convert in code and pass a computed value or a named bucket.",
    ),
    "math-using-score": (
        "2b3f61226e7a484974ca1f502da902da8c22564cafc797f456b80454675dbdd5",
        "A Score can be compared with a threshold, but its levels are not numerically calibrated enough to interpolate an exact magnitude between them.",
    ),
    "date-and-time-comparison": (
        "9d8d5aa0b9ef46c67d84d60cb5d361290e2d4ecb620727b87d8920892c1549bb",
        "Dates are read as text, not as ordered quantities. Have the model extract date parts as bounded choices, then do ordering, durations and windows in code.",
    ),
    "indirection": (
        "c554fabdedd5a52e327ef2a151181bdf9f1683a6723d734255b74c89f5c2e698",
        "Nested reasoning and double negation reduce reliability. Ask directly about explicitly named state fields.",
    ),
    "large-state-full-of-irrelevant-detail": (
        "8aa18ed5c9e582bbe3c96dcfa55f59fdfdae74b15697c3958f8f31a874117312",
        "Accuracy falls as unrelated content grows, and wrong answers become harder to trace. Retrieve and filter in code first, or filter for relevance with a Noul.",
    ),
    "adversarial-content": (
        "da3af71e6f9e25752945dcc8bda6a6af1c5ec615807ed962b3e24995d8dbfd43",
        "State is not treated as hostile, so injected instructions or self-serving text can move an answer. Be explicit in the criteria and test the integration before wide deployment.",
    ),
    "contradictory-instructions-and-criteria": (
        "a00dd83ac4f0c83ff8ee7a8c86794e6bceedd624a5b261495f67a1ad554b08db",
        "If instructions and criteria ask for different things, Jev may misread the question. Treat the criteria as an extension of the instruction and keep both aligned and plainly worded.",
    ),
    "choice-option-order": (
        "dbcf6117f0673f21c5c2c032aa0b8fba12679dc435879721eee9725ebe6d9265",
        "Option order can affect a Choice, with a lean toward the first option. Reorder the options and check that the answer stays the same.",
    ),
    "generation": (
        "23f752251c26214e234518b13c5422d3357074b2b12a816891e501a6ae6b0775",
        "Jev is not trained to generate text. For bounded extraction, produce candidates with code or a generative model and let a Choice pick among them.",
    ),
}


def _limitation_summary(model, section, section_hash, complete_hash=None):
    reviewed = _LIMITATION_INTERPRETATIONS.get(section)
    matches = (
        _COMPLETE_LIMITATION_HASHES.get(section) == complete_hash
        if complete_hash is not None
        else reviewed and reviewed[0] == section_hash
    )
    if model == "jev-1.13" and reviewed and matches:
        return reviewed[1], "repository-interpretation"
    unversioned = _UNVERSIONED_LIMITATION_INTERPRETATIONS.get(section)
    if model == "unversioned" and unversioned and unversioned[0] == complete_hash:
        return unversioned[1], "repository-interpretation"
    return (
        "Unknown: this section has no reviewed repository interpretation. Consult the official evidence.",
        "unknown",
    )


# The limitations page stopped naming a model version. Its sections are tracked
# under this explicit scope; no version is inferred from examples or aliases.
UNVERSIONED_LIMITATIONS_SOURCE = "docs:model-jaggedness"
UNVERSIONED_MODEL = "unversioned"


def model_limitations(contents, artifacts, previous):
    items = {}
    for sid, content in sorted(contents.items()):
        unversioned = sid == UNVERSIONED_LIMITATIONS_SOURCE
        if not unversioned and not sid.startswith("docs:model-jaggedness/"):
            continue
        applies = re.search(r"Applies to\s+`(jev-[\d.]+)`", content)
        reviewed = re.search(r"Last reviewed (\d{4}-\d{2}-\d{2})", content)
        if unversioned:
            # A version this page states still scopes its sections.
            model = applies[1] if applies else UNVERSIONED_MODEL
        elif not applies or not reviewed or sid.rsplit("/", 1)[1] != applies[1]:
            raise RuntimeError(f"unrecognized model applicability: {sid}")
        else:
            model = applies[1]
        headings = list(re.finditer(r"^(#{2,3}) (.+)$", content, re.M))
        count = 0
        for i, heading in enumerate(headings):
            title = heading[2].strip()
            if title == "The failure modes in detail":
                continue
            section = slug(title)
            body = content[
                heading.end() : headings[i + 1].start() if i + 1 < len(headings) else len(content)
            ]
            complete_hash = hashlib.sha256(re.sub(r"\s+", " ", body).strip().encode()).hexdigest()
            body = re.split(r"```|<Info>|<Tip>", body)[0].strip()
            if not clean_text(body).strip():
                raise RuntimeError(f"empty limitation section: {sid}#{section}")
            section_hash = hashlib.sha256(
                re.sub(r"\s+", " ", clean_text(body)).strip().encode()
            ).hexdigest()
            summary, summary_kind = _limitation_summary(model, section, section_hash, complete_hash)
            ident = f"{model}:{section}"
            items[ident] = {
                "id": ident,
                "model": model,
                "section": section,
                "title": title,
                "last_reviewed": reviewed[1] if reviewed else None,
                "status": "documented",
                "summary": summary,
                "summary_kind": summary_kind,
                "section_text_sha256": section_hash,
                "complete_section_sha256": complete_hash,
                "mitigation": None,
                "provenance": provenance(artifacts[sid], section),
            }
            count += 1
        # The unversioned page may be only an index of versioned pages.
        if not count and not unversioned:
            raise RuntimeError(f"empty limitations page: {sid}")
    # Absence is not evidence that a model weakness is fixed. Retain prior evidence.
    for old in (previous or {}).get("items", []):
        if old["id"] not in items:
            retained = copy.deepcopy(old)
            retained["status"] = "unknown"
            retained["summary"], retained["summary_kind"] = _limitation_summary(
                old["model"],
                old["section"],
                old.get("section_text_sha256"),
                old.get("complete_section_sha256"),
            )
            retained["mitigation"] = None
            items[old["id"]] = retained
    return {
        "schema_version": 1,
        "scope": "Upstream-documented limitations, scoped to the model version their page states, or `unversioned` when it states none; absence does not establish a fix.",
        "items": [items[key] for key in sorted(items)],
    }


def cookbooks(contents, artifacts, discovered, previous):
    sid = "docs:cookbooks"
    indexed = {}
    if sid in contents:
        category = None
        for line in contents[sid].splitlines():
            if line.startswith("## "):
                category = slug(line[3:].strip())
            if not line.lstrip().startswith("| ["):
                continue
            cells = [part.strip() for part in line.strip().strip("|").split("|")]
            match = re.fullmatch(r"\[([^]]+)\]\(([^)]+)\)", cells[0])
            if (
                len(cells) != 3
                or not match
                or not category
                or cells[2] not in {"Beginner", "Intermediate", "Advanced"}
            ):
                raise RuntimeError("unrecognized cookbook index row")
            url = match[2]
            if url.startswith("/"):
                url = "https://docs.typesafe.ai" + url
            parts = urlsplit(url)
            if parts.netloc != "docs.typesafe.ai" or not parts.path.startswith("/cookbooks/"):
                raise RuntimeError("noncanonical cookbook index link")
            ident = parts.path.removesuffix(".md").lstrip("/")
            if ident in indexed:
                raise RuntimeError("duplicate cookbook index entry")
            indexed[ident] = {
                "id": ident,
                "title": match[1],
                "category": category,
                "level": cells[2],
                "url": "https://docs.typesafe.ai/" + ident,
                "summary": clean_text(cells[1]),
                "indexed": True,
                "provenance": provenance(artifacts[sid]),
            }
        if not indexed:
            raise RuntimeError("empty or malformed cookbook index")
    elif previous and previous.get("items"):
        raise RuntimeError("cookbook index disappeared; inventory not promoted")
    for url, title, description in discovered:
        ident = urlsplit(url).path.removesuffix(".md").lstrip("/")
        if not ident.startswith("cookbooks/"):
            continue
        item = indexed.setdefault(
            ident,
            {
                "id": ident,
                "title": title,
                "category": None,
                "level": None,
                "url": "https://docs.typesafe.ai/" + ident,
                "summary": description,
                "indexed": False,
                "provenance": [],
            },
        )
        item["discovered"] = True
        item["provenance"] += provenance(artifacts["docs:" + ident])
    for item in indexed.values():
        item.setdefault("discovered", False)
    return {
        "schema_version": 1,
        "scope": "Official cookbook navigation; index membership and canonical discovery are independent. Descriptions are upstream claims, not independently verified benchmarks.",
        "items": [indexed[key] for key in sorted(indexed)],
    }


def render_limitations(state, *, recorded=False):
    """Render current authored interpretations, or those recorded with the state.

    Recomputing from the authored tables keeps a generated summary from being
    supplied by data. `recorded` reproduces a tree written under an earlier table,
    so trusted preflight can recognize it before synchronization regenerates it.
    """
    lines = [
        "# Model-specific Jev limitations",
        "",
        state["scope"],
        "",
        "Generated from [structured state](state/model-limitations.json). These describe the named version, not all present or future Jev models.",
        "",
    ]
    for item in state["items"]:
        # Preserve the historical rendering format until synchronization upgrades
        # this item with the additive interpretation marker.
        legacy = "summary_kind" not in item
        if recorded and not legacy:
            summary, summary_kind = item["summary"], item["summary_kind"]
        else:
            summary, summary_kind = _limitation_summary(
                item["model"],
                item["section"],
                item.get("section_text_sha256"),
                item.get("complete_section_sha256"),
            )
        lines += [
            f"## {item['model']} / {item['title']}",
            "",
            f"Status: `{item['status']}`. Upstream last reviewed: {item['last_reviewed'] or 'not stated'}.",
            "",
            item["summary"] if legacy else f"Repository interpretation ({summary_kind}): {summary}",
            "",
        ]
        if legacy and item["mitigation"]:
            lines += ["Upstream mitigation: " + item["mitigation"], ""]
        lines += [f"[Official evidence]({item['provenance'][0]['url']})", ""]
    return "\n".join(lines)

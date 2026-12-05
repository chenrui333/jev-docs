"""Authored reviews of complete official practice contexts, not extracted polarity.

Only hashes, source identities and per-recommendation review verdicts are stored.
Changed contexts remain unreviewed until an evidence-backed code review updates this data.
"""

import hashlib
import re

PRACTICE_EVIDENCE_POLICY = "reviewed-contexts-v1"


def practice_context(content: str) -> tuple[str, str]:
    """Preserve complete source structure, normalizing only documented whitespace forms."""
    content = content.replace("\r\n", "\n").replace("\r", "\n")
    context = "\n".join(line.rstrip() for line in content.split("\n")).strip("\n")
    context = re.sub(r"\n{3,}", "\n\n", context)
    return context, hashlib.sha256(context.encode()).hexdigest()


def _practice_review_verdict(review, rule_id, raw_sha256, source_url):
    """Authorize only the exact reviewed source identity and bytes."""
    if review.get("source_sha256") != raw_sha256 or review.get("source_url") != source_url:
        return "unreviewed"
    return review.get("verdicts", {}).get(rule_id, "unreviewed")


def _historical_practice_sources(previous, current_evidence):
    """Retain distinct prior citations, excluding current ones despite policy metadata."""

    def identity(source):
        return tuple(source.get(key) for key in ("source_id", "url", "sha256", "excerpt"))

    current = {identity(source) for source in current_evidence}
    historical, seen = [], set()
    for source in [
        *(previous or {}).get("historical_sources", []),
        *(previous or {}).get("sources", []),
    ]:
        key = identity(source)
        if key not in current and key not in seen:
            historical.append(source)
            seen.add(key)
    return historical


# Manually reviewed complete source snapshots, including metadata, quotes and code.
# "non_conflicting" is not recommendation evidence; it records a reviewed source
# that does not oppose the recommendation. No rule/source pair is approved by default.
REVIEWED_PRACTICE_CONTEXTS = {
    "docs:concepts/how-to-build-with-system-one": {
        "a32b12f4f826676ba3eeeca4579f9e7b2e6348af61de2b075629137eee967f74": {
            "source_sha256": "959269398d5306e69fd98271a5370a090b255b38127f597e9405a341997a6342",
            "source_url": "https://docs.typesafe.ai/concepts/how-to-build-with-system-one.md",
            "verdicts": {
                "deterministic-before-jev": "supported",
                "narrow-coherent-questions": "supported",
                "state-only-relevant-context": "supported",
            },
        },
        "d7d46c748922c06da57817c4595385cba59b1db5d32829a019d7d35bebae688e": {
            "source_sha256": "9f5a20ac39383695d554bf812b365ed4b70622b8e5ac10484dce290469c68972",
            "source_url": "https://docs.typesafe.ai/concepts/how-to-build-with-system-one.md",
            "verdicts": {
                "deterministic-before-jev": "non_conflicting",
                "diagnose-failure-layers": "non_conflicting",
                "narrow-coherent-questions": "supported",
            },
        },
    },
    "docs:concepts/state": {
        "786ec12c064651ac281697ab8e33ca72d6f6abaeed0f952708877417d1d8eb5c": {
            "source_sha256": "cd53b693dd68bc3c1f487e9ca3781e32b4e7c184e14bc83272401cddaed4c9cb",
            "source_url": "https://docs.typesafe.ai/concepts/state.md",
            "verdicts": {
                "observed-state-distinct-from-inference": "non_conflicting",
            },
        },
        "f576c027f197ed15c53dd7801deb40aa7b4092061ac3894d57c447ac4faa282e": {
            "source_sha256": "0058f0fc9c583183912061fc57b583ec51a5fc354e0163d01b276d488e98a8d9",
            "source_url": "https://docs.typesafe.ai/concepts/state.md",
            "verdicts": {
                "batch-independent-questions": "non_conflicting",
                "observed-state-distinct-from-inference": "non_conflicting",
            },
        },
    },
    "docs:concepts/system-one": {
        "ebc8d887c556ef62f6ca4afe5fbf5614f6e2bd3f7f2f5f18a4028d69391509bc": {
            "source_sha256": "cae38c81a084ac697c07e07f420585de312b3c8b6408cdcac9648ffa56f50681",
            "source_url": "https://docs.typesafe.ai/concepts/system-one.md",
            "verdicts": {
                "typed-output-is-not-truth": "supported",
            },
        },
        "bf3b386a9b6046aa5afb3c21507673eafe400cf0f9754c72bb631e832648c51c": {
            "source_sha256": "f3ef88c39b3e6a52db708bef199a8d72be5d4f1ae3b58e256d1fae141f1836c2",
            "source_url": "https://docs.typesafe.ai/concepts/system-one.md",
            "verdicts": {"typed-output-is-not-truth": "non_conflicting"},
        },
    },
    "docs:confidence": {
        "134c9cb0b7fda3b43487784a85bef9ed0a1c887cede19050ae9ff0f1c2ef66a5": {
            "source_sha256": "ec579d5a7d573be9c292155204388f3ac3553d80f8dccd0b8a0ab5aef58a9065",
            "source_url": "https://docs.typesafe.ai/confidence.md",
            "verdicts": {
                "choice-confidence-concentration": "supported",
                "confidence-is-not-permission": "supported",
                "domain-calibrated-thresholds": "supported",
                "threshold-probability-not-confidence": "supported",
            },
        },
        "04d3afbc5bc6d3e581a38fd542a602b2385fa38f6de022c7e59c5e4f76e2ccec": {
            "source_sha256": "5c325ec0c0b69e78129406ca7c5d3aef113bce365abd34985b8674cd278c81be",
            "source_url": "https://docs.typesafe.ai/confidence.md",
            "verdicts": {
                "choice-confidence-concentration": "non_conflicting",
                "confidence-is-not-permission": "supported",
                "domain-calibrated-thresholds": "non_conflicting",
            },
        },
    },
    "docs:introduction/coding-agents": {
        "169f3634a4596e0379336c53000bf917a01363a6bbca7382dc2bb5d3e4c64206": {
            "source_sha256": "3b01cfdbf37fcb288bea2757dcf39581fbc3e03101476d8cb90af06f44f6c3e5",
            "source_url": "https://docs.typesafe.ai/introduction/coding-agents.md",
            "verdicts": {
                "jev-complements-generative-agents": "supported",
                "prefer-typed-decisions-over-prompt-parsing": "supported",
            },
        },
        "84ae8185b6d5087f55ceab82f8dca26f9616b1341214f6c69f78ca24a6e42386": {
            "source_sha256": "72b81af8a34379d9c6d0f632aabc6b69b98dad6a85371ffd088687e844841a80",
            "source_url": "https://docs.typesafe.ai/introduction/coding-agents.md",
            "verdicts": {
                "jev-complements-generative-agents": "supported",
                "prefer-typed-decisions-over-prompt-parsing": "supported",
            },
        },
    },
    "docs:patterns/fan-out": {
        "372c164115f8f9ef148c177b94204e64abda8f4ebfe395baf6eeb1e056ce8139": {
            "source_sha256": "9113aae0c8a1322cc40f279c8ebf5e4f8b11f589b8ab7dcfb8a73ed5341385da",
            "source_url": "https://docs.typesafe.ai/patterns/fan-out.md",
            "verdicts": {
                "batch-independent-questions": "supported",
                "explicit-speculative-premises": "non_conflicting",
            },
        },
        "afa6cfba3f9b1077356c70afb30b0beaf6b95621a58f65a6f96170063eea73f0": {
            "source_sha256": "7a81fc0647792c2e2b13afef2c044e80756de16161cd0840473ee46276a06363",
            "source_url": "https://docs.typesafe.ai/patterns/fan-out.md",
            "verdicts": {
                "batch-independent-questions": "non_conflicting",
                "explicit-speculative-premises": "non_conflicting",
            },
        },
    },
    "docs:primitives/choice": {
        "80624304a97bdac2632ad892cf1db58c0ab47aaaaf0928cb55f271444bdb5367": {
            "source_sha256": "bf6a70e89c2ff8e335fa51fa2a26b1fd9ba901da6a126b7933bfaeee19616ab7",
            "source_url": "https://docs.typesafe.ai/primitives/choice.md",
            "verdicts": {"candidate-must-be-present": "supported"},
        },
        "5c781384cbda147d890a7fe39c1e8dd6d26185de7bf132f5385e568b5321bfa0": {
            "source_sha256": "ae9c49b815ee30b28ed851e22b63041130fba50ae41368d41a5d80b571f383bb",
            "source_url": "https://docs.typesafe.ai/primitives/choice.md",
            "verdicts": {"candidate-must-be-present": "non_conflicting"},
        },
    },
    "docs:primitives/noul": {
        "983a207f8d58f0aeccf55a4463f37fd00df48de7e7d7d0e9753b07e5b1aaa78c": {
            "source_sha256": "c413f26e14bf1a01452e58b793c3665a4853c64f0734581eb8973f487cd1960f",
            "source_url": "https://docs.typesafe.ai/primitives/noul.md",
            "verdicts": {
                "noul-is-yes-probability": "supported",
                "noul-starting-thresholds": "supported",
            },
        },
        "c4de48b07e555ea3effbb6f466d6ea848fec78cc7c419212531fbe1f6a87442f": {
            "source_sha256": "bf5d8c6700fbd9272ce27b53a6439d598e7915cdf505704ac7c827c6175ecb88",
            "source_url": "https://docs.typesafe.ai/primitives/noul.md",
            "verdicts": {"noul-is-yes-probability": "supported"},
        },
    },
    "skill:typesafe-ai": {
        "7e8c7d3655b053ee29801b62c5b65550d85fb1294fdcc683a44466b0e19943d3": {
            "source_sha256": "d1513cb2e0f72f58c11ac004ce99fd828fce8668a741b6a274247201e57db724",
            "source_url": "https://raw.githubusercontent.com/typesafe-ai/skills/302eea662c54bca6730873fe245bec1d69ebc23d/skills/typesafe-ai/SKILL.md",
            "verdicts": {
                "choice-null-case-companion-noul": "supported",
                "diagnose-failure-layers": "supported",
                "explicit-speculative-premises": "rejected",
                "judgments-from-jev-decisions-in-code": "supported",
                "observed-state-distinct-from-inference": "non_conflicting",
                "resolve-speculative-questions-in-code": "supported",
                "test-representative-and-held-out-cases": "supported",
            },
        },
        "577c72513fdaaec11fb5bd5cdbabb19fcc5cefc4664a8cc25307a1ef5853b289": {
            "source_sha256": "71ea90d7906c6554c4f4c460ef7361b2d26f59116ccdae986dc6d997b9389f52",
            "source_url": "https://raw.githubusercontent.com/typesafe-ai/skills/65a39f393687675ce170e6094757de20370365b9/skills/typesafe-ai/SKILL.md",
            "verdicts": {
                "batch-independent-questions": "supported",
                "candidate-must-be-present": "supported",
                "choice-confidence-concentration": "supported",
                "confidence-is-not-permission": "non_conflicting",
                "deterministic-before-jev": "supported",
                "diagnose-failure-layers": "supported",
                "domain-calibrated-thresholds": "supported",
                "explicit-speculative-premises": "supported",
                "narrow-coherent-questions": "non_conflicting",
                "noul-is-yes-probability": "non_conflicting",
                "observed-state-distinct-from-inference": "supported",
                "typed-output-is-not-truth": "supported",
            },
        },
    },
}

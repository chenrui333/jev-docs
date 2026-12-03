# Model-specific Jev limitations

Upstream-documented limitations, scoped to the model version their page states, or `unversioned` when it states none; absence does not establish a fix.

Generated from [structured state](state/model-limitations.json). These describe the named version, not all present or future Jev models.

## jev-1.13 / Adversarial content

Status: `unknown`. Upstream last reviewed: 2026-10-02.

Repository interpretation (repository-interpretation): Untrusted state may influence decisions; specify adversarial cases in criteria and test the integration.

[Official evidence](https://docs.typesafe.ai/model-jaggedness/jev-1.13.md#adversarial-content)

## jev-1.13 / Choice option order

Status: `unknown`. Upstream last reviewed: 2026-10-02.

Repository interpretation (unknown): Unknown: this section has no reviewed repository interpretation. Consult the official evidence.

[Official evidence](https://docs.typesafe.ai/model-jaggedness/jev-1.13.md#choice-option-order)

## jev-1.13 / Common-sense structural invariants

Status: `unknown`. Upstream last reviewed: 2026-09-17.

Repository interpretation (repository-interpretation): Similar wording does not guarantee algebraic relationships across questions. Calibrate Choice and Noul decisions separately.

[Official evidence](https://docs.typesafe.ai/model-jaggedness/jev-1.13.md#common-sense-structural-invariants)

## jev-1.13 / Contradictory instructions and criteria

Status: `unknown`. Upstream last reviewed: 2026-10-02.

Repository interpretation (repository-interpretation): Conflicting instructions and criteria can impair decisions; make their requirements agree.

[Official evidence](https://docs.typesafe.ai/model-jaggedness/jev-1.13.md#contradictory-instructions-and-criteria)

## jev-1.13 / Counting

Status: `unknown`. Upstream last reviewed: 2026-10-02.

Repository interpretation (repository-interpretation): Do not delegate tallying to this model. Classify individual candidates if needed, then aggregate programmatically.

[Official evidence](https://docs.typesafe.ai/model-jaggedness/jev-1.13.md#counting)

## jev-1.13 / Date and time comparison

Status: `unknown`. Upstream last reviewed: 2026-10-02.

Repository interpretation (unknown): Unknown: this section has no reviewed repository interpretation. Consult the official evidence.

[Official evidence](https://docs.typesafe.ai/model-jaggedness/jev-1.13.md#date-and-time-comparison)

## jev-1.13 / Generation

Status: `unknown`. Upstream last reviewed: 2026-10-02.

Repository interpretation (unknown): Unknown: this section has no reviewed repository interpretation. Consult the official evidence.

[Official evidence](https://docs.typesafe.ai/model-jaggedness/jev-1.13.md#generation)

## jev-1.13 / Indirection

Status: `unknown`. Upstream last reviewed: 2026-10-02.

Repository interpretation (repository-interpretation): Nested reasoning and double negation reduce reliability. Ask directly about explicitly named state fields.

[Official evidence](https://docs.typesafe.ai/model-jaggedness/jev-1.13.md#indirection)

## jev-1.13 / Large state full of irrelevant detail

Status: `unknown`. Upstream last reviewed: 2026-10-02.

Repository interpretation (unknown): Unknown: this section has no reviewed repository interpretation. Consult the official evidence.

[Official evidence](https://docs.typesafe.ai/model-jaggedness/jev-1.13.md#large-state-full-of-irrelevant-detail)

## jev-1.13 / Literal reading

Status: `unknown`. Upstream last reviewed: 2026-10-02.

Repository interpretation (repository-interpretation): Implicit intent may not be followed. Specify exact conditions and boundary cases, splitting ambiguous decisions when needed.

[Official evidence](https://docs.typesafe.ai/model-jaggedness/jev-1.13.md#literal-reading)

## jev-1.13 / Math and Numbers

Status: `unknown`. Upstream last reviewed: 2026-10-02.

Repository interpretation (repository-interpretation): Reserve the model for semantic judgments; implement numerical operations programmatically.

[Official evidence](https://docs.typesafe.ai/model-jaggedness/jev-1.13.md#math-and-numbers)

## jev-1.13 / Math using score

Status: `unknown`. Upstream last reviewed: 2026-10-02.

Repository interpretation (repository-interpretation): A score is not an exact numerical measurement interpolated between criterion levels.

[Official evidence](https://docs.typesafe.ai/model-jaggedness/jev-1.13.md#math-using-score)

## jev-1.13 / Numeric representations

Status: `unknown`. Upstream last reviewed: 2026-10-02.

Repository interpretation (repository-interpretation): Encoded numeric values are weaker inputs than semantic labels. Perform conversions outside the model before asking for judgment.

[Official evidence](https://docs.typesafe.ai/model-jaggedness/jev-1.13.md#numeric-representations)

## unversioned / Adversarial content

Status: `documented`. Upstream last reviewed: not stated.

Repository interpretation (unknown): Unknown: this section has no reviewed repository interpretation. Consult the official evidence.

[Official evidence](https://docs.typesafe.ai/model-jaggedness.md#adversarial-content)

## unversioned / Choice option order

Status: `documented`. Upstream last reviewed: not stated.

Repository interpretation (unknown): Unknown: this section has no reviewed repository interpretation. Consult the official evidence.

[Official evidence](https://docs.typesafe.ai/model-jaggedness.md#choice-option-order)

## unversioned / Contradictory instructions and criteria

Status: `documented`. Upstream last reviewed: not stated.

Repository interpretation (unknown): Unknown: this section has no reviewed repository interpretation. Consult the official evidence.

[Official evidence](https://docs.typesafe.ai/model-jaggedness.md#contradictory-instructions-and-criteria)

## unversioned / Counting

Status: `documented`. Upstream last reviewed: not stated.

Repository interpretation (unknown): Unknown: this section has no reviewed repository interpretation. Consult the official evidence.

[Official evidence](https://docs.typesafe.ai/model-jaggedness.md#counting)

## unversioned / Date and time comparison

Status: `documented`. Upstream last reviewed: not stated.

Repository interpretation (unknown): Unknown: this section has no reviewed repository interpretation. Consult the official evidence.

[Official evidence](https://docs.typesafe.ai/model-jaggedness.md#date-and-time-comparison)

## unversioned / Generation

Status: `documented`. Upstream last reviewed: not stated.

Repository interpretation (unknown): Unknown: this section has no reviewed repository interpretation. Consult the official evidence.

[Official evidence](https://docs.typesafe.ai/model-jaggedness.md#generation)

## unversioned / Indirection

Status: `documented`. Upstream last reviewed: not stated.

Repository interpretation (unknown): Unknown: this section has no reviewed repository interpretation. Consult the official evidence.

[Official evidence](https://docs.typesafe.ai/model-jaggedness.md#indirection)

## unversioned / Large state full of irrelevant detail

Status: `documented`. Upstream last reviewed: not stated.

Repository interpretation (unknown): Unknown: this section has no reviewed repository interpretation. Consult the official evidence.

[Official evidence](https://docs.typesafe.ai/model-jaggedness.md#large-state-full-of-irrelevant-detail)

## unversioned / Literal reading

Status: `documented`. Upstream last reviewed: not stated.

Repository interpretation (unknown): Unknown: this section has no reviewed repository interpretation. Consult the official evidence.

[Official evidence](https://docs.typesafe.ai/model-jaggedness.md#literal-reading)

## unversioned / Math and Numbers

Status: `documented`. Upstream last reviewed: not stated.

Repository interpretation (unknown): Unknown: this section has no reviewed repository interpretation. Consult the official evidence.

[Official evidence](https://docs.typesafe.ai/model-jaggedness.md#math-and-numbers)

## unversioned / Math using score

Status: `documented`. Upstream last reviewed: not stated.

Repository interpretation (unknown): Unknown: this section has no reviewed repository interpretation. Consult the official evidence.

[Official evidence](https://docs.typesafe.ai/model-jaggedness.md#math-using-score)

## unversioned / Numeric representations

Status: `documented`. Upstream last reviewed: not stated.

Repository interpretation (unknown): Unknown: this section has no reviewed repository interpretation. Consult the official evidence.

[Official evidence](https://docs.typesafe.ai/model-jaggedness.md#numeric-representations)

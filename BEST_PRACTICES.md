# Jev Engineering Best Practices

Evidence revisions last verified: 2026-12-05

Generated from [`state/practices.json`](state/practices.json). Recommendations are repository interpretations, not upstream quotes. `recommended` requires both complete literal passage bundles and explicit manual review of the complete source context. Changed or unreviewed contexts remain `unknown` until reviewed; absence never implies deprecation.

## Agent Integration

### jev-complements-generative-agents — `unknown`

Unverified candidate: Use coding agents to write software that calls Jev for bounded structured decisions such as routing, classification, scoring and guardrails. Jev does not replace their generative base model or write code or converse.

Evidence: no current verified recommendation in this observation.
Context review required: docs:introduction/coding-agents.
Historical evidence (not current support):
- [docs:introduction/coding-agents](https://docs.typesafe.ai/introduction/coding-agents.md) — If you found TypeSafe while looking for a model to plug into your coding agent, start here. Jev is not a drop-in replacement for the LLM behind Claude Code, Cursor, opencode, Copilot, Muse Spark, Grok Bot, or similar tools. Instead, you can use your coding agent as usual to write code that uses Jev to make decisions.
- [docs:introduction/coding-agents](https://docs.typesafe.ai/introduction/coding-agents.md) — Instead, you can use your coding agent as usual to write code that uses Jev to make decisions.
- [docs:introduction/coding-agents](https://docs.typesafe.ai/introduction/coding-agents.md) — Jev is not a drop-in replacement for the LLM behind Claude Code, Cursor, opencode, Copilot, Muse Spark, Grok Bot, or similar tools.
- [docs:introduction/coding-agents](https://docs.typesafe.ai/introduction/coding-agents.md) — It does not generate text, write code, or hold a conversation.
- [docs:introduction/coding-agents](https://docs.typesafe.ai/introduction/coding-agents.md) — It takes a state and a set of typed questions and returns structured answers your code can use directly:
- [docs:introduction/coding-agents](https://docs.typesafe.ai/introduction/coding-agents.md) — Use Jev inside an app or agent you're building — for routing, classification, scoring, guardrails, or any structured decision
- [docs:introduction/coding-agents](https://docs.typesafe.ai/introduction/coding-agents.md) — Instead, you can use your coding agent as usual to write code that uses Jev to make decisions.
- [docs:introduction/coding-agents](https://docs.typesafe.ai/introduction/coding-agents.md) — Jev is not a drop-in replacement for the LLM behind Claude Code, Cursor, opencode, Copilot, Muse Spark, Grok Bot, or similar tools.
- [docs:introduction/coding-agents](https://docs.typesafe.ai/introduction/coding-agents.md) — It does not generate text, write code, or hold a conversation.
- [docs:introduction/coding-agents](https://docs.typesafe.ai/introduction/coding-agents.md) — It takes a state and a set of typed questions and returns structured answers your code can use directly:
- [docs:introduction/coding-agents](https://docs.typesafe.ai/introduction/coding-agents.md) — Use Jev inside an app or agent you're building — for routing, classification, scoring, guardrails, or any structured decision

### prefer-typed-decisions-over-prompt-parsing — `unknown`

Unverified candidate: For decisions expressible as TypeSafe's typed questions, consider replacing fragile generative return-JSON prompts with typed decision calls. This guidance does not cover arbitrary text generation or every JSON task.

Evidence: no current verified recommendation in this observation.
Context review required: docs:introduction/coding-agents.
Historical evidence (not current support):
- [docs:introduction/coding-agents](https://docs.typesafe.ai/introduction/coding-agents.md) — Replace a fragile prompt that asks an LLM to "return JSON" with a call that returns typed values by construction.
- [docs:introduction/coding-agents](https://docs.typesafe.ai/introduction/coding-agents.md) — If any of that matches what you're building, the fastest path in is the Quick start, then the primitives reference for the question types.
- [docs:introduction/coding-agents](https://docs.typesafe.ai/introduction/coding-agents.md) — Replace a fragile prompt that asks an LLM to "return JSON" with a call that returns typed values by construction.
- [docs:introduction/coding-agents](https://docs.typesafe.ai/introduction/coding-agents.md) — If any of that matches what you're building, the fastest path in is the Quick start, then the primitives reference for the question types.

## Batching and speculative fan-out

### batch-independent-questions — `unknown`

Unverified candidate: Batch independent questions about the same state when their inputs are already known. They run in parallel; code decides which answers matter.

Evidence: no current verified recommendation in this observation.
Context review required: docs:patterns/fan-out.
Historical evidence (not current support):
- [docs:patterns/fan-out](https://docs.typesafe.ai/patterns/fan-out.md) — Because TypeSafe supports sending many questions in a single API call, we recommend putting all of the questions your system needs in a single request, and then using code to decide what is relevant after the fact. All questions are evaluated in parallel, so adding more questions usually has little effect on response time.
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/65a39f393687675ce170e6094757de20370365b9/skills/typesafe-ai/SKILL.md) — Ask independent questions over the same state together, including useful speculative questions.
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/65a39f393687675ce170e6094757de20370365b9/skills/typesafe-ai/SKILL.md) — They run in parallel and cannot see one another's answers.
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/65a39f393687675ce170e6094757de20370365b9/skills/typesafe-ai/SKILL.md) — State each speculative premise explicitly; code consumes the applicable answers.
- [docs:patterns/fan-out](https://docs.typesafe.ai/patterns/fan-out.md) — we recommend putting all of the questions your system needs in a single request, and then using code to decide what is relevant after the fact.
- [docs:patterns/fan-out](https://docs.typesafe.ai/patterns/fan-out.md) — All questions are evaluated in parallel, so adding more questions usually has little effect on response time.

### explicit-speculative-premises — `unknown`

Unverified candidate: Speculative questions are acceptable in a batch, but their premises must be stated explicitly and code must decide which answers are relevant.

Evidence: no current verified recommendation in this observation.
Context review required: docs:patterns/fan-out.
Reviewed conflicting context: skill:typesafe-ai.
Historical evidence (not current support):
- [docs:patterns/fan-out](https://docs.typesafe.ai/patterns/fan-out.md) — Send many questions in a single call, including speculative ones, and let your code decide what's relevant.
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/65a39f393687675ce170e6094757de20370365b9/skills/typesafe-ai/SKILL.md) — Ask independent questions over the same state together, including useful speculative questions.
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/65a39f393687675ce170e6094757de20370365b9/skills/typesafe-ai/SKILL.md) — State each speculative premise explicitly; code consumes the applicable answers.

### resolve-speculative-questions-in-code — `recommended`

Ask a question that only matters in some cases in the same request as the question that identifies the case, and let code read it only when it applies; upstream says such a question needs no conditional clause.

Evidence:
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/302eea662c54bca6730873fe245bec1d69ebc23d/skills/typesafe-ai/SKILL.md) — A question that only matters in some cases can go in the same request as the question that identifies the case.
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/302eea662c54bca6730873fe245bec1d69ebc23d/skills/typesafe-ai/SKILL.md) — The second question doesn't need an "if" clause, because code handles the condition.

## Confidence

### choice-confidence-concentration — `unknown`

Unverified candidate: Confidence measures how concentrated an answer's probabilities are, not the probability that the selected answer is correct; for a Choice with a fixed number of options it is a transformation of the top probability.

Evidence: no current verified recommendation in this observation.
Context review required: docs:confidence.
Historical evidence (not current support):
- [docs:confidence](https://docs.typesafe.ai/confidence.md) — This gives 0 at $p = 0.5$ and 1 at $p = 0$ or $p = 1$. It is also the Choice formula below applied to a yes-or-no Choice, so it sits on the same scale as Choice confidence.
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/65a39f393687675ce170e6094757de20370365b9/skills/typesafe-ai/SKILL.md) — Choice/Score confidence summarizes distribution concentration, not overall workflow correctness or permission to act.
- [docs:confidence](https://docs.typesafe.ai/confidence.md) — Confidence measures how concentrated the answer's probabilities are, which is different from the probability that the selected answer is correct.
- [docs:confidence](https://docs.typesafe.ai/confidence.md) — For a Choice question with a fixed number of options, confidence is a transformation of the top probability, so checking both adds no independent evidence.

### confidence-is-not-permission — `unknown`

Unverified candidate: Certainty informs but does not grant permission to act: keep explicit code paths for acting automatically, proceeding with caution and not acting, with boundaries set by the stakes of each action.

Evidence: no current verified recommendation in this observation.
Context review required: docs:confidence.
Historical evidence (not current support):
- [docs:confidence](https://docs.typesafe.ai/confidence.md) — The 0.5 confidence floor catches anything the model reports as genuinely uncertain. Above that, the threshold for acting without confirmation is higher for a destructive operation than for a read-only one. Your code encodes the risk tolerance.
- [docs:confidence](https://docs.typesafe.ai/confidence.md) — The 0.5 confidence floor catches anything the model reports as genuinely uncertain.
- [docs:confidence](https://docs.typesafe.ai/confidence.md) — Your code encodes the risk tolerance.
- [docs:confidence](https://docs.typesafe.ai/confidence.md) — Depending on context, you might ask the user to confirm, flag for review, or gather more information before acting.
- [docs:confidence](https://docs.typesafe.ai/confidence.md) — Route to a human, request clarification, or fall back to a different system.
- [docs:confidence](https://docs.typesafe.ai/confidence.md) — Where you draw those boundaries depends on the stakes.
- [docs:confidence](https://docs.typesafe.ai/confidence.md) — Your code encodes the risk tolerance.
- [docs:confidence](https://docs.typesafe.ai/confidence.md) — Depending on context, you might ask the user to confirm, flag for review, or gather more information before acting.
- [docs:confidence](https://docs.typesafe.ai/confidence.md) — Route to a human, request clarification, or fall back to a different system.

### threshold-probability-not-confidence — `unknown`

Unverified candidate: Put action thresholds on the probability of the answer the code will act on (a Noul's value, the chosen Choice option's probability, or the deciding Score level's probability) rather than on confidence; check confidence first to see whether a Score answer is clear enough to act on at all.

Evidence: no current verified recommendation in this observation.
Context review required: docs:confidence.
Historical evidence (not current support):
- [docs:confidence](https://docs.typesafe.ai/confidence.md) — For a Noul, the value itself.
- [docs:confidence](https://docs.typesafe.ai/confidence.md) — For a Choice, the probability of the option your code will act on.
- [docs:confidence](https://docs.typesafe.ai/confidence.md) — For a Score whose decision depends on one level, that level's probability.
- [docs:confidence](https://docs.typesafe.ai/confidence.md) — Check confidence first when your code needs to know whether a Score answer is clear enough to act on at all.

## Programming model

### deterministic-before-jev — `unknown`

Unverified candidate: Keep deterministic work and control flow in code, and call Jev only for the narrow judgments over unstructured data that code cannot make.

Evidence: no current verified recommendation in this observation.
Context review required: docs:concepts/how-to-build-with-system-one.
Historical evidence (not current support):
- [docs:concepts/how-to-build-with-system-one](https://docs.typesafe.ai/concepts/how-to-build-with-system-one.md) — Keep control flow, deterministic rules, and side effects in code.
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/65a39f393687675ce170e6094757de20370365b9/skills/typesafe-ai/SKILL.md) — Keep known rules, calculations, exact lookups, and execution in code.
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/65a39f393687675ce170e6094757de20370365b9/skills/typesafe-ai/SKILL.md) — Preserve the user's chosen stack and scope; add TypeSafe where semantic understanding helps.
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/65a39f393687675ce170e6094757de20370365b9/skills/typesafe-ai/SKILL.md) — Code owns the workflow; the model supplies programmable common sense where ordinary code needs semantic understanding.
- [docs:concepts/how-to-build-with-system-one](https://docs.typesafe.ai/concepts/how-to-build-with-system-one.md) — Keep deterministic work in code. It is reliable and cheap.
- [docs:concepts/how-to-build-with-system-one](https://docs.typesafe.ai/concepts/how-to-build-with-system-one.md) — so code remains in control while the model handles common-sense judgments over unstructured data.
- [docs:concepts/how-to-build-with-system-one](https://docs.typesafe.ai/concepts/how-to-build-with-system-one.md) — where code owns the workflow and AI handles narrow, structured decisions.

### judgments-from-jev-decisions-in-code — `recommended`

Have Jev supply the individual judgments a decision depends on and keep the decision logic itself in code; a question that asks Jev to make the decision is usually at the wrong layer.

Evidence:
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/302eea662c54bca6730873fe245bec1d69ebc23d/skills/typesafe-ai/SKILL.md) — Integrations tend to work best when Jev makes the judgments and code decides what to do with them.
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/302eea662c54bca6730873fe245bec1d69ebc23d/skills/typesafe-ai/SKILL.md) — Instead, break the decision into the judgments it depends on, and write the decision itself in code, where it's visible and testable.

## Primitives

### noul-is-yes-probability — `unknown`

Unverified candidate: A Noul value is the probability that a yes/no proposition is true; a value near 0.5 means uncertainty between yes and no, not medium intensity.

Evidence: no current verified recommendation in this observation.
Context review required: docs:primitives/noul.
Historical evidence (not current support):
- [docs:primitives/noul](https://docs.typesafe.ai/primitives/noul.md) — A Noul value runs from 0 to 1, but it's not a scale of the thing you asked about. It is the probability that the answer is yes. If the question is really about degree, the value does not measure the degree. Below, "Is the candidate strong in Python?" is asked about four candidates, next to a Score with four levels: no experience, some familiarity, regular use in a job, deep expertise.
- [docs:primitives/noul](https://docs.typesafe.ai/primitives/noul.md) — It is the probability that the answer is yes.
- [docs:primitives/noul](https://docs.typesafe.ai/primitives/noul.md) — If the question is really about degree, the value does not measure the degree.
- [docs:primitives/noul](https://docs.typesafe.ai/primitives/noul.md) — A value near 0.5 means the model gives yes and no similar probability.
- [docs:primitives/noul](https://docs.typesafe.ai/primitives/noul.md) — It is the probability that the answer is yes.
- [docs:primitives/noul](https://docs.typesafe.ai/primitives/noul.md) — If the question is really about degree, the value does not measure the degree.
- [docs:primitives/noul](https://docs.typesafe.ai/primitives/noul.md) — A value near 0.5 means the model gives yes and no similar probability.

## Question construction

### candidate-must-be-present — `unknown`

Unverified candidate: For a Choice, include the intended answer among the options. The model can assign probabilities to the supplied candidates, but it cannot select an omitted one.

Evidence: no current verified recommendation in this observation.
Context review required: docs:primitives/choice.
Historical evidence (not current support):
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/65a39f393687675ce170e6094757de20370365b9/skills/typesafe-ai/SKILL.md) — Keep the needed answers available. Include a no-match outcome when nothing may fit; use a separate presence judgment when it is independently useful. For source-value selection, check candidate coverage: the model cannot choose an omitted value.
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/65a39f393687675ce170e6094757de20370365b9/skills/typesafe-ai/SKILL.md) — For source-value selection, check candidate coverage: the model cannot choose an omitted value.
- [docs:primitives/choice](https://docs.typesafe.ai/primitives/choice.md) — Use a Choice when the answer is one of a fixed set of options.
- [docs:primitives/choice](https://docs.typesafe.ai/primitives/choice.md) — The model also returns a probability for every option in probabilities, and a confidence value for the selected option.

### choice-null-case-companion-noul — `recommended`

A Choice always picks an option and a Box always returns a location, even when nothing fits; ask a companion Noul in the same request whether anything fits. Upstream says that, as of Jev 1.14, this usually works better than a `none of the above` option.

Evidence:
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/302eea662c54bca6730873fe245bec1d69ebc23d/skills/typesafe-ai/SKILL.md) — A Box always returns a location and a Choice always picks an option, even when nothing fits.
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/302eea662c54bca6730873fe245bec1d69ebc23d/skills/typesafe-ai/SKILL.md) — As of Jev 1.14, this companion Noul usually works better than a "none of the above" option.

### narrow-coherent-questions — `unknown`

Unverified candidate: Ask explicit, narrow, atomic questions that each evaluate one property, and split complex or ill-defined questions into separate ones.

Evidence: no current verified recommendation in this observation.
Context review required: docs:concepts/how-to-build-with-system-one.
Historical evidence (not current support):
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/65a39f393687675ce170e6094757de20370365b9/skills/typesafe-ai/SKILL.md) — Ask one narrow, coherent judgment per question.
- [docs:concepts/how-to-build-with-system-one](https://docs.typesafe.ai/concepts/how-to-build-with-system-one.md) — Break broad judgments into narrow, typed questions with explicit instructions and criteria.
- [docs:concepts/how-to-build-with-system-one](https://docs.typesafe.ai/concepts/how-to-build-with-system-one.md) — Ask the most explicit, narrow, specific, atomic questions you can.
- [docs:concepts/how-to-build-with-system-one](https://docs.typesafe.ai/concepts/how-to-build-with-system-one.md) — Break down complex or ill-defined questions into separate questions that each evaluate one property.

## State construction

### observed-state-distinct-from-inference — `unknown`

Unverified candidate: Keep observed application state and inferred model judgments conceptually distinct, and check freshness before applying a result to changed state.

Evidence: no current verified recommendation in this observation.
Context review required: docs:concepts/state.
Historical evidence (not current support):
- [docs:concepts/state](https://docs.typesafe.ai/concepts/state.md) — The state contains the content and supporting facts. Questions define the judgments the model should make about that material. For example, keep the refund request and policy in the state, then ask whether the customer requested a refund and whether the policy supports it.
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/65a39f393687675ce170e6094757de20370365b9/skills/typesafe-ai/SKILL.md) — Respond to changing state. Code can retain goals and observations while fresh judgments guide the next bounded step. Keep inferred state distinct from observed facts, and check freshness before applying a result to a changed situation.
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/65a39f393687675ce170e6094757de20370365b9/skills/typesafe-ai/SKILL.md) — Keep inferred state distinct from observed facts, and check freshness before applying a result to a changed situation.

### state-only-relevant-context — `unknown`

Unverified candidate: Send only the context the current questions need: irrelevant state distracts the model, and current facts should come from your own data rather than from model weights.

Evidence: no current verified recommendation in this observation.
Context review required: docs:concepts/how-to-build-with-system-one.
Historical evidence (not current support):
- [docs:concepts/how-to-build-with-system-one](https://docs.typesafe.ai/concepts/how-to-build-with-system-one.md) — Include only the context relevant to the current questions.
- [docs:concepts/how-to-build-with-system-one](https://docs.typesafe.ai/concepts/how-to-build-with-system-one.md) — This helps the model avoid distractions and context rot.
- [docs:concepts/how-to-build-with-system-one](https://docs.typesafe.ai/concepts/how-to-build-with-system-one.md) — Do not rely on knowledge stored in model weights when current information can come from your own knowledge base.

## Thresholds and evaluation

### domain-calibrated-thresholds — `unknown`

Unverified candidate: A threshold is not one number: give different actions different thresholds according to the consequences of acting wrongly.

Evidence: no current verified recommendation in this observation.
Context review required: docs:confidence.
Historical evidence (not current support):
- [docs:confidence](https://docs.typesafe.ai/confidence.md) — The correct threshold values depend on your domain and the performance of the model for your use case. Start with conservative thresholds, test with your own data, and adjust as you observe results.
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/65a39f393687675ce170e6094757de20370365b9/skills/typesafe-ai/SKILL.md) — Use probabilities and confidence to guide behavior, with thresholds evaluated on the user's data and consequences.
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/65a39f393687675ce170e6094757de20370365b9/skills/typesafe-ai/SKILL.md) — System One models are trained for calibrated decisions; validate their performance in the target domain.
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/65a39f393687675ce170e6094757de20370365b9/skills/typesafe-ai/SKILL.md) — Treat cookbook thresholds and demo results as examples to evaluate, not universal rules or permanent model limitations.
- [docs:confidence](https://docs.typesafe.ai/confidence.md) — A threshold is not one number.
- [docs:confidence](https://docs.typesafe.ai/confidence.md) — Different actions within the same system should use different thresholds depending on the consequences of getting it wrong.

### noul-starting-thresholds — `unknown`

Unverified candidate: For a Noul, 0.7 for yes and 0.3 for no are starting thresholds, not defaults. Give the middle band a separate outcome when using both; a yes-only decision may need just one cutoff. Adjust for the cost of being wrong, not a handful of test cases.

Evidence: no current verified recommendation in this observation.
Context review required: docs:primitives/noul.
Historical evidence (not current support):
- [docs:primitives/noul](https://docs.typesafe.ai/primitives/noul.md) — A good starting point is 0.7 for yes and 0.3 for no.
- [docs:primitives/noul](https://docs.typesafe.ai/primitives/noul.md) — Often you only care whether the answer is yes, and 0.7 is the only threshold you need.
- [docs:primitives/noul](https://docs.typesafe.ai/primitives/noul.md) — Values between 0.3 and 0.7 can go to a person rather than either code path.
- [docs:primitives/noul](https://docs.typesafe.ai/primitives/noul.md) — Where to set it depends on the cost of being wrong.
- [docs:primitives/noul](https://docs.typesafe.ai/primitives/noul.md) — Avoid fitting thresholds closely to a handful of test cases.

## Error handling and verification

### diagnose-failure-layers — `recommended`

When an answer looks wrong, check in order the payload actually sent, the state, the options and candidates, the scope of the questions, and only then the wording; surface a failed API call as an error, never as an answer.

Evidence:
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/302eea662c54bca6730873fe245bec1d69ebc23d/skills/typesafe-ai/SKILL.md) — Check these, in this order:
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/302eea662c54bca6730873fe245bec1d69ebc23d/skills/typesafe-ai/SKILL.md) — the payload as actually sent;
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/302eea662c54bca6730873fe245bec1d69ebc23d/skills/typesafe-ai/SKILL.md) — the state, against the human test;
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/302eea662c54bca6730873fe245bec1d69ebc23d/skills/typesafe-ai/SKILL.md) — the options and candidates: is the right answer among them?
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/302eea662c54bca6730873fe245bec1d69ebc23d/skills/typesafe-ai/SKILL.md) — the scope of the questions: can each one be broken down into smaller judgments?
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/302eea662c54bca6730873fe245bec1d69ebc23d/skills/typesafe-ai/SKILL.md) — When a call to the API fails, surface it as an error, not as an answer;
Historical evidence (not current support):
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/65a39f393687675ce170e6094757de20370365b9/skills/typesafe-ai/SKILL.md) — Test representative cases and the resulting application behavior. For failures, inspect the exact state, questions, candidates, answers, composition, and observed outcome. Separate missing evidence, model errors, code errors, and service failures. Treat cookbook thresholds and demo results as examples to evaluate, not universal rules or permanent model limitations. Keep API credentials server-side in web apps.
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/65a39f393687675ce170e6094757de20370365b9/skills/typesafe-ai/SKILL.md) — For failures, inspect the exact state, questions, candidates, answers, composition, and observed outcome.
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/65a39f393687675ce170e6094757de20370365b9/skills/typesafe-ai/SKILL.md) — Separate missing evidence, model errors, code errors, and service failures.

### test-representative-and-held-out-cases — `recommended`

Before live API evaluation, get the user's permission and an experimentation budget. Disclose what data will be sent, flag personal or private data, and explain that their API key will be used. Test representative, hard and negative cases, inspect individual answers, and check changes on cases held out from tuning.

Evidence:
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/302eea662c54bca6730873fe245bec1d69ebc23d/skills/typesafe-ai/SKILL.md) — Ask the user for permission first.
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/302eea662c54bca6730873fe245bec1d69ebc23d/skills/typesafe-ai/SKILL.md) — Get a budget for experimentation
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/302eea662c54bca6730873fe245bec1d69ebc23d/skills/typesafe-ai/SKILL.md) — disclose what data will be sent (point out any personal or private data), and say that their TYPESAFE_API_KEY will be used.
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/302eea662c54bca6730873fe245bec1d69ebc23d/skills/typesafe-ai/SKILL.md) — Start with a few representative cases, plus hard ones and some whose answer is "no" or "nothing fits".
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/302eea662c54bca6730873fe245bec1d69ebc23d/skills/typesafe-ai/SKILL.md) — Read individual answers, not only aggregates.
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/302eea662c54bca6730873fe245bec1d69ebc23d/skills/typesafe-ai/SKILL.md) — Check each change against cases you didn't use while tuning.

### typed-output-is-not-truth — `unknown`

Unverified candidate: Typed, constrained output fixes the shape of an answer, not its correctness: calibration is measured across groups of predictions and does not guarantee an individual answer.

Evidence: no current verified recommendation in this observation.
Context review required: docs:concepts/system-one.
Historical evidence (not current support):
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/65a39f393687675ce170e6094757de20370365b9/skills/typesafe-ai/SKILL.md) — Typed output guarantees the interface, not truth.
- [skill:typesafe-ai](https://raw.githubusercontent.com/typesafe-ai/skills/65a39f393687675ce170e6094757de20370365b9/skills/typesafe-ai/SKILL.md) — Test representative cases and the resulting application behavior.
- [docs:concepts/system-one](https://docs.typesafe.ai/concepts/system-one.md) — Calibration is measured across groups of predictions; it does not guarantee that an individual answer is correct.
- [docs:concepts/system-one](https://docs.typesafe.ai/concepts/system-one.md) — Because System One models return typed, constrained outputs rather than free-form text, your code can inspect and combine its answers into predictable workflows.

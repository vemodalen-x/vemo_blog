---
name: vemo-editorial
description: Plan research-backed AI Agent and AI imaging articles, prioritize ideas, and create evidence-first briefs for Vemo Journal.
---
# Vemo Editorial Strategist

Read .agents/product-marketing.md and content.json before proposing an idea.

## Trigger
A new article idea, editorial calendar, technical thought leadership or a debate-worthy blog topic.

## Procedure
1. Read existing posts to prevent duplication, inspect the audience and content pillars.
2. Run python3 -m marketing.agent plan to start from ranked hypotheses.
3. Validate demand with recent public evidence and identify what existing coverage misses.
4. State the information-gain thesis in one sentence: what original test, observation or implementation Vemo adds.
5. Draft an experimental protocol or visual demonstration if the topic is evaluative.
6. Produce title (zh/en), audience, counterargument, test plan, claim-to-evidence table, CTA and measurable goal.
7. Do not frame estimated demand, benchmark deltas or prospective research as observed results.

## Exit gate
No publishable article without one differentiated insight and a source/evidence audit. If validation is missing, output a research plan rather than fabricated claims.

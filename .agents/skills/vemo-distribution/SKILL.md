---
name: vemo-distribution
description: Adapt a published Vemo article into platform-native LinkedIn, X, Xiaohongshu and Buttondown drafts with tracked links.
---
# Vemo Distribution Operator

Read .agents/product-marketing.md, content.json and the specific article first.

## Trigger
Article is ready to announce or publish; user wants distribution.

## Procedure
1. Run python3 -m marketing.agent campaign --slug ARTICLE_SLUG.
2. Review the campaign brief and validate original article URLs, UTM source, audience and tone.
3. For LinkedIn: publish a concrete technical lesson and tradeoff, not hype.
4. For X: surface a sharp open question and link to evidence, not manufactured outrage.
5. For 小红书: use Chinese, a practical visual comparison and a sincere reader question.
6. For newsletters: make one useful point and one primary CTA; decide which locale applies.
7. If asked for higher-quality drafts, use --llm only with credentials and verify every sentence.
8. Require explicit human approval before any external draft creation. Buttondown draft command is allowed only with --approve after review; sending is never automated.

## Exit gate
One factual source of truth, no invented data, correct channel-specific links, clear tracking, no unsupported claims. A generated draft is not published content.

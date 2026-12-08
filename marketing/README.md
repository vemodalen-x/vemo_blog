# Vemo Growth Agent

An evidence-first, bilingual personal marketing operator embedded in Vemo Journal. Inspired by the modular Agent Skills conventions of coreyhaines31/marketingskills (MIT); this is original implementation and does not copy its skills.

## What it does

- Reads the real content.json of Vemo Blog; does not maintain a second content source.
- Produces ranked, editable editorial hypotheses (not fabricated trends or SEO volumes).
- Produces draft-only marketing kits for LinkedIn, X, Xiaohongshu, and two Buttondown locales.
- Adds channel-specific UTM links to the existing canonical post routes.
- Optionally rewrites channel drafts using OpenAI Responses API when OPENAI_API_KEY is set.
- Summarizes measured event counts from CSV when instrumented; refuses to invent analytics.
- Can create a Buttondown DRAFT after an explicit --approve flag, never send it.
- Adds a scheduled GitHub Actions workflow that only builds draft artifacts; it does not post or send.

## Quickstart (Python 3.11+, no third-party dependencies)

From the repository root:

    python3 -m marketing.agent plan --out marketing-out
    python3 -m marketing.agent campaign --slug latest --out marketing-out

Read marketing-out/weekly-plan.md and the article's campaign folder.

Optional LLM rewrite (API costs apply):

    export OPENAI_API_KEY=... 
    python3 -m marketing.agent campaign --slug latest --out marketing-out --llm --force

For Buttondown, review and edit newsletter_zh.md or newsletter_en.md FIRST, then:

    export BUTTONDOWN_API_KEY=...
    python3 -m marketing.agent buttondown-draft --folder marketing-out/ARTICLE_SLUG --lang zh --approve

This only creates a remote draft. Check it manually in Buttondown; publishing/sending is deliberately not implemented. The tool stores a local receipt to prevent duplicate draft creation. If an API request times out, inspect Buttondown before retrying. Never commit tokens.

Analytics once a privacy-compliant export is available:

    python3 -m marketing.agent metrics --events path/to/events.csv --out marketing-out

The CSV needs event,source headings; rows are raw events, not unique visitors. There is no analytics integration without real instrumentation.

Run offline tests:

    python3 -m unittest discover -s marketing/tests -v

## How it fits Vemo

Main source: content.json -> build.py -> existing GitHub Actions -> site-dist -> Vemo Studio embedded blog. Marketing reads source, does not modify that publication pipeline.

Editorial source: .agents/product-marketing.md. Skills are in .agents/skills/vemo-* and can be loaded by Codex / compatible Agent Skills clients. The Python operator is a dependable tool layer; an agent that reads the skills decides which tools to invoke and whether a draft is ready.

The weekly GitHub workflow runs at 01:00 UTC each Monday (09:00 Singapore), and on manual dispatch. Reports are uploaded as workflow artifacts; they are not auto-committed.

## Scope and safety

Baseline is a creative and distribution assistant, not a fully autonomous CMO. It has no social platform posting, paid advertising, automated scraping, subscriber import, or unreviewed newsletter sending. SEO opportunities and editorial scores require human validation. Treat LLM outputs as drafts; a reviewer owns claims, sources, consent, legal compliance and channel-specific policy.

Roadmap: first-party analytics ingestion (consent aware), search demand signal adapters, performance feedback into editable idea scores, richer approval UI, guarded social publishing adapters.

## v2: measured growth loop

See [Growth loop v2](LOOP.md) for private aggregate ingestion, weekly review, proposed next campaigns, and experiment decisions.

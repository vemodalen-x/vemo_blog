# Growth loop v2

Private data plane, public code. The v1 blog and campaign publishing pipeline stays unchanged.

## Setup and data sources

Run Python 3.11+ from repo root. By default private state lives in marketing-private/ (gitignored). Keep it off GitHub Actions public artifacts and never commit API tokens or subscriber exports. Restrict local folder access and back up SQLite securely. No subscriber-level data is stored.

1. Verify Search Console ownership for the blog property. Enable Search Console API; authorize a Google OAuth access token with webmasters.readonly.
2. Set up GA4 with appropriate consent and property timezone. Enable Analytics Data API and authorize analytics.readonly for a property reader. GA4 collection is not added to the website by this PR.
3. In Buttondown, export only verified confirmed opt-in aggregate counts by signup day/campaign/source. Do not import subscriber addresses, raw exports, or pending signups. If UTM source/campaign is not preserved by the signup form, use unknown rather than guessing. Actual subscriber attribution and confirmation must be verified manually.
4. For each provider, use one consistent property/report definition; dates follow the source time zone. Do not mix duplicate accounts or overlapping dimensions.

## Run the closed loop

Use a short-lived OAuth token obtained through your authorized Google environment (never paste into a repository).

    export GOOGLE_ACCESS_TOKEN=...
    python -m marketing.loop gsc --site https://vemostudio.vemodalen.chatgpt.site/blog/ --start 2026-11-21 --end 2026-12-04
    python -m marketing.loop ga4 --property YOUR_NUMERIC_PROPERTY_ID --start 2026-11-21 --end 2026-12-04
    python -m marketing.loop import /private/path/daily-aggregates.csv
    python -m marketing.loop review --end 2026-12-04

Use your actual verified property URL; the example is not evidence the property is verified. Choose 14 completed days with source data available (GSC final data can lag). Token expiry and API errors halt that import. No rows is not proof of zero.

Open marketing-private/review/dashboard.html locally. review.md and review.json contain evidence and proposals. If a documented triage threshold is crossed for a known article, next-campaign/ contains the proposed optimization brief and v1 channel drafts. Review and revise before publishing; no external publication or spend is implemented. A new review can update the optimization brief but will not overwrite channel drafts already staged.

## Aggregate import contract

CSV header: day,provider,campaign,channel,metric,value

One daily count per unique (day,provider,campaign,channel,metric); re-import replaces that key rather than accumulating. Only explicitly verified zeroes count as zero. A correction to a previously returned row must be re-imported explicitly (missing rows are not deleted). Import is transactional. No cross-provider rates are computed. Campaign names match v1 UTM (vemo_ plus article slug with underscores). Unknown source can be unknown. Provider metrics:
- gsc: impressions, clicks (canonical article pages, combined languages; top-row limits apply)
- ga4: sessions, engaged_sessions (session campaign/source only; untagged traffic not included by API adapter)
- buttondown: confirmed_subscribers (manual privacy-safe aggregate; not necessarily attributable)
- social: impressions, link_clicks (manual aggregate)
- experiment: eligible, converted (campaign column is experiment ID, channel is A or B; unique eligible randomized units and at most one conversion per unit; manually audited)

Example CSV is synthetic and must never be imported into production metrics:
marketing/fixtures/synthetic_daily.csv. Use a temporary separate database for demonstrations.

## Experiment lifecycle

Pre-register the hypothesis, fixed start/end dates and a sample threshold based on a power calculation.

    python -m marketing.loop experiment --id title-test --hypothesis "Clearer title improves eligible conversion" --campaign vemo_can_an_ai_agent_pick_the_next_shot --start 2026-12-08 --end 2026-12-21 --min-per-arm 200

200 is an example only, not a valid power calculation. Import experiment aggregates from the actual randomized measurement system. No assignment instrumentation or statistical significance test is implemented. The report shows descriptive rates only when complete and a sample gate; it cannot declare a winner. Record a human conclusion:

    python -m marketing.loop decision --id title-test --reason "No conclusion: randomization needs verification"

## Scheduling

Public GitHub Actions continues to generate public-safe draft artifacts and tests the loop offline with synthetic fixtures. Run the private review manually or schedule it on a trusted local machine/private runner with authorized credentials; do not use public artifact uploads for real metrics. A local cron example for review only: 0 9 * * 1 cd /absolute/path/vemo_blog && python3 -m marketing.loop review

## References

- https://developers.google.com/webmaster-tools/v1/searchanalytics/query
- https://developers.google.com/analytics/devguides/reporting/data/v1/rest/v1beta/properties/runReport
- https://docs.buttondown.com/api-subscribers-introduction

Live accounts, tokens, actual traffic and confirmed subscription metrics are not configured or verified. The API adapters are tested with mock responses, not real accounts. No public website changes or tracking deployment are part of this PR.

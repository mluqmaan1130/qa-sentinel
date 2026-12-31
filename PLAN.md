# QA Sentinel — Implementation Plan

## Goal
Build one standalone QA test agent project: verify a web target
with lightweight smoke checks and publish the pass/fail report to Slack.

Location: `github/qa-sentinel/`.

## Identity & vocabulary
- Agent / package name: `qa_sentinel_agent`
- Display name: **QA Sentinel** (QA-specific, sharp-eyed sentinel persona)
- All content uses neutral QA vocabulary ("web target", "sandbox catalog",
  "test channel"); no brand-specific references appear anywhere in the project.

## Minimal footprint
```
qa-sentinel/
├── PLAN.md
├── pyproject.toml            # requests>=2.31, qa-sentinel console script
└── qa_sentinel_agent/
    ├── __init__.py
    ├── agent.py              # agent identity, instruction, tool registry
    ├── checks.py             # HTTP smoke checks + report + Slack post
    └── run_smoke.py          # CLI harness for local verification
```

## Sample website & checks
Target: `https://books.toscrape.com/` (public sandbox catalog built for QA).

Five deterministic checks via `requests` + stdlib `HTMLParser`:
1. HTTP status is `200`.
2. Response is `text/html`.
3. `<title>` contains `Books to Scrape - Sandbox`.
4. `<h1>` contains `All products`.
5. At least 10 `<a>` links are present.

Result is a JSON-serialisable dict with per-check status, detail, duration,
and overall `passed`, plus a compact Slack-formatted text report.

## Slack integration
`run_site_smoke_check(..., post_to_slack=True)` calls Slack's
`chat.postMessage` with `SLACK_BOT_TOKEN` and the channel from `channel_id` or
`QA_SENTINEL_SLACK_CHANNEL`. Missing credentials return a clear error result
instead of raising, and tokens are never logged. The CLI exposes the same
behaviour via `--post-to-slack [--channel <id>]`.

## Verification
1. `python -m qa_sentinel_agent.run_smoke` — live check against the sample
   site; expect all 5 checks PASS.
2. With `SLACK_BOT_TOKEN` and `QA_SENTINEL_SLACK_CHANNEL` set, run
   `python -m qa_sentinel_agent.run_smoke --post-to-slack` to publish the
   report to the test channel.
3. Static checks: `python -m compileall -q qa_sentinel_agent` and scan for
   forbidden brand references.

## Out of scope
No external framework imports, no Playwright harness, no CI workflows, no database state.

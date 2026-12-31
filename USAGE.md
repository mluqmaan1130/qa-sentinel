# QA Sentinel - Usage Guide

QA Sentinel is a tiny helper that visits a web page, checks five things, and
prints a report. It can also send that report to a Slack channel.

## 1. Set up (one time)

You need Python 3.11 or newer. From this folder, install the one library it uses:

```bash
pip install .
```

Or, if you just want to run it right here without installing:

```bash
pip install requests
```

## 2. Run the default test

```bash
python -m qa_sentinel_agent.run_smoke
```

It visits the sandbox catalog test site `https://books.toscrape.com/` and
shows five checks. All five should say `[PASS]`.

If you installed the package, you can also type:

```bash
qa-sentinel
```

## 3. Test a different web page

```bash
python -m qa_sentinel_agent.run_smoke --url https://example.com
```

Tip: the title and heading checks look for `Books to Scrape - Sandbox` and
`All products`. On a different site those two checks will usually say `[FAIL]`
even if the site is up. That is expected - the HTTP status check still tells
you whether the page loaded.

## 4. Send the report to Slack (optional)

First, get a Slack bot token that has the `chat:write` permission and invite
the bot to your test channel. Then set two environment variables:

Windows PowerShell:
```powershell
$env:SLACK_BOT_TOKEN = "<your-slack-bot-token>"
$env:QA_SENTINEL_SLACK_CHANNEL = "C0123456789"
python -m qa_sentinel_agent.run_smoke --post-to-slack
```

macOS / Linux:
```bash
export SLACK_BOT_TOKEN="<your-slack-bot-token>"
export QA_SENTINEL_SLACK_CHANNEL="C0123456789"
python -m qa_sentinel_agent.run_smoke --post-to-slack
```

You can pass the channel directly instead of using the environment variable:

```bash
python -m qa_sentinel_agent.run_smoke --post-to-slack --channel C0123456789
```

If the token or channel is missing, you will see
`Slack: {"ok": false, "error": "SLACK_BOT_TOKEN or channel is not configured"}`
and the smoke checks still run normally.

## 5. Use it from Python code

```python
import json
from qa_sentinel_agent.agent import run_site_smoke_check

result = json.loads(run_site_smoke_check(post_to_slack=True))
print(result["report"]["passed"])
print(result["text"])
```

`run_site_smoke_check` takes three optional inputs:
- `url` - the page to check (defaults to the sandbox catalog)
- `post_to_slack` - `True` to send the report to Slack (default `False`)
- `channel_id` - Slack channel ID (defaults to `QA_SENTINEL_SLACK_CHANNEL`)

## 6. What the five checks mean

| Check | What it asks |
|-------|--------------|
| `http_status` | Did the page answer with HTTP 200 (all good)? |
| `html_content` | Is it a real HTML page (`text/html`)? |
| `page_title` | Does the `<title>` contain `Books to Scrape - Sandbox`? |
| `main_heading` | Does an `<h1>` contain `All products`? |
| `navigation_links` | Are there at least 10 links on the page? |

The report shows `[PASS]` or `[FAIL]` for each check plus how long it took.

## 7. Troubleshooting

- **`[FAIL] http_status: HTTP 404`** - the page does not exist. Check the URL.
- **SSL certificate error** - your computer's certificate store is missing a
  root certificate; update Python/certificates or use a URL your machine trusts.
- **`SLACK_BOT_TOKEN or channel is not configured`** - set the two environment
  variables from step 4, and make sure the bot is a member of the channel.
- **`invalid_auth` from Slack** - the bot token is wrong or expired.

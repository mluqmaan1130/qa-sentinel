# QA Sentinel - Usage Guide

QA Sentinel is a tiny helper that can run quick HTTP smoke checks on a web page,
or run real browser app tests (login, cart, drag/drop, UI actions) with
Playwright, then print a report. It can also send that report to Slack.

## 1. Set up (one time)

You need Python 3.11 or newer. From this folder, install the base library:

```bash
pip install .
```

For browser app tests (login/drag-drop/UI flows), also install Playwright:

```bash
pip install ".[browser]"
python -m playwright install chromium
```

Or, to run from source without installing the package:

```bash
pip install requests playwright
python -m playwright install chromium
```

## 2. Run the default HTTP smoke test

```bash
python -m qa_sentinel_agent.run_smoke
```

It visits the sandbox catalog test site `https://books.toscrape.com/` and
shows five checks. All five should say `[PASS]`.

If you installed the package, you can also type:

```bash
qa-sentinel
```

## 3. Test a different web page (HTTP smoke)

```bash
python -m qa_sentinel_agent.run_smoke --url https://example.com
```

Tip: the title and heading checks look for `Books to Scrape - Sandbox` and
`All products`. On a different site those two checks will usually say `[FAIL]`
even if the site is up. That is expected - the HTTP status check still tells
you whether the page loaded.

## 4. Run browser app tests (login / cart / drag-drop / UI actions)

```bash
python -m qa_sentinel_agent.run_smoke --mode app --scenario saucedemo_login_cart
python -m qa_sentinel_agent.run_smoke --mode app --scenario the_internet_drag_drop
python -m qa_sentinel_agent.run_smoke --mode app --scenario todomvc_add_complete
```

Scenarios:
- `saucedemo_login_cart` - logs into https://www.saucedemo.com, verifies inventory, adds item to cart.
- `the_internet_drag_drop` - drags column A onto B on https://the-internet.herokuapp.com/drag_and_drop.
- `todomvc_add_complete` - adds/completes/filters todos on https://demo.playwright.dev/todomvc.

Add `--headed` to watch the browser, or `--timeout-ms 30000` to increase timeouts.

## 5. Send the report to Slack (optional)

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

## 6. Use it from Python code

```python
import json
from qa_sentinel_agent.agent import run_site_smoke_check, run_app_test

http_result = json.loads(run_site_smoke_check())
print(http_result["report"]["passed"])

app_result = json.loads(run_app_test("saucedemo_login_cart"))
print(app_result["report"]["passed"])
print(app_result["text"])
```

`run_site_smoke_check` inputs: `url`, `post_to_slack`, `channel_id`.
`run_app_test` inputs: `scenario`, `headed`, `timeout_ms`, `post_to_slack`, `channel_id`.

## 7. What the HTTP checks mean

| Check | What it asks |
|-------|--------------|
| `http_status` | Did the page answer with HTTP 200 (all good)? |
| `html_content` | Is it a real HTML page (`text/html`)? |
| `page_title` | Does the `<title>` contain `Books to Scrape - Sandbox`? |
| `main_heading` | Does an `<h1>` contain `All products`? |
| `navigation_links` | Are there at least 10 links on the page? |

The report shows `[PASS]` or `[FAIL]` for each check plus how long it took.

## 8. Troubleshooting

- **`[FAIL] http_status: HTTP 404`** - the page does not exist. Check the URL.
- **SSL certificate error** - your computer's certificate store is missing a
  root certificate; update Python/certificates or use a URL your machine trusts.
- **`SLACK_BOT_TOKEN or channel is not configured`** - set the two environment
  variables from step 5, and make sure the bot is a member of the channel.
- **`invalid_auth` from Slack** - the bot token is wrong or expired.
- **`Playwright is not available`** - install browser deps: `pip install ".[browser]"` then `python -m playwright install chromium`.
- **App test fails on timeout/selector** - the demo site may be slow/changed; rerun with `--timeout-ms 30000` or `--headed` to debug.

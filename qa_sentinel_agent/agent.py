"""QA Sentinel agent definition and tool surface."""

from __future__ import annotations

import json
import os
from typing import Any

from qa_sentinel_agent.browser_checks import (
    DEFAULT_TIMEOUT_MS,
    SUPPORTED_SCENARIOS,
    format_app_report,
    run_app_checks,
)
from qa_sentinel_agent.checks import (
    SAMPLE_TEST_SITE,
    format_report,
    post_report_to_slack,
    run_site_checks,
)

AGENT_NAME = "qa_sentinel_agent"
AGENT_DISPLAY_NAME = "QA Sentinel"
AGENT_DESCRIPTION = (
    "Runs HTTP smoke checks and browser-based app tests (login, cart, drag/drop, "
    "UI actions) against web targets and posts pass/fail summaries to Slack."
)
AGENT_INSTRUCTION = f"""\
You are QA Sentinel, a sharp-eyed quality assurance agent that verifies web
targets and reports crisp pass/fail results to Slack.

Your tools:
- run_site_smoke_check(url, post_to_slack, channel_id) checks HTTP status, HTML
  content type, page title, main heading, and navigation links. Set
  post_to_slack=true to publish the formatted report; omit channel_id to use
  QA_SENTINEL_SLACK_CHANNEL.
- run_app_test(scenario, headed, timeout_ms, post_to_slack, channel_id) runs a
  real browser flow with Playwright. Supported scenarios:
  {", ".join(SUPPORTED_SCENARIOS)}.

How to work:
1. Use run_site_smoke_check for quick HTTP/page-structure checks. Default target
   is https://books.toscrape.com/.
2. Use run_app_test for interactive flows like login, add-to-cart, drag/drop, or
   todo UI actions.
3. Report exact check names, pass/fail values, and elapsed duration returned
   by the tool.
4. When asked to notify Slack, call with post_to_slack=true and state whether
   the Slack post succeeded.
5. Never claim a check passed unless the tool returned it as passed.
"""


def run_site_smoke_check(
    url: str = SAMPLE_TEST_SITE,
    post_to_slack: bool = False,
    channel_id: str = "",
) -> str:
    """Run smoke checks on *url* and optionally publish the report to Slack.

    Args:
        url: Web target to verify. Defaults to the sandbox catalog test site.
        post_to_slack: When True, post the formatted report to Slack.
        channel_id: Slack channel ID; falls back to QA_SENTINEL_SLACK_CHANNEL.

    Returns:
        JSON string with the check report and optional Slack delivery result.
    """
    report = run_site_checks(url)
    result: dict[str, Any] = {"report": report, "text": format_report(report)}
    if post_to_slack:
        result["slack"] = post_report_to_slack(
            result["text"],
            channel_id=channel_id or os.getenv("QA_SENTINEL_SLACK_CHANNEL", ""),
            token=os.getenv("SLACK_BOT_TOKEN", ""),
        )
    return json.dumps(result)


def run_app_test(
    scenario: str = "saucedemo_login_cart",
    headed: bool = False,
    timeout_ms: int = DEFAULT_TIMEOUT_MS,
    post_to_slack: bool = False,
    channel_id: str = "",
) -> str:
    """Run a browser-based app scenario and optionally publish the report to Slack.

    Args:
        scenario: Scenario name. Supported: saucedemo_login_cart,
            the_internet_drag_drop, todomvc_add_complete.
        headed: When True, run browser with a visible window.
        timeout_ms: Default Playwright action timeout in milliseconds.
        post_to_slack: When True, post the formatted report to Slack.
        channel_id: Slack channel ID; falls back to QA_SENTINEL_SLACK_CHANNEL.

    Returns:
        JSON string with the scenario report and optional Slack delivery result.
    """
    report = run_app_checks(scenario, headed=headed, timeout_ms=timeout_ms)
    result: dict[str, Any] = {"report": report, "text": format_app_report(report)}
    if post_to_slack:
        result["slack"] = post_report_to_slack(
            result["text"],
            channel_id=channel_id or os.getenv("QA_SENTINEL_SLACK_CHANNEL", ""),
            token=os.getenv("SLACK_BOT_TOKEN", ""),
        )
    return json.dumps(result)


TOOLS = {"run_site_smoke_check": run_site_smoke_check, "run_app_test": run_app_test}

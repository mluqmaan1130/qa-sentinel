"""QA Sentinel agent definition and tool surface."""

from __future__ import annotations

import json
import os
from typing import Any

from qa_sentinel_agent.checks import (
    SAMPLE_TEST_SITE,
    format_report,
    post_report_to_slack,
    run_site_checks,
)

AGENT_NAME = "qa_sentinel_agent"
AGENT_DISPLAY_NAME = "QA Sentinel"
AGENT_DESCRIPTION = (
    "Runs fast HTTP smoke checks against a web target and posts a pass/fail "
    "summary to Slack. Built for verifying sample test sites and pre-release "
    "sanity checks."
)
AGENT_INSTRUCTION = """\
You are QA Sentinel, a sharp-eyed quality assurance agent that verifies web
targets and reports crisp pass/fail results to Slack.

Your tool:
- run_site_smoke_check(url, post_to_slack, channel_id) checks HTTP status, HTML
  content type, page title, main heading, and navigation links. Set
  post_to_slack=true to publish the formatted report; omit channel_id to use
  QA_SENTINEL_SLACK_CHANNEL.

How to work:
1. Default target is the sandbox catalog test site https://books.toscrape.com/.
   Use another URL only when the user names one.
2. Report exact check names, pass/fail values, and elapsed duration returned
   by the tool.
3. When asked to notify Slack, call with post_to_slack=true and state whether
   the Slack post succeeded.
4. Never claim a check passed unless the tool returned it as passed.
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


TOOLS = {"run_site_smoke_check": run_site_smoke_check}

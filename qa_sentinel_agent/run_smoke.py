"""Run QA Sentinel checks locally, optionally posting to Slack."""

from __future__ import annotations

import argparse
import json
import os
import sys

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


def main() -> int:
    parser = argparse.ArgumentParser(description="QA Sentinel checks")
    parser.add_argument("--mode", choices=("http", "app"), default="http")
    parser.add_argument(
        "--url", default=SAMPLE_TEST_SITE, help="Target URL for --mode http"
    )
    parser.add_argument(
        "--scenario",
        choices=SUPPORTED_SCENARIOS,
        default=SUPPORTED_SCENARIOS[0],
        help="Scenario for --mode app",
    )
    parser.add_argument(
        "--headed", action="store_true", help="Run browser headed (app mode)"
    )
    parser.add_argument(
        "--timeout-ms",
        type=int,
        default=DEFAULT_TIMEOUT_MS,
        help="Playwright timeout in ms (app mode)",
    )
    parser.add_argument("--post-to-slack", action="store_true")
    parser.add_argument("--channel", default="")
    args = parser.parse_args()

    if args.mode == "app":
        report = run_app_checks(args.scenario, headed=args.headed, timeout_ms=args.timeout_ms)
        text = format_app_report(report)
    else:
        report = run_site_checks(args.url)
        text = format_report(report)

    sys.stdout.write(text + "\n")

    if args.post_to_slack:
        result = post_report_to_slack(
            text,
            channel_id=args.channel or os.getenv("QA_SENTINEL_SLACK_CHANNEL", ""),
            token=os.getenv("SLACK_BOT_TOKEN", ""),
        )
        sys.stdout.write("Slack: " + json.dumps(result) + "\n")

    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Run QA Sentinel smoke checks locally, optionally posting to Slack."""

from __future__ import annotations

import argparse
import json
import os
import sys

from qa_sentinel_agent.checks import (
    SAMPLE_TEST_SITE,
    format_report,
    post_report_to_slack,
    run_site_checks,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="QA Sentinel smoke check")
    parser.add_argument("--url", default=SAMPLE_TEST_SITE)
    parser.add_argument("--post-to-slack", action="store_true")
    parser.add_argument("--channel", default="")
    args = parser.parse_args()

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

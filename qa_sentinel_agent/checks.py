"""HTTP smoke checks and Slack reporting for QA Sentinel."""

from __future__ import annotations

import time
from html.parser import HTMLParser
from typing import Any

import requests

SAMPLE_TEST_SITE = "https://books.toscrape.com/"
DEFAULT_EXPECTED_TITLE = "Books to Scrape - Sandbox"
DEFAULT_EXPECTED_HEADING = "All products"
DEFAULT_MIN_LINKS = 10
DEFAULT_TIMEOUT_SECONDS = 10
SLACK_POST_URL = "https://slack.com/api/chat.postMessage"


class _PageSignals(HTMLParser):
    """Extract the title, h1 headings, and anchor count from an HTML page."""

    def __init__(self) -> None:
        super().__init__()
        self.title = ""
        self.headings: list[str] = []
        self.links = 0
        self._active_tag = ""
        self._buffer: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("title", "h1"):
            self._active_tag = tag
            self._buffer = []
        elif tag == "a":
            self.links += 1

    def handle_data(self, data: str) -> None:
        if self._active_tag:
            self._buffer.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == self._active_tag:
            text = " ".join("".join(self._buffer).split())
            if tag == "title":
                self.title = text
            else:
                self.headings.append(text)
            self._active_tag = ""
            self._buffer = []


def _check(name: str, passed: bool, detail: str) -> dict[str, Any]:
    return {"name": name, "passed": passed, "detail": detail}


def run_site_checks(
    url: str = SAMPLE_TEST_SITE,
    *,
    expected_title: str = DEFAULT_EXPECTED_TITLE,
    expected_heading: str = DEFAULT_EXPECTED_HEADING,
    min_links: int = DEFAULT_MIN_LINKS,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Run five smoke checks on *url* and return a JSON-serialisable report."""
    started = time.monotonic()
    checks: list[dict[str, Any]] = []
    error = ""

    try:
        response = requests.get(url, timeout=timeout)
        status = response.status_code
        content_type = response.headers.get("Content-Type", "")
        checks.append(_check("http_status", status == 200, f"HTTP {status}"))
        checks.append(
            _check(
                "html_content",
                "text/html" in content_type.lower(),
                content_type or "missing Content-Type",
            )
        )

        signals = _PageSignals()
        signals.feed(response.text)
        if expected_title:
            checks.append(
                _check(
                    "page_title",
                    expected_title in signals.title,
                    signals.title or "missing <title>",
                )
            )
        if expected_heading:
            checks.append(
                _check(
                    "main_heading",
                    any(expected_heading in h for h in signals.headings),
                    ", ".join(signals.headings) or "missing <h1>",
                )
            )
        checks.append(
            _check(
                "navigation_links",
                signals.links >= min_links,
                f"{signals.links} links (minimum {min_links})",
            )
        )
    except requests.RequestException as exc:
        error = f"{type(exc).__name__}: {exc}"
        checks.append(_check("http_status", False, error))

    return {
        "url": url,
        "passed": bool(checks) and all(c["passed"] for c in checks) and not error,
        "duration_ms": round((time.monotonic() - started) * 1000),
        "checks": checks,
        "error": error,
    }


def format_report(report: dict[str, Any]) -> str:
    """Render a compact Slack text summary of a smoke-check report."""
    verdict = "PASS" if report["passed"] else "FAIL"
    lines = [
        f"*QA Sentinel Smoke Report - {verdict}*",
        f"URL: {report['url']} | Duration: {report['duration_ms']} ms",
    ]
    for check in report["checks"]:
        tag = "PASS" if check["passed"] else "FAIL"
        lines.append(f"[{tag}] {check['name']}: {check['detail']}")
    return "\n".join(lines)


def post_report_to_slack(
    text: str,
    *,
    channel_id: str,
    token: str,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Post *text* to a Slack channel via chat.postMessage."""
    if not token or not channel_id:
        return {"ok": False, "error": "SLACK_BOT_TOKEN or channel is not configured"}
    try:
        response = requests.post(
            SLACK_POST_URL,
            headers={"Authorization": f"Bearer {token}"},
            json={"channel": channel_id, "text": text},
            timeout=timeout,
        )
        payload = response.json()
    except (requests.RequestException, ValueError) as exc:
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
    if not payload.get("ok"):
        return {"ok": False, "error": str(payload.get("error", "unknown Slack error"))}
    return {"ok": True, "channel": channel_id, "ts": payload.get("ts", "")}

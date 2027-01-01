"""Browser-based app smoke checks for QA Sentinel."""

from __future__ import annotations

import re
import time
from typing import Any, Callable

SAUCEDEMO_URL = "https://www.saucedemo.com/"
THE_INTERNET_DRAG_DROP_URL = "https://the-internet.herokuapp.com/drag_and_drop"
TODO_MVC_URL = "https://demo.playwright.dev/todomvc/"
DEFAULT_TIMEOUT_MS = 15000
SUPPORTED_SCENARIOS = ("saucedemo_login_cart", "the_internet_drag_drop", "todomvc_add_complete")


def _check(name: str, passed: bool, detail: str) -> dict[str, Any]:
    return {"name": name, "passed": passed, "detail": detail}


def _short_error(exc: Exception) -> str:
    lines = [line.strip() for line in str(exc).strip().splitlines() if line.strip()]
    if isinstance(exc, AssertionError) and lines:
        summary: list[str] = []
        for line in lines:
            if line.startswith(("Call log:", "Aria snapshot:")) or len(summary) == 2:
                break
            summary.append(line)
        return "AssertionError: " + " | ".join(summary)
    first_line = lines[0] if lines else ""
    return f"{type(exc).__name__}: {first_line}" if first_line else type(exc).__name__


def _step(checks: list[dict[str, Any]], name: str, action: Callable[[], str]) -> bool:
    try:
        detail = action()
    except Exception as exc:
        checks.append(_check(name, False, _short_error(exc)))
        return False
    checks.append(_check(name, True, detail or "ok"))
    return True


def _run_steps(
    checks: list[dict[str, Any]],
    steps: list[tuple[str, Callable[[], str]]],
) -> None:
    for name, action in steps:
        if not _step(checks, name, action):
            break


def _run_saucedemo_login_cart(
    page: Any, checks: list[dict[str, Any]], timeout_ms: int
) -> None:
    from playwright.sync_api import expect

    def page_load() -> str:
        page.goto(SAUCEDEMO_URL, wait_until="domcontentloaded")
        expect(page.locator("#login-button")).to_be_visible(timeout=timeout_ms)
        return f"url={page.url}"

    def login() -> str:
        page.locator("#user-name").fill("standard_user")
        page.locator("#password").fill("secret_sauce")
        page.locator("#login-button").click()
        expect(page).to_have_url(re.compile(r"/inventory\.html$"), timeout=timeout_ms)
        return f"url={page.url}"

    def inventory_visible() -> str:
        items = page.locator(".inventory_item")
        expect(items).not_to_have_count(0, timeout=timeout_ms)
        return f"{items.count()} items"

    def add_to_cart() -> str:
        page.locator(".inventory_item").nth(0).locator("button").click()
        badge = page.locator(".shopping_cart_badge")
        expect(badge).to_have_text("1", timeout=timeout_ms)
        return "badge=1"

    def cart_contents() -> str:
        page.locator(".shopping_cart_badge").click()
        expect(page).to_have_url(re.compile(r"/cart\.html$"), timeout=timeout_ms)
        items = page.locator(".cart_item")
        expect(items).to_have_count(1, timeout=timeout_ms)
        return f"{items.count()} items"

    _run_steps(
        checks,
        [
            ("page_load", page_load),
            ("login", login),
            ("inventory_visible", inventory_visible),
            ("add_to_cart", add_to_cart),
            ("cart_contents", cart_contents),
        ],
    )


def _run_the_internet_drag_drop(
    page: Any, checks: list[dict[str, Any]], timeout_ms: int
) -> None:
    from playwright.sync_api import expect

    source = page.locator("#column-a")
    target = page.locator("#column-b")

    def page_load() -> str:
        page.goto(THE_INTERNET_DRAG_DROP_URL, wait_until="domcontentloaded")
        expect(source).to_be_visible(timeout=timeout_ms)
        return f"url={page.url}"

    def initial_state() -> str:
        expect(source).to_have_text("A", timeout=timeout_ms)
        expect(target).to_have_text("B", timeout=timeout_ms)
        return "A=A B=B"

    def drag_drop() -> str:
        source.drag_to(target)
        expect(source).to_have_text("B", timeout=timeout_ms)
        expect(target).to_have_text("A", timeout=timeout_ms)
        return "A=B B=A"

    _run_steps(
        checks,
        [("page_load", page_load), ("initial_state", initial_state), ("drag_drop", drag_drop)],
    )


def _run_todomvc_add_complete(
    page: Any, checks: list[dict[str, Any]], timeout_ms: int
) -> None:
    from playwright.sync_api import expect

    new_todo = page.get_by_placeholder("What needs to be done?")
    items = page.get_by_test_id("todo-item")

    def page_load() -> str:
        page.goto(TODO_MVC_URL, wait_until="domcontentloaded")
        expect(new_todo).to_be_visible(timeout=timeout_ms)
        return f"url={page.url}"

    def add_items() -> str:
        new_todo.fill("Buy milk")
        new_todo.press("Enter")
        new_todo.fill("Write tests")
        new_todo.press("Enter")
        expect(items).to_have_count(2, timeout=timeout_ms)
        return f"{items.count()} items"

    def complete_item() -> str:
        items.nth(0).get_by_role("checkbox").check()
        completed = page.locator(".todo-list li.completed")
        expect(completed).to_have_count(1, timeout=timeout_ms)
        return f"{completed.count()} completed"

    def filter_active() -> str:
        page.get_by_role("link", name="Active").click()
        expect(items).to_have_count(1, timeout=timeout_ms)
        expect(items.first).to_contain_text("Write tests", timeout=timeout_ms)
        return f"{items.count()} active"

    _run_steps(
        checks,
        [
            ("page_load", page_load),
            ("add_items", add_items),
            ("complete_item", complete_item),
            ("filter_active", filter_active),
        ],
    )


_SCENARIOS = {
    "saucedemo_login_cart": _run_saucedemo_login_cart,
    "the_internet_drag_drop": _run_the_internet_drag_drop,
    "todomvc_add_complete": _run_todomvc_add_complete,
}


def run_app_checks(
    scenario: str = "saucedemo_login_cart",
    *,
    headed: bool = False,
    timeout_ms: int = DEFAULT_TIMEOUT_MS,
) -> dict[str, Any]:
    """Run a browser-based app scenario and return a JSON-serialisable report."""
    started = time.monotonic()
    checks: list[dict[str, Any]] = []
    error = ""
    final_url = ""

    def result() -> dict[str, Any]:
        passed = bool(checks) and all(check["passed"] for check in checks) and not error
        return {
            "scenario": scenario,
            "url": final_url,
            "passed": passed,
            "duration_ms": round((time.monotonic() - started) * 1000),
            "checks": checks,
            "error": error,
        }

    if scenario not in _SCENARIOS:
        error = f"unsupported scenario '{scenario}'. Supported: {', '.join(SUPPORTED_SCENARIOS)}"
        return result()
    if timeout_ms <= 0:
        error = f"timeout_ms must be positive, got {timeout_ms}"
        return result()
    try:
        from playwright.sync_api import sync_playwright
    except Exception as exc:
        error = f"Playwright is not available: {_short_error(exc)}"
        return result()

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=not headed, channel="chromium")
            try:
                context = browser.new_context()
                context.set_default_timeout(timeout_ms)
                context.set_default_navigation_timeout(timeout_ms)
                page = context.new_page()
                try:
                    _SCENARIOS[scenario](page, checks, timeout_ms)
                finally:
                    final_url = page.url
            finally:
                try:
                    browser.close()
                except Exception:
                    pass
    except Exception as exc:
        error = _short_error(exc)

    return result()


def format_app_report(report: dict[str, Any]) -> str:
    verdict = "PASS" if report["passed"] else "FAIL"
    lines = [
        f"*QA Sentinel App Test Report - {verdict}*",
        f"Scenario: {report['scenario']} | URL: {report.get('url', '')} | Duration: {report['duration_ms']} ms",
    ]
    for check in report["checks"]:
        tag = "PASS" if check["passed"] else "FAIL"
        lines.append(f"[{tag}] {check['name']}: {check['detail']}")
    if report.get("error"):
        lines.append(f"[ERROR] {report['error']}")
    return "\n".join(lines)

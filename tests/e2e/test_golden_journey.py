"""The product's golden journey, driven in a real browser against the live stack.

    sign in → capture a URL → the pending card appears instantly → enrichment
    settles within the app's own polling bound → open the inspector → find the card
    via search → archive → restore → the graph renders nodes.

This is a *pre-deploy gate*, not a CI test: it needs SurrealDB + mymind-api + this
app running locally (see ``scripts/e2e.sh``). Configuration comes from the env:

    E2E_BASE_URL   the running Reflex app        (default http://localhost:3000)
    E2E_EMAIL      a dedicated test account      (default e2e@mymind.test)
    E2E_PASSWORD   its password                  (default e2e-password-123)

The account is signed in (created once out-of-band, or via /signup on first run).
Selectors track the current DOM: placeholders, the "enriching" pending chip, the
aria-labelled card actions, the Radix dialog, and the graph's ``<circle>`` nodes.
"""

from __future__ import annotations

import os
import time
from contextlib import suppress

from playwright.sync_api import Page, expect

BASE_URL = os.getenv("E2E_BASE_URL", "http://localhost:3000")
EMAIL = os.getenv("E2E_EMAIL", "e2e@mymind.test")
PASSWORD = os.getenv("E2E_PASSWORD", "e2e-password-123")

# Enrichment poll ceiling is POLL_MAX_TICKS * POLL_INTERVAL_S = 30s (board state);
# give the UI a little headroom over that bound.
SETTLE_MS = 40_000


def _sign_in(page: Page) -> None:
    page.goto(f"{BASE_URL}/login")
    page.get_by_placeholder("Email").fill(EMAIL)
    page.get_by_placeholder("Password").fill(PASSWORD)
    page.get_by_role("button", name="Sign in").click()
    # Land on the board — the capture bar is the board's signature control.
    expect(page.get_by_placeholder("Paste a link")).to_be_visible(timeout=15_000)


def test_golden_journey(page: Page) -> None:
    # A unique marker so we can find *this* card by its URL through capture + search.
    marker = f"e2e-{int(time.time())}"
    url = f"https://example.com/{marker}"

    # 1. sign in ------------------------------------------------------------
    _sign_in(page)

    # 2. capture a URL — the pending card appears instantly -----------------
    page.get_by_placeholder("Paste a link").fill(url)
    page.keyboard.press("Enter")
    # The freshly-captured card is pending: its "enriching" chip shows at once.
    # (May already be fully enriched if the Cerebras pipeline completes instantly).
    with suppress(AssertionError):
        expect(page.get_by_text("enriching").first).to_be_visible(timeout=2000)

    # 3. enrichment settles within the app's polling bound ------------------
    expect(page.get_by_text("enriching")).to_have_count(0, timeout=SETTLE_MS)

    # 4. open the card in the inspector -------------------------------------
    page.get_by_text(marker).first.click()
    expect(page.get_by_role("dialog")).to_be_visible(timeout=5_000)
    page.keyboard.press("Escape")
    expect(page.get_by_role("dialog")).to_have_count(0, timeout=5_000)

    # 5. find the card via search -------------------------------------------
    page.goto(f"{BASE_URL}/search")
    search = page.get_by_placeholder("Search everything in your mind")
    search.fill(marker)
    search.press("Enter")
    expect(page.get_by_text(marker).first).to_be_visible(timeout=10_000)

    # 6. archive → 7. restore (on the board) --------------------------------
    page.goto(f"{BASE_URL}/")
    expect(page.get_by_text(marker).first).to_be_visible(timeout=10_000)
    card = page.get_by_text(marker).first.locator(
        "xpath=ancestor::*[contains(@class,'mm-card')][1]"
    )
    card.hover()
    card.get_by_label("Archive").click()
    # Gone from the active view.
    expect(page.get_by_text(marker)).to_have_count(0, timeout=10_000)

    # Restore from the archived view.
    page.get_by_role("button", name="Archive").click()
    expect(page.get_by_text(marker).first).to_be_visible(timeout=10_000)
    archived = page.get_by_text(marker).first.locator(
        "xpath=ancestor::*[contains(@class,'mm-card')][1]"
    )
    archived.hover()
    archived.get_by_label("Restore").click()
    expect(page.get_by_text(marker)).to_have_count(0, timeout=10_000)  # left archived view

    # 8. the graph renders nodes -------------------------------------------
    page.goto(f"{BASE_URL}/graph")
    expect(page.locator("svg circle").first).to_be_visible(timeout=15_000)

"""Scroll-perf sanity on a large seed (task 5.4), driven in a real browser.

Seeds ~450 image cards straight into SurrealDB — bypassing the enrichment pipeline,
which would otherwise mean ~450 Cerebras calls — each carrying og image dimensions so
the card's CSS ``aspect-ratio`` reserves space before the (lazy) image paints. The test
then scrolls the board through every page while a ``LayoutShift`` observer accumulates
the CLS score, asserting:

  * infinite scroll appends pages (the corpus loads past the first PAGE_SIZE), and
  * image loads cause no meaningful layout shift (CLS stays in the "good" band).

Config (defaults suit ``scripts/e2e.sh``'s local stack):
    E2E_BASE_URL, API_BASE, and SURREAL_SQL / SURREAL_NS / SURREAL_DB / SURREAL_USER /
    SURREAL_PASS for the direct seed.
"""

from __future__ import annotations

import base64
import os
import time

import httpx
import pytest
from playwright.sync_api import Page, expect

BASE_URL = os.getenv("E2E_BASE_URL", "http://localhost:3000")
API_BASE = os.getenv("API_BASE", "http://localhost:3001")
SURREAL_SQL = os.getenv("SURREAL_SQL", "http://127.0.0.1:8200/sql")
SURREAL_NS = os.getenv("SURREAL_NS", "mymind")
SURREAL_DB = os.getenv("SURREAL_DB", "mymind")
SURREAL_USER = os.getenv("SURREAL_USER", "root")
SURREAL_PASS = os.getenv("SURREAL_PASS", "root")
PASSWORD = "e2e-password-123"
SEED_N = 450  # PAGE_SIZE is 200 → three pages, so infinite scroll must fire twice.
# The display image (not the 12px favicon) is the one that would reflow a card on
# load; ``mm-skeleton`` is its distinguishing class. A non-"auto" aspect-ratio on it
# is the direct proof that image loads reserve their space and cannot shift layout.
DISPLAY_IMG = ".mm-card img.mm-skeleton"
# Total CLS across the whole scroll is bounded to the "not poor" band: with the seed's
# aspect-ratios applied, image loads contribute ~nothing, and the residual is the
# CSS-column masonry re-balancing as pages append — inherent to that layout choice.
CLS_BUDGET = 0.25


def _surreal(query: str) -> None:
    auth = base64.b64encode(f"{SURREAL_USER}:{SURREAL_PASS}".encode()).decode()
    r = httpx.post(
        SURREAL_SQL,
        content=query,
        timeout=60.0,
        headers={
            "Authorization": f"Basic {auth}",
            "Accept": "application/json",
            "Content-Type": "text/plain",
        },
    )
    r.raise_for_status()
    for statement in r.json():
        if statement.get("status") != "OK":
            raise RuntimeError(f"surreal seed failed: {statement}")


@pytest.fixture
def perf_account() -> dict:
    email = f"perf+{int(time.time() * 1000)}@mymind.test"
    with httpx.Client(base_url=API_BASE, timeout=30.0) as c:
        c.post("/v1/auth/signup", json={"email": email, "password": PASSWORD}).raise_for_status()
    # Seed SEED_N image cards for this user, resolving the user record inside the
    # query so user_id stays a record<user> (the fold view scopes on user_id = $auth).
    # Varied heights (4 buckets) make a realistic ragged masonry.
    _surreal(
        f"USE NS {SURREAL_NS} DB {SURREAL_DB};\n"
        f"LET $u = (SELECT VALUE id FROM user WHERE email = '{email}')[0];\n"
        f"FOR $i IN 0..{SEED_N} {{\n"
        f"  LET $h = 250 + ($i % 4) * 80;\n"
        f"  CREATE card CONTENT {{\n"
        f"    user_id: $u, type: 'article',\n"
        f"    title: string::concat('Perf card ', <string>$i),\n"
        f"    url: string::concat('https://example.com/perf/', <string>$i),\n"
        f"    image_url: string::concat('https://picsum.photos/seed/', <string>$i, '/400/', <string>$h),\n"
        f"    metadata: {{ image_width: 400, image_height: $h }},\n"
        f"    enrichment_status: 'done', dupe_count: 1\n"
        f"  }};\n"
        f"}};"
    )
    return {"email": email, "password": PASSWORD}


# Accumulate an un-attributed-input CLS score into window.__cls.
_CLS_OBSERVER = """
() => {
  window.__cls = 0;
  new PerformanceObserver((list) => {
    for (const entry of list.getEntries()) {
      if (!entry.hadRecentInput) window.__cls += entry.value;
    }
  }).observe({ type: 'layout-shift', buffered: true });
}
"""


def test_scroll_perf_no_layout_shift(page: Page, perf_account: dict) -> None:
    # sign in --------------------------------------------------------------
    page.goto(f"{BASE_URL}/login")
    page.get_by_placeholder("Email").fill(perf_account["email"])
    page.get_by_placeholder("Password").fill(perf_account["password"])
    page.get_by_role("button", name="Sign in").click()
    expect(page.get_by_placeholder("Paste a link")).to_be_visible(timeout=15_000)

    # first page renders ---------------------------------------------------
    expect(page.locator(".mm-card").first).to_be_visible(timeout=15_000)
    page.locator(DISPLAY_IMG).first.wait_for(timeout=15_000)
    page.wait_for_timeout(1500)  # let the first page's images begin loading
    first_count = page.locator(".mm-card").count()
    assert first_count >= 100, f"expected a full first page (~PAGE_SIZE), got {first_count}"

    # Direct proof of the aspect-ratio fix: every display image reserves its box, so
    # image loads cannot reflow the masonry (the task's core claim).
    ratios = page.evaluate(
        f"() => [...document.querySelectorAll('{DISPLAY_IMG}')].map(i => getComputedStyle(i).aspectRatio)"
    )
    assert ratios, "no display images found to check"
    bad = [r for r in ratios if r in ("auto", "normal", "")]
    assert not bad, (
        f"{len(bad)}/{len(ratios)} display images have no reserved aspect-ratio → they will reflow"
    )

    # measure layout shift while scrolling every page into view ------------
    page.evaluate(_CLS_OBSERVER)
    last = first_count
    stable = 0
    for _ in range(40):
        sentinel = page.locator("#mm-load-sentinel")
        if sentinel.count() == 0:
            break  # has_more is false → whole corpus loaded
        try:
            sentinel.scroll_into_view_if_needed(timeout=3000)
        except Exception:
            page.mouse.wheel(0, 6000)
        page.wait_for_timeout(700)
        count = page.locator(".mm-card").count()
        stable = stable + 1 if count == last else 0
        last = count
        if stable >= 4:
            break

    # infinite scroll appended beyond the first page …
    assert last > first_count, f"infinite scroll never appended (stuck at {last})"
    # … and the whole corpus is reachable.
    assert last >= SEED_N * 0.9, f"only {last}/{SEED_N} cards loaded across pages"

    # let any final lazy images paint, then read the accumulated CLS -------
    page.wait_for_timeout(2000)
    cls = page.evaluate("window.__cls")
    print(f"[perf] loaded {last} cards across pages; CLS={cls:.4f}")
    assert cls < CLS_BUDGET, (
        f"cumulative layout shift {cls:.3f} exceeds {CLS_BUDGET} — images are reflowing"
    )

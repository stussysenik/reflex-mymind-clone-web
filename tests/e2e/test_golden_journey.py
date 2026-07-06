"""The product's golden journeys, driven in a real browser against the live stack.

Two journeys, each on its own throwaway account so the board starts empty and
every assertion is unambiguous:

  golden    sign in → capture a URL → the pending card appears → enrichment settles
            → open the inspector → find it via search → archive → restore → the graph
            renders nodes.
  semantic  seed two related notes → search by *meaning* (no shared substring) →
            open → the related rail populates → weave → the woven note lands on the board.

These are *pre-deploy gates*, not CI tests: they need SurrealDB + mymind-api + this
app running locally (see ``scripts/e2e.sh``). Configuration comes from the env:

    E2E_BASE_URL   the running Reflex app        (default http://localhost:3000)
    API_BASE       the mymind-api                (default http://localhost:3001)

Enrichment rewrites titles and summarizes content, so a raw capture marker survives
in neither — identity is therefore resolved from the API (the enriched title of the
one card in a fresh account), never from a locally-chosen string.
"""

from __future__ import annotations

import os
import time
from contextlib import suppress

import httpx
import pytest
from playwright.sync_api import Page, expect

BASE_URL = os.getenv("E2E_BASE_URL", "http://localhost:3000")
API_BASE = os.getenv("API_BASE", "http://localhost:3001")
PASSWORD = "e2e-password-123"

# Enrichment poll ceiling is POLL_MAX_TICKS * POLL_INTERVAL_S = 30s (board state);
# give the UI a little headroom over that bound.
SETTLE_MS = 40_000


# --------------------------------------------------------------------------- #
# Fixtures & API helpers
# --------------------------------------------------------------------------- #
@pytest.fixture
def account() -> dict:
    """A fresh, isolated account (unique email) minted through the API. The browser
    signs into these same credentials, so SurrealDB's per-user scoping gives it an
    empty board plus whatever this fixture seeds."""
    email = f"e2e+{int(time.time() * 1000)}@mymind.test"
    with httpx.Client(base_url=API_BASE, timeout=30.0) as c:
        token = c.post("/v1/auth/signup", json={"email": email, "password": PASSWORD}).json()[
            "token"
        ]
    return {"email": email, "password": PASSWORD, "token": token}


def _cards(token: str) -> list[dict]:
    """Every card in the account, raw (fold off) — newest first."""
    with httpx.Client(base_url=API_BASE, timeout=30.0) as c:
        return c.get(
            "/v1/cards", headers={"authorization": f"Bearer {token}"}, params={"fold": 0}
        ).json()["cards"]


def _await_enriched(token: str, count: int, timeout: float = 90.0) -> list[dict]:
    """Poll until ``count`` cards report enrichment_status='done' (embeddings are
    written here) and return them."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        done = [x for x in _cards(token) if x.get("enrichment_status") == "done"]
        if len(done) >= count:
            return done
        time.sleep(3)
    raise AssertionError(
        f"only {len(done)}/{count} cards enriched in {timeout}s — is Cerebras reachable?"
    )


def _sign_in(page: Page, account: dict) -> None:
    page.goto(f"{BASE_URL}/login")
    page.get_by_placeholder("Email").fill(account["email"])
    page.get_by_placeholder("Password").fill(account["password"])
    page.get_by_role("button", name="Sign in").click()
    # Land on the board — the capture bar is the board's signature control.
    expect(page.get_by_placeholder("Paste a link")).to_be_visible(timeout=15_000)


# --------------------------------------------------------------------------- #
# Golden journey: capture → enrich → open → search → archive/restore → graph.
# --------------------------------------------------------------------------- #
def test_golden_journey(page: Page, account: dict) -> None:
    url = f"https://example.com/{int(time.time())}"

    # 1. sign in ------------------------------------------------------------
    _sign_in(page, account)

    # 2. capture a URL — the pending card appears instantly -----------------
    page.get_by_placeholder("Paste a link").fill(url)
    page.keyboard.press("Enter")
    # The freshly-captured card is pending: its "enriching" chip shows at once.
    # (May already be fully enriched if the pipeline completes instantly.)
    with suppress(AssertionError):
        expect(page.get_by_text("enriching").first).to_be_visible(timeout=2000)

    # 3. enrichment settles within the app's polling bound ------------------
    expect(page.get_by_text("enriching")).to_have_count(0, timeout=SETTLE_MS)

    # Identity: enrichment rewrote the title/summary, so resolve the one card's
    # enriched title from the API and drive the browser assertions off that.
    title = _await_enriched(account["token"], 1)[0]["title"]
    assert title, "captured card has no title after enrichment"

    # 4. open the card in the inspector (the only card on a fresh board) -----
    page.locator(".mm-card").first.click()
    expect(page.get_by_role("dialog")).to_be_visible(timeout=5_000)
    page.keyboard.press("Escape")
    expect(page.get_by_role("dialog")).to_have_count(0, timeout=5_000)

    # 5. find the card via search (exact title match) -----------------------
    page.goto(f"{BASE_URL}/search")
    search = page.get_by_placeholder("by meaning")
    search.fill(title)
    search.press("Enter")
    expect(page.get_by_text(title, exact=False).first).to_be_visible(timeout=10_000)

    # 6. archive → 7. restore (on the board) --------------------------------
    page.goto(f"{BASE_URL}/")
    card = page.locator(".mm-card").first
    expect(card).to_be_visible(timeout=10_000)
    card.hover()
    card.get_by_label("Archive").click()
    # Gone from the active view — the board is now empty.
    expect(page.locator(".mm-card")).to_have_count(0, timeout=10_000)

    # Restore from the archived view.
    page.get_by_role("button", name="Archive").click()
    archived = page.locator(".mm-card").first
    expect(archived).to_be_visible(timeout=10_000)
    archived.hover()
    archived.get_by_label("Restore").click()
    expect(page.locator(".mm-card")).to_have_count(0, timeout=10_000)  # left archived view

    # 8. the graph renders nodes -------------------------------------------
    page.goto(f"{BASE_URL}/graph")
    expect(page.locator("svg circle").first).to_be_visible(timeout=15_000)


# --------------------------------------------------------------------------- #
# Semantic journey: search by meaning → related rail → weave → woven on board.
#
# The substrate (enrichment → embeddings → KNN) needs a small, *related* corpus,
# so we seed two topically-close notes through the API and wait for enrichment to
# settle. The by-meaning query below shares no substring with either card, so a hit
# under "By meaning" proves semantic retrieval, not text matching.
# --------------------------------------------------------------------------- #
_SEEDS = [
    (
        "Bauhaus movement",
        "The Bauhaus was a German art school founded by Walter Gropius in Weimar. "
        "It fused craft and fine arts, favouring geometric forms, primary colours "
        "and functional minimalism.",
    ),
    (
        "Grid typography",
        "Modernist grid systems and sans-serif typography defined mid-century "
        "graphic design, emphasising clarity, whitespace and rational composition.",
    ),
]
_SEMANTIC_QUERY = "school of architecture and abstract design in interwar central europe"


def _woven_ids(token: str) -> dict[str, str]:
    """id → title for every card the API tagged ``woven``."""
    return {
        x["id"]: x.get("title") or "" for x in _cards(token) if "woven" in (x.get("tags") or [])
    }


@pytest.fixture
def seeded_corpus(account: dict) -> dict:
    token = account["token"]
    h = {"authorization": f"Bearer {token}"}
    with httpx.Client(base_url=API_BASE, timeout=30.0) as c:
        for title, body in _SEEDS:
            c.post("/v1/cards/", headers=h, json={"type": "note", "title": title, "content": body})
    ids = [x["id"] for x in _await_enriched(token, len(_SEEDS))]
    # BOTH seeds must be embedded so that whichever card ranks first for the query has
    # the other as a neighbour (embeddings lag the 'done' flag under load). The test
    # then opens whatever ranks top — no assumption about which card that is, since
    # heuristic-vs-Cerebras enrichment shifts the ranking.
    with httpx.Client(base_url=API_BASE, timeout=30.0) as c:
        deadline = time.time() + 60
        while time.time() < deadline:
            if all(
                len(
                    c.get(f"/v1/cards/{i}/similar", headers=h, params={"k": 8})
                    .json()
                    .get("cards", [])
                )
                >= 1
                for i in ids
            ):
                break
            time.sleep(3)
        else:
            raise AssertionError("seed embeddings never materialized")
    return {"account": account, "token": token}


def test_semantic_related_and_weave(page: Page, seeded_corpus: dict) -> None:
    account = seeded_corpus["account"]
    token = account["token"]
    _sign_in(page, account)

    # 1. semantic search by meaning — the query shares no substring with either card,
    # so results appear only under "By meaning" (there is no "Exact" section).
    page.goto(f"{BASE_URL}/search")
    search = page.get_by_placeholder("by meaning")
    search.fill(_SEMANTIC_QUERY)
    search.press("Enter")
    expect(page.get_by_text("By meaning")).to_be_visible(timeout=15_000)

    # 2. open a by-meaning hit whose related rail populates. The rail is filled by a
    # background call (load_related) that can transiently no-op under load; both seeds
    # are embedded (each has a neighbour), so fall through to the next result if the
    # first card's rail doesn't appear.
    results = page.locator(".mm-card")
    expect(results.first).to_be_visible(timeout=10_000)
    # Let the API quiesce: the single-threaded in-process embedder (fired after a
    # prior card's enrichment settled) can briefly block similar requests, which
    # load_related would then swallow as an error.
    page.wait_for_timeout(4_000)
    related = page.get_by_text("Related", exact=True)
    opened = False
    for idx in range(min(results.count(), 3)):
        results.nth(idx).click()
        expect(page.get_by_role("dialog")).to_be_visible(timeout=5_000)
        try:
            expect(related).to_be_visible(timeout=12_000)
            opened = True
            break
        except AssertionError:
            page.keyboard.press("Escape")
            expect(page.get_by_role("dialog")).to_have_count(0, timeout=5_000)
            page.wait_for_timeout(1_500)
    assert opened, "the related rail never populated for any by-meaning result"

    # 3. weave the card + its related into a new note. Weaving is a live Cerebras
    # synthesis with NO heuristic fallback (by design), so a transient free-tier
    # rate-limit (429) leaves the inspector open and produces nothing. Retry the
    # click with backoff and confirm success against the API — the authoritative
    # record — rather than the inspector's close animation.
    before = set(_woven_ids(token))
    woven_title = ""
    for _attempt in range(3):
        page.get_by_role("button", name="Weave", exact=True).click()
        deadline = time.time() + 20
        while time.time() < deadline:
            fresh = {i: t for i, t in _woven_ids(token).items() if i not in before}
            if fresh:
                woven_title = next(iter(fresh.values()))
                break
            time.sleep(1)
        if woven_title:
            break
        time.sleep(30)  # let the per-minute Cerebras quota window recover, then retry
    assert woven_title, "no woven card appeared via the API after retrying the Weave click"
    # On success the inspector dismisses itself.
    expect(page.get_by_role("dialog")).to_have_count(0, timeout=10_000)

    # 4. the woven note lands on the board
    page.goto(f"{BASE_URL}/")
    expect(page.get_by_text(woven_title, exact=False).first).to_be_visible(timeout=15_000)


# --------------------------------------------------------------------------- #
# Dedupe truth: a planted ×5 group shows once on the board (badged ×5); the raw
# view still holds 5; archiving the canonical re-elects a new one and stays folded.
#
# Identical URLs are used deliberately: the dupe_key derives from the (normalized)
# URL, which enrichment never rewrites, so the fold is stable regardless of the
# background pipeline.
# --------------------------------------------------------------------------- #
def _fold_view(token: str, fold: bool = True) -> list[dict]:
    with httpx.Client(base_url=API_BASE, timeout=30.0) as c:
        params = {} if fold else {"fold": 0}
        return c.get(
            "/v1/cards", headers={"authorization": f"Bearer {token}"}, params=params
        ).json()["cards"]


def test_dedupe_fold_and_reelection(page: Page, account: dict) -> None:
    token = account["token"]
    h = {"authorization": f"Bearer {token}"}
    url = f"https://example.com/dupe-{int(time.time())}"

    # Plant a ×5 group: five captures of the same URL fold at write time.
    with httpx.Client(base_url=API_BASE, timeout=30.0) as c:
        for _ in range(5):
            c.post("/v1/cards/", headers=h, json={"type": "article", "url": url})

    # API truth: the active (folded) view is one canonical with dupe_count 5…
    folded = _fold_view(token)
    assert len(folded) == 1 and folded[0]["dupe_count"] == 5, folded
    # …while the raw view still holds all five.
    assert len(_fold_view(token, fold=False)) == 5

    # Board truth: exactly one card, badged ×5.
    _sign_in(page, account)
    expect(page.locator(".mm-card")).to_have_count(1, timeout=15_000)
    expect(page.get_by_title("5 copies folded")).to_be_visible(timeout=10_000)

    # Archive the canonical → the group re-elects a new canonical and stays folded.
    canonical = folded[0]["id"]
    with httpx.Client(base_url=API_BASE, timeout=30.0) as c:
        c.post(f"/v1/cards/{canonical}/archive", headers=h)
    refolded = _fold_view(token)
    assert len(refolded) == 1, refolded
    assert refolded[0]["id"] != canonical, "canonical was not re-elected"
    assert refolded[0]["dupe_count"] == 4, refolded

    page.reload()
    expect(page.locator(".mm-card")).to_have_count(1, timeout=15_000)
    expect(page.get_by_title("4 copies folded")).to_be_visible(timeout=10_000)

"""Stateless async client for the mymind-api `/v1` REST surface.

Every function is a thin wrapper over one route. No Reflex, no state — the caller
passes the bearer token and handles the typed :class:`ApiError`. This keeps the
client unit-testable in isolation and the side-effect surface tiny.
"""

from __future__ import annotations

import os
from typing import Any

import httpx
from pydantic import BaseModel, model_validator

API_BASE = os.getenv("API_BASE", "http://localhost:3001")

# Enrichment is settled once the status leaves this set.
PENDING_STATUSES = frozenset({"pending", "processing"})


class ApiError(Exception):
    """A non-2xx response (or transport failure) from the API."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(f"[{status_code}] {message}")
        self.status_code = status_code
        self.message = message

    @property
    def unauthorized(self) -> bool:
        return self.status_code == 401


def source_identity(metadata: dict[str, Any], url: str) -> tuple[str, str]:
    """Derive (domain, favicon) for a card — metadata first, URL fallback.

    Pure and empty-safe: cards without a source yield ("", "") rather than raising.
    """
    from urllib.parse import urlparse

    domain = metadata.get("domain") if isinstance(metadata, dict) else None
    favicon = metadata.get("favicon") if isinstance(metadata, dict) else None
    if url and not (isinstance(domain, str) and domain and isinstance(favicon, str) and favicon):
        try:
            parsed = urlparse(url)
            if not (isinstance(domain, str) and domain) and parsed.hostname:
                domain = parsed.hostname.removeprefix("www.")
            if not (isinstance(favicon, str) and favicon) and parsed.scheme and parsed.netloc:
                favicon = f"{parsed.scheme}://{parsed.netloc}/favicon.ico"
        except ValueError:
            pass
    return (
        domain.strip() if isinstance(domain, str) else "",
        favicon.strip() if isinstance(favicon, str) else "",
    )


def image_aspect_ratio(metadata: dict[str, Any]) -> str:
    """Return a CSS ``aspect-ratio`` string ("W / H") from scraped og image
    dimensions, or "" when they're absent or unusable. Pure and defensive: any
    non-positive or non-numeric value yields "" rather than a broken ratio."""
    if not isinstance(metadata, dict):
        return ""
    try:
        w = int(metadata.get("image_width", 0))
        h = int(metadata.get("image_height", 0))
    except (TypeError, ValueError):
        return ""
    return f"{w} / {h}" if w > 0 and h > 0 else ""


class Card(BaseModel):
    """One saved item. Optional fields default to empty — the API omits nulls."""

    id: str = ""
    user_id: str = ""
    type: str = "note"
    title: str = ""
    content: str = ""
    url: str = ""
    image_url: str = ""
    tags: list[str] = []
    metadata: dict[str, Any] = {}
    created_at: str = ""
    updated_at: str = ""
    deleted_at: str = ""
    archived_at: str = ""
    enrichment_status: str = "done"

    # Duplicate-fold size (1 = unique; N = a folded group's canonical) and semantic
    # search relevance (0 for non-search cards; 1 − cosine distance on /search hits).
    dupe_count: int = 1
    score: float = 0.0

    # Derived fields — real fields (not properties) so they serialize into the
    # frontend Var layer for `rx.foreach`/`rx.cond`. Filled by the validator below.
    domain: str = ""
    favicon: str = ""
    is_pending: bool = False
    # "W / H" when the scrape captured og image dimensions — lets the card reserve
    # space via CSS aspect-ratio so images don't shift the masonry as they load.
    image_aspect: str = ""

    @model_validator(mode="before")
    @classmethod
    def _drop_nulls(cls, data: Any) -> Any:
        # The API omits null fields; if any arrive as null, fall back to defaults.
        if isinstance(data, dict):
            return {k: v for k, v in data.items() if v is not None and k != "embedding"}
        return data

    @model_validator(mode="after")
    def _derive(self) -> Card:
        self.domain, self.favicon = source_identity(self.metadata, self.url)
        self.is_pending = self.enrichment_status in PENDING_STATUSES
        self.image_aspect = image_aspect_ratio(self.metadata)
        return self


class GraphNode(BaseModel):
    id: str = ""
    title: str = ""
    type: str = "note"

    @model_validator(mode="before")
    @classmethod
    def _drop_nulls(cls, data: Any) -> Any:
        if isinstance(data, dict):
            return {k: v for k, v in data.items() if v is not None}
        return data


class GraphEdge(BaseModel):
    in_: str = ""
    out: str = ""
    weight: float = 1.0
    # 'manual' for hand-made edges, 'semantic' for KNN-materialized ones (rendered
    # dashed + weight-scaled in the graph view).
    kind: str = "manual"

    @model_validator(mode="before")
    @classmethod
    def _alias_in(cls, data: Any) -> Any:
        # The API uses the reserved word `in` as the edge source key.
        if isinstance(data, dict) and "in" in data:
            data = {**data, "in_": data["in"]}
        return data


class GraphData(BaseModel):
    nodes: list[GraphNode] = []
    edges: list[GraphEdge] = []


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"} if token else {}


async def _request(
    method: str,
    path: str,
    *,
    token: str = "",
    json: dict[str, Any] | None = None,
    params: dict[str, Any] | None = None,
) -> Any:
    """Issue one request and return parsed JSON, raising :class:`ApiError` on failure."""
    try:
        async with httpx.AsyncClient(base_url=API_BASE, timeout=15.0) as client:
            resp = await client.request(
                method, path, headers=_auth(token), json=json, params=params
            )
    except httpx.HTTPError as exc:
        raise ApiError(0, f"network error: {exc}") from exc

    if resp.status_code >= 400:
        message = resp.text
        try:
            body = resp.json()
            message = body.get("error", message) if isinstance(body, dict) else message
        except ValueError:
            pass
        raise ApiError(resp.status_code, message)

    if not resp.content:
        return {}
    return resp.json()


# --- Auth -----------------------------------------------------------------


async def signup(email: str, password: str) -> str:
    data = await _request("POST", "/v1/auth/signup", json={"email": email, "password": password})
    return data["token"]


async def signin(email: str, password: str) -> str:
    data = await _request("POST", "/v1/auth/signin", json={"email": email, "password": password})
    return data["token"]


# --- Cards ----------------------------------------------------------------


async def list_cards(
    token: str,
    *,
    view: str = "active",
    type: str = "",
    tag: str = "",
    limit: int = 100,
    offset: int = 0,
) -> tuple[list[Card], int]:
    params: dict[str, Any] = {"view": view, "limit": limit, "offset": offset}
    if type:
        params["type"] = type
    if tag:
        params["tag"] = tag
    data = await _request("GET", "/v1/cards/", token=token, params=params)
    return [Card.model_validate(c) for c in data.get("cards", [])], int(data.get("total", 0))


async def get_card(token: str, card_id: str) -> Card:
    data = await _request("GET", f"/v1/cards/{card_id}", token=token)
    return Card.model_validate(data)


async def create_card(token: str, payload: dict[str, Any]) -> Card:
    data = await _request("POST", "/v1/cards/", token=token, json=payload)
    return Card.model_validate(data)


async def patch_card(token: str, card_id: str, payload: dict[str, Any]) -> None:
    await _request("PATCH", f"/v1/cards/{card_id}", token=token, json=payload)


async def delete_card(token: str, card_id: str) -> None:
    await _request("DELETE", f"/v1/cards/{card_id}", token=token)


async def archive_card(token: str, card_id: str) -> None:
    await _request("POST", f"/v1/cards/{card_id}/archive", token=token)


async def restore_card(token: str, card_id: str) -> None:
    await _request("POST", f"/v1/cards/{card_id}/restore", token=token)


# --- Search & graph -------------------------------------------------------


async def search(token: str, q: str) -> tuple[list[Card], list[str]]:
    """Semantic search: returns (cards, exact_ids). Cards are ranked with exact
    substring matches pinned first; ``exact_ids`` flags which are exact matches."""
    data = await _request("GET", "/v1/search/", token=token, params={"q": q})
    cards = [Card.model_validate(c) for c in data.get("cards", [])]
    exact_ids = [str(i) for i in data.get("exact_ids", [])]
    return cards, exact_ids


async def similar(token: str, card_id: str, k: int = 8) -> list[Card]:
    """The k nearest active canonical cards to this one (excludes it + its group)."""
    data = await _request("GET", f"/v1/cards/{card_id}/similar", token=token, params={"k": k})
    return [Card.model_validate(c) for c in data.get("cards", [])]


async def group(token: str, card_id: str) -> list[Card]:
    """The card's duplicate group (canonical first), for the inspector stack strip."""
    data = await _request("GET", f"/v1/cards/{card_id}/group", token=token)
    return [Card.model_validate(c) for c in data.get("cards", [])]


async def weave(token: str, card_ids: list[str], intent: str = "") -> Card:
    """Synthesize the given cards into a new woven note card and return it."""
    payload: dict[str, Any] = {"card_ids": card_ids}
    if intent:
        payload["intent"] = intent
    data = await _request("POST", "/v1/weave/", token=token, json=payload)
    return Card.model_validate(data)


async def get_graph(token: str) -> GraphData:
    data = await _request("GET", "/v1/graph/", token=token)
    return GraphData.model_validate(data)

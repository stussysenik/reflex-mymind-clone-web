"""The pure product-critical transforms, exercised with plain Python values — no
Reflex app, network, or browser:

1. capture type inference from user input
2. unknown card-type fallback (rendering data never breaks)
3. the optimistic update/rollback merge
4. deterministic graph layout
"""

from __future__ import annotations

import pytest

from reflex_mymind import api, theme
from reflex_mymind.components.atoms import label_for, meta_for
from reflex_mymind.state.board import infer_payload, prepend_card, remove_card, replace_card
from reflex_mymind.state.graph import layout_graph
from reflex_mymind.state.search import is_current, should_search


def _card(card_id: str, title: str = "") -> api.Card:
    return api.Card(id=card_id, title=title)


# --- 1. capture type inference --------------------------------------------


@pytest.mark.parametrize(
    "text,expected",
    [
        (
            "https://youtube.com/watch?v=1",
            {"type": "video", "url": "https://youtube.com/watch?v=1"},
        ),
        ("https://youtu.be/abc", {"type": "video", "url": "https://youtu.be/abc"}),
        (
            "https://open.spotify.com/track/x",
            {"type": "audio", "url": "https://open.spotify.com/track/x"},
        ),
        ("https://www.amazon.com/dp/x", {"type": "product", "url": "https://www.amazon.com/dp/x"}),
        ("http://example.com/post", {"type": "article", "url": "http://example.com/post"}),
        ("just a thought", {"type": "note", "content": "just a thought"}),
        ("  spaced note  ", {"type": "note", "content": "spaced note"}),
    ],
)
def test_infer_payload(text, expected):
    assert infer_payload(text) == expected


# --- 2. unknown card-type fallback ----------------------------------------


def test_label_for_known_type():
    assert label_for("article") == "Article"


def test_label_for_unknown_type_falls_back_to_raw_string():
    # A usable neutral label — never blank, never raising.
    assert label_for("podcast") == "podcast"


def test_meta_for_unknown_type_uses_default_meta():
    assert meta_for("podcast") == theme.DEFAULT_META
    assert meta_for("article")["label"] == "Article"


# --- 3. optimistic update / rollback merge --------------------------------


def test_replace_card_swaps_by_id_without_mutating_original():
    cards = [_card("1", "old"), _card("2")]
    out = replace_card(cards, _card("1", "new"))
    assert out[0].title == "new"
    assert out[1].id == "2"
    # the original list is the rollback snapshot — it must stay intact
    assert cards[0].title == "old"
    assert out is not cards


def test_replace_card_noop_when_id_absent():
    cards = [_card("1"), _card("2")]
    out = replace_card(cards, _card("9", "ghost"))
    assert [c.id for c in out] == ["1", "2"]


def test_remove_card_drops_by_id_and_preserves_snapshot():
    cards = [_card("1"), _card("2")]
    out = remove_card(cards, "1")
    assert [c.id for c in out] == ["2"]
    assert len(cards) == 2  # snapshot preserved for rollback
    assert out is not cards


# --- weave arrival: prepend the woven card, de-duped, non-mutating ---------


def test_prepend_card_puts_new_card_first():
    cards = [_card("1"), _card("2")]
    out = prepend_card(cards, _card("woven"))
    assert [c.id for c in out] == ["woven", "1", "2"]
    assert cards == [_card("1"), _card("2")]  # input untouched — failure path relies on this
    assert out is not cards


def test_prepend_card_dedupes_when_card_already_present():
    # A folded/re-woven card must surface exactly once, at the top.
    cards = [_card("1"), _card("woven", "stale"), _card("2")]
    out = prepend_card(cards, _card("woven", "fresh"))
    assert [c.id for c in out] == ["woven", "1", "2"]
    assert out[0].title == "fresh"


# --- search guards: min length + stale-response sequence guard (D3) --------


@pytest.mark.parametrize(
    "query,expected",
    [("", False), (" a ", False), ("ab", True), ("  hi  ", True), ("coffee", True)],
)
def test_should_search_requires_min_chars_after_strip(query, expected):
    assert should_search(query) is expected


def test_is_current_only_renders_the_latest_sequence():
    assert is_current(5, 5) is True  # response matches the latest keystroke
    assert is_current(4, 5) is False  # a newer query superseded it mid-flight


# --- 4. deterministic graph layout ----------------------------------------


def _graph(nodes, edges):
    return api.GraphData.model_validate({"nodes": nodes, "edges": edges})


def test_graph_layout_is_deterministic():
    data = _graph(
        [{"id": "a", "title": "A", "type": "note"}, {"id": "b", "title": "", "type": "article"}],
        [{"in": "a", "out": "b", "weight": 1.0}],
    )
    r1 = layout_graph(data)
    r2 = layout_graph(data)
    assert r1 == r2  # same input -> identical node positions
    assert r1["total_cards"] == 2
    assert r1["total_edges"] == 1
    assert r1["node_titles"][1] == "Untitled"  # blank title fallback


def test_graph_layout_excludes_dangling_edges():
    data = _graph([{"id": "a"}], [{"in": "a", "out": "ghost"}])
    r = layout_graph(data)
    assert r["total_edges"] == 0
    assert r["edge_x1"] == []


def test_graph_layout_empty_is_all_zeros():
    r = layout_graph(api.GraphData())
    assert r["total_cards"] == 0
    assert r["total_edges"] == 0
    assert r["node_x"] == [] and r["node_ids"] == []


def test_card_metadata_properties():
    # 1. Metadata present
    c = api.Card(
        url="https://example.com/some/path",
        metadata={"domain": "meta-domain.com", "favicon": "https://meta-domain.com/fav.png"},
    )
    assert c.domain == "meta-domain.com"
    assert c.favicon == "https://meta-domain.com/fav.png"

    # 2. URL fallback (stripping www.)
    c = api.Card(url="https://www.fallback.com/path?query=1")
    assert c.domain == "fallback.com"
    assert c.favicon == "https://www.fallback.com/favicon.ico"

    # 3. Empty-safe
    c = api.Card()
    assert c.domain == ""
    assert c.favicon == ""


def test_canvas_placement_and_drop_parsing():
    from reflex_mymind.state.canvas import default_position, parse_drop, place_cards

    # stored position wins; unplaced cards get the deterministic grid
    stored = api.Card(id="a", metadata={"canvas": {"x": 300, "y": 120}})
    fresh = api.Card(id="b", title="Fresh")
    placed = place_cards([stored, fresh])
    assert (placed[0].x, placed[0].y) == (300, 120)
    assert (placed[1].x, placed[1].y) == default_position(1)
    assert place_cards([stored, fresh]) == placed  # deterministic

    assert parse_drop("a|10|20") == ("a", 10, 20)
    assert parse_drop("a|-5|20.7") == ("a", 0, 20)  # clamped, float-safe
    assert parse_drop("garbage") is None
    assert parse_drop("a|x|y") is None


def test_graph_3d_layout_deterministic_json():
    import json

    from reflex_mymind.state.graph import layout_graph_3d

    data = api.GraphData(
        nodes=[
            api.GraphNode(id="a", title="A", type="image"),
            api.GraphNode(id="b", title="B", type="unknown-type"),
        ],
        edges=[api.GraphEdge.model_validate({"in": "a", "out": "b"})],
    )
    raw = layout_graph_3d(data)
    assert raw == layout_graph_3d(data)  # deterministic
    parsed = json.loads(raw)
    assert len(parsed["nodes"]) == 2
    assert parsed["edges"] == [[0, 1]]
    for n in parsed["nodes"]:
        assert abs(n["x"] ** 2 + n["y"] ** 2 + n["z"] ** 2 - 1) < 0.01  # unit sphere
        assert n["c"].startswith("#")  # unknown type falls back to a real colour


def test_image_aspect_ratio_from_scraped_dimensions():
    from reflex_mymind.api import image_aspect_ratio

    # both dims present -> a CSS ratio string
    assert image_aspect_ratio({"image_width": 1200, "image_height": 630}) == "1200 / 630"
    assert api.Card(metadata={"image_width": 800, "image_height": 600}).image_aspect == "800 / 600"
    # missing / zero / bad values -> "" (card falls back to natural height)
    assert image_aspect_ratio({}) == ""
    assert image_aspect_ratio({"image_width": 1200}) == ""
    assert image_aspect_ratio({"image_width": 0, "image_height": 630}) == ""
    assert image_aspect_ratio({"image_width": "x", "image_height": "y"}) == ""
    assert api.Card().image_aspect == ""


def test_card_is_pending_derived_as_field():
    # Serialized field (not a property) so the frontend Var layer sees it.
    assert api.Card(enrichment_status="pending").is_pending is True
    assert api.Card(enrichment_status="done").is_pending is False
    assert "is_pending" in api.Card(enrichment_status="pending").model_dump()

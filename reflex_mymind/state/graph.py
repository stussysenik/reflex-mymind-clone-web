"""Graph state — the knowledge graph data + deterministic Python layouts.

2D is a phyllotaxis disc rendered as native Reflex SVG; 3D is a Fibonacci
sphere serialized to JSON and rendered/rotated entirely client-side (see
``pages/graph.py``), so orbiting the graph costs zero server round-trips.
"""

from __future__ import annotations

import json

import reflex as rx

from .. import api, theme
from ..api import GraphData
from .auth import AuthState

GRAPH_W = 900
GRAPH_H = 600


def layout_graph_3d(data: GraphData) -> str:
    """Deterministic Fibonacci-sphere layout, serialized for the client renderer.

    Pure: same ``GraphData`` in, same JSON out. Unit coordinates; the client
    handles rotation, perspective, and depth cues.
    """
    import math

    n = len(data.nodes)
    index = {node.id: i for i, node in enumerate(data.nodes)}
    degree: dict[str, int] = {}
    for e in data.edges:
        degree[e.in_] = degree.get(e.in_, 0) + 1
        degree[e.out] = degree.get(e.out, 0) + 1

    golden = math.pi * (3 - math.sqrt(5))
    nodes = []
    for i, node in enumerate(data.nodes):
        phi = math.acos(1 - 2 * (i + 0.5) / max(n, 1))
        th = i * golden
        meta = theme.TYPE_META.get(node.type, theme.DEFAULT_META)
        nodes.append(
            {
                "t": node.title or "Untitled",
                "c": meta["color"],
                "x": round(math.sin(phi) * math.cos(th), 4),
                "y": round(math.cos(phi), 4),
                "z": round(math.sin(phi) * math.sin(th), 4),
                "r": 5 + min(degree.get(node.id, 0), 8) * 2,
            }
        )
    edges = [[index[e.in_], index[e.out]] for e in data.edges if e.in_ in index and e.out in index]
    return json.dumps({"nodes": nodes, "edges": edges}, separators=(",", ":"))


def layout_graph(data: GraphData) -> dict:
    """Deterministic, force-free phyllotaxis layout for the knowledge graph.

    Pure: the same ``GraphData`` in yields identical node positions and edge
    segments out, so the layout is unit-testable without a running Reflex app.
    """
    import math

    n = len(data.nodes)
    cx, cy = GRAPH_W / 2, GRAPH_H / 2
    degree: dict[str, int] = {}
    for e in data.edges:
        degree[e.in_] = degree.get(e.in_, 0) + 1
        degree[e.out] = degree.get(e.out, 0) + 1

    pos: dict[str, tuple[float, float]] = {}
    ids, titles, types, xs, ys, rs = [], [], [], [], [], []
    golden = math.pi * (3 - math.sqrt(5))  # sunflower / phyllotaxis
    radius_max = min(GRAPH_W, GRAPH_H) * 0.42
    for i, node in enumerate(data.nodes):
        r = radius_max * math.sqrt((i + 0.5) / max(n, 1))
        theta = i * golden
        x = cx + r * math.cos(theta)
        y = cy + r * math.sin(theta)
        pos[node.id] = (x, y)
        ids.append(node.id)
        titles.append(node.title or "Untitled")
        types.append(node.type)
        xs.append(int(round(x)))
        ys.append(int(round(y)))
        rs.append(int(8 + min(degree.get(node.id, 0), 8) * 3))

    ex1, ey1, ex2, ey2, ekind, eweight = [], [], [], [], [], []
    for e in data.edges:
        if e.in_ in pos and e.out in pos:
            (x1, y1), (x2, y2) = pos[e.in_], pos[e.out]
            ex1.append(int(round(x1)))
            ey1.append(int(round(y1)))
            ex2.append(int(round(x2)))
            ey2.append(int(round(y2)))
            ekind.append(e.kind)
            eweight.append(round(e.weight, 3))

    return {
        "node_ids": ids,
        "node_titles": titles,
        "node_types": types,
        "node_x": xs,
        "node_y": ys,
        "node_r": rs,
        "edge_x1": ex1,
        "edge_y1": ey1,
        "edge_x2": ex2,
        "edge_y2": ey2,
        "edge_kind": ekind,
        "edge_weight": eweight,
        "total_cards": n,
        "total_edges": len(ex1),
    }


class GraphState(rx.State):
    """Graph data + a deterministic, force-free Python layout (design D6)."""

    node_ids: list[str] = []
    node_titles: list[str] = []
    node_types: list[str] = []
    node_x: list[int] = []
    node_y: list[int] = []
    node_r: list[int] = []
    edge_x1: list[int] = []
    edge_y1: list[int] = []
    edge_x2: list[int] = []
    edge_y2: list[int] = []
    edge_kind: list[str] = []
    edge_weight: list[float] = []
    total_cards: int = 0
    total_edges: int = 0
    loading: bool = False
    selected_title: str = ""
    dimension: str = "2d"
    graph3d_json: str = ""

    async def _token(self) -> str:
        return (await self.get_state(AuthState)).token

    def _layout(self, data: GraphData) -> None:
        r = layout_graph(data)
        self.node_ids, self.node_titles, self.node_types = (
            r["node_ids"],
            r["node_titles"],
            r["node_types"],
        )
        self.node_x, self.node_y, self.node_r = r["node_x"], r["node_y"], r["node_r"]
        self.edge_x1, self.edge_y1, self.edge_x2, self.edge_y2 = (
            r["edge_x1"],
            r["edge_y1"],
            r["edge_x2"],
            r["edge_y2"],
        )
        self.edge_kind, self.edge_weight = r["edge_kind"], r["edge_weight"]
        self.total_cards, self.total_edges = r["total_cards"], r["total_edges"]

    @rx.event
    async def load_graph(self):
        self.loading = True
        try:
            data = await api.get_graph(await self._token())
            self._layout(data)
            self.graph3d_json = layout_graph_3d(data)
        except api.ApiError as exc:
            if exc.unauthorized:
                auth = await self.get_state(AuthState)
                auth.token = ""
                return rx.redirect("/login")
        finally:
            self.loading = False

    @rx.event
    def select_node(self, title: str):
        self.selected_title = title

    @rx.event
    def set_dimension(self, dimension: str):
        self.dimension = dimension
        self.selected_title = ""

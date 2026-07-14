"""Python-authoritative model for the Phase 0 notebook editor spike."""

from __future__ import annotations

import copy
import math
from pathlib import Path
from typing import Any

import anywidget
import networkx as nx
import traitlets


DEFAULT_FRAGMENTS = (
    {
        "fragment_id": "glucose",
        "label": "Glucose",
        "sites": (
            {"site_id": "O1", "label": "anomeric O1"},
            {"site_id": "O4", "label": "hydroxyl O4"},
            {"site_id": "O6", "label": "hydroxyl O6"},
        ),
        "display": {"shape": "ellipse", "color": "#4f86d9", "label": "Glc"},
    },
    {
        "fragment_id": "galactose",
        "label": "Galactose",
        "sites": (
            {"site_id": "O1", "label": "anomeric O1"},
            {"site_id": "O4", "label": "hydroxyl O4"},
            {"site_id": "O6", "label": "hydroxyl O6"},
        ),
        "display": {"shape": "ellipse", "color": "#f2c84b", "label": "Gal"},
    },
)


class CommandRejected(ValueError):
    """A command failed validation without mutating editor state."""


class NotebookGraphEditor(anywidget.AnyWidget):
    """Synchronize deterministic graph snapshots while Python owns chemistry."""

    _esm = Path(__file__).parent / "static" / "editor.js"
    _css = Path(__file__).parent / "static" / "editor.css"

    snapshot = traitlets.Dict().tag(sync=True)
    command = traitlets.Dict().tag(sync=True)

    def __init__(
        self,
        graph: nx.Graph | None = None,
        fragments: tuple[dict[str, Any], ...] = DEFAULT_FRAGMENTS,
        **kwargs: Any,
    ) -> None:
        if graph is None:
            graph = nx.Graph()
        if not isinstance(graph, nx.Graph) or graph.is_directed() or graph.is_multigraph():
            raise TypeError("graph must be an undirected networkx.Graph")
        self.graph = graph
        self._fragments = self._validate_fragments(fragments)
        self._positions: dict[str, dict[str, float]] = {}
        self._selection: dict[str, str] | None = None
        self._revision = 0
        self._seen_command_ids: set[str] = set()
        self._node_sequence = 0
        self._edge_sequence = 0
        self._validate_existing_graph()
        self._initialize_positions()
        super().__init__(**kwargs)
        self._publish(None, True, "Ready")

    @staticmethod
    def _validate_fragments(
        fragments: tuple[dict[str, Any], ...],
    ) -> dict[str, dict[str, Any]]:
        result: dict[str, dict[str, Any]] = {}
        for raw in fragments:
            fragment = copy.deepcopy(raw)
            fragment_id = fragment.get("fragment_id")
            label = fragment.get("label")
            sites = fragment.get("sites")
            display = fragment.get("display")
            if not isinstance(fragment_id, str) or not fragment_id or fragment_id in result:
                raise ValueError("fragment ids must be unique non-empty strings")
            if not isinstance(label, str) or not label:
                raise ValueError(f"fragment {fragment_id!r} requires a label")
            if not isinstance(sites, (list, tuple)) or not sites:
                raise ValueError(f"fragment {fragment_id!r} requires exact sites")
            if any(
                not isinstance(site, dict)
                or set(site) != {"site_id", "label"}
                or not isinstance(site["label"], str)
                or not site["label"]
                for site in sites
            ):
                raise ValueError(f"fragment {fragment_id!r} has invalid site data")
            site_ids = [site["site_id"] for site in sites]
            if any(not isinstance(site_id, str) or not site_id for site_id in site_ids):
                raise ValueError(f"fragment {fragment_id!r} has an invalid site id")
            if len(site_ids) != len(set(site_ids)):
                raise ValueError(f"fragment {fragment_id!r} has duplicate site ids")
            if not isinstance(display, dict) or not all(
                isinstance(display.get(key), str) and display[key]
                for key in ("shape", "color", "label")
            ):
                raise ValueError(f"fragment {fragment_id!r} requires complete display data")
            fragment["sites"] = tuple(fragment["sites"])
            result[fragment_id] = fragment
        return result

    def _validate_existing_graph(self) -> None:
        for node_id, data in self.graph.nodes(data=True):
            if not isinstance(node_id, str):
                raise ValueError("existing graph node ids must be strings")
            if data.get("fragment_id") not in self._fragments:
                raise ValueError(f"node {node_id!r} has an unknown fragment")
        edge_ids: set[str] = set()
        consumed: set[tuple[str, str]] = set()
        for first, second, data in self.graph.edges(data=True):
            edge_id = data.get("edge_id")
            endpoints = data.get("endpoints")
            if not isinstance(edge_id, str) or not edge_id or edge_id in edge_ids:
                raise ValueError("existing edges require unique edge_id values")
            edge_ids.add(edge_id)
            if not isinstance(endpoints, (list, tuple)) or len(endpoints) != 2:
                raise ValueError(f"edge {edge_id!r} requires two explicit endpoints")
            if first == second:
                raise ValueError(f"edge {edge_id!r} must connect distinct nodes")
            if any(
                not isinstance(endpoint, dict)
                or set(endpoint) != {"node_id", "site_id"}
                for endpoint in endpoints
            ):
                raise ValueError(f"edge {edge_id!r} has malformed endpoints")
            endpoint_nodes = {endpoint["node_id"] for endpoint in endpoints}
            if endpoint_nodes != {first, second}:
                raise ValueError(f"edge {edge_id!r} endpoints do not match its nodes")
            for endpoint in endpoints:
                self._validate_site(endpoint["node_id"], endpoint["site_id"])
                exact_site = (endpoint["node_id"], endpoint["site_id"])
                if exact_site in consumed:
                    raise ValueError(
                        f"existing graph reuses site {exact_site[0]!r}/{exact_site[1]!r}"
                    )
                consumed.add(exact_site)

    def _initialize_positions(self) -> None:
        for index, node_id in enumerate(sorted(self.graph.nodes)):
            self._positions[node_id] = {
                "x": float(90 + (index % 5) * 85),
                "y": float(90 + (index // 5) * 85),
            }

    def _next_id(self, kind: str) -> str:
        attribute = f"_{kind}_sequence"
        existing = self.graph.nodes if kind == "node" else {
            data["edge_id"] for _, _, data in self.graph.edges(data=True)
        }
        while True:
            value = getattr(self, attribute) + 1
            setattr(self, attribute, value)
            candidate = f"{kind}-{value:04d}"
            if candidate not in existing:
                return candidate

    def _fragment(self, node_id: str) -> dict[str, Any]:
        try:
            return self._fragments[self.graph.nodes[node_id]["fragment_id"]]
        except KeyError:
            raise CommandRejected(f"Unknown node {node_id!r}") from None

    def _validate_site(self, node_id: Any, site_id: Any) -> None:
        if not isinstance(node_id, str) or not isinstance(site_id, str):
            raise CommandRejected("Each endpoint requires string node_id and site_id")
        fragment = self._fragment(node_id)
        if site_id not in {site["site_id"] for site in fragment["sites"]}:
            raise CommandRejected(f"Unknown site {site_id!r} on node {node_id!r}")

    @staticmethod
    def _position(value: Any) -> dict[str, float]:
        if not isinstance(value, dict) or set(value) != {"x", "y"}:
            raise CommandRejected("Position requires exactly x and y")
        if any(
            isinstance(value[key], bool) or not isinstance(value[key], (int, float))
            for key in ("x", "y")
        ):
            raise CommandRejected("Position coordinates must be numbers")
        position = {"x": float(value["x"]), "y": float(value["y"])}
        if not all(math.isfinite(coordinate) for coordinate in position.values()):
            raise CommandRejected("Position coordinates must be finite")
        return position

    def _consumed_sites(self) -> set[tuple[str, str]]:
        return {
            (endpoint["node_id"], endpoint["site_id"])
            for _, _, data in self.graph.edges(data=True)
            for endpoint in data["endpoints"]
        }

    def _edge_by_id(self, edge_id: str) -> tuple[str, str] | None:
        for first, second, data in self.graph.edges(data=True):
            if data["edge_id"] == edge_id:
                return first, second
        return None

    @traitlets.observe("command")
    def _command_changed(self, change: dict[str, Any]) -> None:
        if change["new"]:
            self.apply_command(change["new"])

    def apply_command(self, command: dict[str, Any]) -> bool:
        """Validate and apply one browser command, returning whether it was accepted."""
        command_id = command.get("command_id") if isinstance(command, dict) else None
        if not isinstance(command_id, str) or not command_id:
            self._publish(None, False, "Rejected command without a valid command_id")
            return False
        if command_id in self._seen_command_ids:
            self._publish(command_id, False, "Rejected duplicate command_id")
            return False
        self._seen_command_ids.add(command_id)

        try:
            if set(command) != {"command_id", "revision", "type", "payload"}:
                raise CommandRejected("Command fields are malformed")
            if command["revision"] != self._revision:
                raise CommandRejected(
                    f"Revision conflict: expected {self._revision}, got {command['revision']!r}"
                )
            if not isinstance(command["payload"], dict):
                raise CommandRejected("Command payload must be an object")
            message = self._dispatch(command["type"], command["payload"])
        except CommandRejected as error:
            self._publish(command_id, False, f"Rejected: {error}")
            return False

        self._revision += 1
        self._publish(command_id, True, message)
        return True

    def _dispatch(self, command_type: Any, payload: dict[str, Any]) -> str:
        if command_type == "add_node":
            return self._add_node(payload)
        if command_type == "move_node":
            return self._move_node(payload)
        if command_type == "select_node":
            return self._select_node(payload)
        if command_type == "select_edge":
            return self._select_edge(payload)
        if command_type == "add_edge":
            return self._add_edge(payload)
        if command_type == "delete_selected":
            return self._delete_selected(payload)
        raise CommandRejected(f"Unknown command type {command_type!r}")

    def _add_node(self, payload: dict[str, Any]) -> str:
        if set(payload) != {"fragment_id", "position"}:
            raise CommandRejected("add_node requires fragment_id and position")
        fragment_id = payload["fragment_id"]
        if fragment_id not in self._fragments:
            raise CommandRejected(f"Unknown fragment {fragment_id!r}")
        position = self._position(payload["position"])
        node_id = self._next_id("node")
        self.graph.add_node(node_id, fragment_id=fragment_id)
        self._positions[node_id] = position
        self._selection = {"kind": "node", "id": node_id}
        return f"Added {self._fragments[fragment_id]['label']} as {node_id}"

    def _move_node(self, payload: dict[str, Any]) -> str:
        if set(payload) != {"node_id", "position"}:
            raise CommandRejected("move_node requires node_id and position")
        node_id = payload["node_id"]
        self._fragment(node_id)
        position = self._position(payload["position"])
        self._positions[node_id] = position
        return f"Moved {node_id}; chemistry graph unchanged"

    def _select_node(self, payload: dict[str, Any]) -> str:
        if set(payload) != {"node_id"}:
            raise CommandRejected("select_node requires node_id")
        node_id = payload["node_id"]
        self._fragment(node_id)
        self._selection = {"kind": "node", "id": node_id}
        return f"Selected {node_id}"

    def _select_edge(self, payload: dict[str, Any]) -> str:
        if set(payload) != {"edge_id"} or not isinstance(payload["edge_id"], str):
            raise CommandRejected("select_edge requires edge_id")
        edge_id = payload["edge_id"]
        if self._edge_by_id(edge_id) is None:
            raise CommandRejected(f"Unknown edge {edge_id!r}")
        self._selection = {"kind": "edge", "id": edge_id}
        return f"Selected {edge_id}"

    def _add_edge(self, payload: dict[str, Any]) -> str:
        if set(payload) != {"source", "target"}:
            raise CommandRejected("add_edge requires source and target endpoints")
        source = payload["source"]
        target = payload["target"]
        if not isinstance(source, dict) or not isinstance(target, dict):
            raise CommandRejected("Edge endpoints must be objects")
        if set(source) != {"node_id", "site_id"} or set(target) != {"node_id", "site_id"}:
            raise CommandRejected("Each endpoint requires exactly node_id and site_id")
        self._validate_site(source["node_id"], source["site_id"])
        self._validate_site(target["node_id"], target["site_id"])
        if source["node_id"] == target["node_id"]:
            raise CommandRejected("An edge requires two distinct nodes")
        if self.graph.has_edge(source["node_id"], target["node_id"]):
            raise CommandRejected("Duplicate simple-graph edge")
        consumed = self._consumed_sites()
        requested = {
            (source["node_id"], source["site_id"]),
            (target["node_id"], target["site_id"]),
        }
        reused = sorted(requested & consumed)
        if reused:
            raise CommandRejected(f"Site already consumed: {reused[0][0]}/{reused[0][1]}")

        edge_id = self._next_id("edge")
        endpoints = (copy.deepcopy(source), copy.deepcopy(target))
        self.graph.add_edge(
            source["node_id"],
            target["node_id"],
            edge_id=edge_id,
            endpoints=endpoints,
        )
        self._selection = {"kind": "edge", "id": edge_id}
        return f"Added {edge_id} with exact endpoint sites"

    def _delete_selected(self, payload: dict[str, Any]) -> str:
        if payload:
            raise CommandRejected("delete_selected takes no payload")
        if self._selection is None:
            raise CommandRejected("Nothing is selected")
        selected = self._selection
        if selected["kind"] == "node":
            node_id = selected["id"]
            self._fragment(node_id)
            self.graph.remove_node(node_id)
            del self._positions[node_id]
            message = f"Deleted node {node_id} and its incident edges"
        else:
            edge = self._edge_by_id(selected["id"])
            if edge is None:
                raise CommandRejected(f"Unknown edge {selected['id']!r}")
            self.graph.remove_edge(*edge)
            message = f"Deleted edge {selected['id']}"
        self._selection = None
        return message

    def _graph_snapshot(self) -> dict[str, Any]:
        consumed = self._consumed_sites()
        nodes = []
        for node_id in sorted(self.graph.nodes):
            fragment = self._fragment(node_id)
            nodes.append(
                {
                    "node_id": node_id,
                    "fragment_id": fragment["fragment_id"],
                    "label": fragment["label"],
                    "sites": [
                        {
                            "site_id": site["site_id"],
                            "label": site["label"],
                            "consumed": (node_id, site["site_id"]) in consumed,
                        }
                        for site in sorted(fragment["sites"], key=lambda item: item["site_id"])
                    ],
                    "display": copy.deepcopy(fragment["display"]),
                }
            )
        edges = []
        for _, _, data in self.graph.edges(data=True):
            endpoints = sorted(
                (copy.deepcopy(endpoint) for endpoint in data["endpoints"]),
                key=lambda endpoint: endpoint["node_id"],
            )
            edges.append({"edge_id": data["edge_id"], "endpoints": endpoints})
        edges.sort(key=lambda edge: edge["edge_id"])
        return {"nodes": nodes, "edges": edges}

    def _palette_snapshot(self) -> list[dict[str, Any]]:
        return [
            {
                "fragment_id": fragment["fragment_id"],
                "label": fragment["label"],
                "sites": [
                    copy.deepcopy(site)
                    for site in sorted(
                        fragment["sites"], key=lambda item: item["site_id"]
                    )
                ],
                "display": copy.deepcopy(fragment["display"]),
            }
            for fragment in sorted(self._fragments.values(), key=lambda item: item["fragment_id"])
        ]

    def _publish(self, command_id: str | None, ok: bool, message: str) -> None:
        self.snapshot = {
            "revision": self._revision,
            "palette": self._palette_snapshot(),
            "graph": self._graph_snapshot(),
            "presentation": {
                "positions": {
                    node_id: copy.deepcopy(self._positions[node_id])
                    for node_id in sorted(self._positions)
                },
                "selection": copy.deepcopy(self._selection),
            },
            "ack": {"command_id": command_id, "ok": ok, "message": message},
        }

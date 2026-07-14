"""Headless tests for the Python-authoritative notebook widget model."""

from __future__ import annotations

import copy
import unittest

import networkx as nx

from spikes.widget.editor import NotebookGraphEditor


class EditorTest(unittest.TestCase):
    def setUp(self) -> None:
        self.editor = NotebookGraphEditor(nx.Graph())
        self.sequence = 0

    def command(self, command_type: str, payload: dict, *, revision: int | None = None) -> bool:
        self.sequence += 1
        return self.editor.apply_command(
            {
                "command_id": f"test-{self.sequence}",
                "revision": self.editor.snapshot["revision"] if revision is None else revision,
                "type": command_type,
                "payload": payload,
            }
        )

    def add_node(self, fragment_id: str, x: float = 10, y: float = 20) -> str:
        self.assertTrue(
            self.command(
                "add_node",
                {"fragment_id": fragment_id, "position": {"x": x, "y": y}},
            )
        )
        return self.editor.snapshot["presentation"]["selection"]["id"]

    def test_deterministic_initial_snapshot(self) -> None:
        other = NotebookGraphEditor(nx.Graph())
        self.assertEqual(self.editor.snapshot, other.snapshot)
        self.assertEqual([item["fragment_id"] for item in self.editor.snapshot["palette"]], ["galactose", "glucose"])

    def test_add_move_and_select_keep_presentation_separate(self) -> None:
        node_id = self.add_node("glucose")
        graph_before = copy.deepcopy(self.editor.snapshot["graph"])
        self.assertTrue(self.command("move_node", {"node_id": node_id, "position": {"x": 45, "y": 70}}))
        self.assertEqual(self.editor.snapshot["graph"], graph_before)
        self.assertEqual(self.editor.snapshot["presentation"]["positions"][node_id], {"x": 45.0, "y": 70.0})
        self.assertTrue(self.command("select_node", {"node_id": node_id}))
        self.assertEqual(self.editor.snapshot["presentation"]["selection"], {"kind": "node", "id": node_id})
        self.assertEqual(self.editor.graph.nodes[node_id], {"fragment_id": "glucose"})

    def test_exact_sites_and_explicit_undirected_endpoint_records(self) -> None:
        glucose = self.add_node("glucose")
        galactose = self.add_node("galactose")
        self.assertTrue(
            self.command(
                "add_edge",
                {
                    "source": {"node_id": galactose, "site_id": "O1"},
                    "target": {"node_id": glucose, "site_id": "O4"},
                },
            )
        )
        data = self.editor.graph.edges[glucose, galactose]
        self.assertEqual(
            data["endpoints"],
            (
                {"node_id": galactose, "site_id": "O1"},
                {"node_id": glucose, "site_id": "O4"},
            ),
        )
        self.assertEqual(
            self.editor.snapshot["graph"]["edges"][0]["endpoints"],
            [
                {"node_id": glucose, "site_id": "O4"},
                {"node_id": galactose, "site_id": "O1"},
            ],
        )

    def test_consumed_site_rejection_does_not_mutate(self) -> None:
        first = self.add_node("glucose")
        second = self.add_node("galactose")
        third = self.add_node("glucose")
        self.assertTrue(self.command("add_edge", {"source": {"node_id": first, "site_id": "O1"}, "target": {"node_id": second, "site_id": "O4"}}))
        graph_before = copy.deepcopy(self.editor.graph)
        presentation_before = copy.deepcopy(self.editor.snapshot["presentation"])
        revision = self.editor.snapshot["revision"]
        self.assertFalse(self.command("add_edge", {"source": {"node_id": first, "site_id": "O1"}, "target": {"node_id": third, "site_id": "O6"}}))
        self.assertTrue(nx.utils.graphs_equal(self.editor.graph, graph_before))
        self.assertEqual(self.editor.snapshot["presentation"], presentation_before)
        self.assertEqual(self.editor.snapshot["revision"], revision)
        self.assertIn("already consumed", self.editor.snapshot["ack"]["message"])

    def test_duplicate_edge_rejection_does_not_mutate(self) -> None:
        first = self.add_node("glucose")
        second = self.add_node("galactose")
        self.assertTrue(self.command("add_edge", {"source": {"node_id": first, "site_id": "O1"}, "target": {"node_id": second, "site_id": "O4"}}))
        before = copy.deepcopy(self.editor.snapshot["graph"])
        self.assertFalse(self.command("add_edge", {"source": {"node_id": first, "site_id": "O6"}, "target": {"node_id": second, "site_id": "O6"}}))
        self.assertEqual(self.editor.snapshot["graph"], before)
        self.assertIn("Duplicate", self.editor.snapshot["ack"]["message"])

    def test_revision_conflict_and_duplicate_command_id(self) -> None:
        before = copy.deepcopy(self.editor.snapshot)
        self.assertFalse(self.command("add_node", {"fragment_id": "glucose", "position": {"x": 1, "y": 2}}, revision=99))
        self.assertEqual(self.editor.graph.number_of_nodes(), 0)
        self.assertEqual(self.editor.snapshot["revision"], before["revision"])
        command = {
            "command_id": "once",
            "revision": 0,
            "type": "add_node",
            "payload": {"fragment_id": "glucose", "position": {"x": 1, "y": 2}},
        }
        self.assertTrue(self.editor.apply_command(command))
        accepted = copy.deepcopy(self.editor.snapshot["graph"])
        self.assertFalse(self.editor.apply_command(command))
        self.assertEqual(self.editor.snapshot["graph"], accepted)
        self.assertEqual(self.editor.snapshot["revision"], 1)
        self.assertIn("duplicate command_id", self.editor.snapshot["ack"]["message"])

    def test_delete_edge_then_node(self) -> None:
        first = self.add_node("glucose")
        second = self.add_node("galactose")
        self.assertTrue(self.command("add_edge", {"source": {"node_id": first, "site_id": "O1"}, "target": {"node_id": second, "site_id": "O4"}}))
        self.assertTrue(self.command("delete_selected", {}))
        self.assertEqual(self.editor.graph.number_of_edges(), 0)
        self.assertFalse(next(site for site in self.editor.snapshot["graph"]["nodes"][0]["sites"] if site["site_id"] == "O1")["consumed"])
        self.assertTrue(self.command("select_node", {"node_id": first}))
        self.assertTrue(self.command("delete_selected", {}))
        self.assertNotIn(first, self.editor.graph)


if __name__ == "__main__":
    unittest.main()

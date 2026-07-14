#!/usr/bin/env python3
"""Phase 0 spike evidence for deterministic exact-site CGSmiles resolution.

The helpers in this file are deliberately spike-local. They demonstrate a
possible private adapter boundary; they are not a Polygraph production API.
"""

from __future__ import annotations

import copy
import random
import re
from dataclasses import dataclass
from typing import Hashable

import networkx as nx
from cgsmiles import read_fragments
from cgsmiles.resolve import MoleculeResolver, compatible
from cgsmiles.write_cgsmiles import write_cgsmiles_graph


SEED = 20260714
FRAGMENT_TEXT = "{#TRI=[$][#C]([#O][$])[#N][$]}"
SITE_NAMES = ("C", "N", "O")


@dataclass(frozen=True)
class RequestedEdge:
    left: str
    right: str
    left_site: str
    right_site: str


@dataclass(frozen=True)
class Fixture:
    name: str
    nodes: tuple[str, ...]
    edges: tuple[RequestedEdge, ...]


@dataclass(frozen=True)
class ExpectedEdge:
    label: str
    left_name: str
    left_local: int
    right_name: str
    right_local: int


@dataclass
class PreparedResolution:
    cgsmiles: str
    fragments: dict[str, nx.Graph]
    expected_edges: tuple[ExpectedEdge, ...]
    public_by_name: dict[str, str]
    role_by_endpoint: dict[tuple[str, int], str]


def _public_key(public_id: Hashable) -> tuple[str, str]:
    return type(public_id).__name__, repr(public_id)


def _safe_instance_name(build_id: int, fragment_type: str) -> str:
    safe_type = re.sub(r"\W", "_", fragment_type)
    name = f"I{build_id:04d}_{safe_type}"
    assert re.fullmatch(r"[A-Za-z]\w*", name), name
    return name


def _site_nodes(fragment: nx.Graph) -> dict[str, int]:
    sites: dict[str, int] = {}
    for local_node, data in fragment.nodes(data=True):
        if data.get("bonding"):
            role = data["atomname"]
            if role in sites:
                raise ValueError(f"site role {role!r} is not unique")
            if len(data["bonding"]) != 1:
                raise ValueError(f"site role {role!r} must have one descriptor")
            sites[role] = local_node
    if tuple(sorted(sites)) != SITE_NAMES:
        raise ValueError(f"expected distinguishable sites {SITE_NAMES}, got {sites}")
    return sites


def _canonical_edges(
    request_graph: nx.Graph,
    build_by_public: dict[Hashable, int],
) -> list[tuple[Hashable, Hashable, str, str]]:
    edges = []
    for first, second, data in request_graph.edges(data=True):
        sites = data["sites"]
        if build_by_public[first] < build_by_public[second]:
            left, right = first, second
        else:
            left, right = second, first
        edges.append((left, right, sites[left], sites[right]))
    return sorted(
        edges,
        key=lambda edge: (
            build_by_public[edge[0]],
            build_by_public[edge[1]],
            edge[2],
            edge[3],
        ),
    )


def prepare_exact_resolution(
    request_graph: nx.Graph,
    fragment_library: dict[str, nx.Graph],
    *,
    legacy: bool = True,
) -> PreparedResolution:
    """Prepare disposable native inputs for this spike's exact-site strategy."""
    if legacy is not True:
        raise ValueError("exact labels require legacy=True")
    if not request_graph.nodes:
        raise ValueError("the request graph must not be empty")

    public_ids = sorted(request_graph.nodes, key=_public_key)
    build_by_public = {
        public_id: build_id for build_id, public_id in enumerate(public_ids, start=1)
    }
    canonical_edges = _canonical_edges(request_graph, build_by_public)

    coarse_graph = nx.Graph()
    coarse_graph.add_node(0, fragname="VIRTUAL")
    fragments: dict[str, nx.Graph] = {}
    public_by_name: dict[str, str] = {}
    role_by_endpoint: dict[tuple[str, int], str] = {}
    endpoint_data: dict[tuple[int, str], tuple[str, int, str]] = {}

    for public_id in public_ids:
        build_id = build_by_public[public_id]
        fragment_type = request_graph.nodes[public_id]["fragment_type"]
        instance_name = _safe_instance_name(build_id, fragment_type)
        fragment = copy.deepcopy(fragment_library[fragment_type])
        sites = _site_nodes(fragment)

        # Quarantine all descriptors first. Only requested descriptors are
        # subsequently replaced with an edge-unique exact label.
        for local_node, data in fragment.nodes(data=True):
            data["fragname"] = instance_name
            descriptors = data.get("bonding", [])
            original_descriptors = tuple(descriptors)
            data["bonding"] = [
                f"$Q{build_id:04d}_{local_node:04d}_{index:02d}1"
                for index, _ in enumerate(original_descriptors)
            ]
        for role, local_node in sites.items():
            original = fragment_library[fragment_type].nodes[local_node]["bonding"][0]
            endpoint_data[(build_id, role)] = (instance_name, local_node, original)
            role_by_endpoint[(instance_name, local_node)] = role

        fragments[instance_name] = fragment
        public_by_name[instance_name] = str(public_id)
        coarse_graph.add_node(build_id, fragname=instance_name)

    # Keep every real expansion away from upstream's falsey fragid 0 path.
    coarse_graph.add_edge(0, 1, order=0)
    used_sites: set[tuple[int, int]] = set()
    expected_edges = []
    for edge_index, (left, right, left_site, right_site) in enumerate(
        canonical_edges, start=1
    ):
        left_build = build_by_public[left]
        right_build = build_by_public[right]
        try:
            left_name, left_local, left_original = endpoint_data[
                (left_build, left_site)
            ]
            right_name, right_local, right_original = endpoint_data[
                (right_build, right_site)
            ]
        except KeyError as error:
            raise ValueError(f"unknown requested site {error.args[0]!r}") from None

        for endpoint in ((left_build, left_local), (right_build, right_local)):
            if endpoint in used_sites:
                raise ValueError(f"requested site reused: {endpoint}")
            used_sites.add(endpoint)

        left_data = fragments[left_name].nodes[left_local]
        right_data = fragments[right_name].nodes[right_local]
        if not compatible(
            left_original,
            right_original,
            left_data,
            right_data,
            legacy=True,
        ):
            raise ValueError(
                f"incompatible requested sites: {left_original!r}, {right_original!r}"
            )

        label = f"E{edge_index:04d}"
        exact_descriptor = f"${label}1"
        assert compatible(exact_descriptor, exact_descriptor, legacy=True)
        fragments[left_name].nodes[left_local]["bonding"] = [exact_descriptor]
        fragments[right_name].nodes[right_local]["bonding"] = [exact_descriptor]
        coarse_graph.add_edge(
            left_build,
            right_build,
            order=1,
            requested_sites=(left_site, right_site),
        )
        expected_edges.append(
            ExpectedEdge(
                label,
                left_name,
                left_local,
                right_name,
                right_local,
            )
        )

    return PreparedResolution(
        cgsmiles=write_cgsmiles_graph(coarse_graph),
        fragments=fragments,
        expected_edges=tuple(expected_edges),
        public_by_name=public_by_name,
        role_by_endpoint=role_by_endpoint,
    )


def invoke_native_resolver(
    prepared: PreparedResolution,
) -> tuple[nx.Graph, nx.Graph]:
    """Run the stateful native resolver on disposable spike copies."""
    resolver = MoleculeResolver.from_fragment_dicts(
        prepared.cgsmiles,
        [copy.deepcopy(prepared.fragments)],
        last_all_atom=False,
        legacy=True,
    )
    return resolver.resolve_all()


def _resolved_lookup(molecule: nx.Graph) -> dict[tuple[str, int], int]:
    lookup: dict[tuple[str, int], int] = {}
    for resolved_node, data in molecule.nodes(data=True):
        mapping = data.get("mapping", [])
        if len(mapping) != 1:
            raise AssertionError(f"unexpected resolver mapping: {mapping!r}")
        endpoint = tuple(mapping[0])
        if endpoint in lookup:
            raise AssertionError(f"duplicate resolver mapping: {endpoint!r}")
        lookup[endpoint] = resolved_node
    return lookup


def strict_postvalidate(
    prepared: PreparedResolution,
    molecule: nx.Graph,
) -> None:
    """Require exact endpoints and exactly one bond per requested coarse edge."""
    lookup = _resolved_lookup(molecule)
    actual_by_pair: dict[frozenset[str], list[tuple[int, int]]] = {}
    for first, second in molecule.edges:
        first_name = molecule.nodes[first]["mapping"][0][0]
        second_name = molecule.nodes[second]["mapping"][0][0]
        if first_name != second_name:
            pair = frozenset((first_name, second_name))
            actual_by_pair.setdefault(pair, []).append((first, second))

    expected_pairs: set[frozenset[str]] = set()
    for expected in prepared.expected_edges:
        left_endpoint = (expected.left_name, expected.left_local)
        right_endpoint = (expected.right_name, expected.right_local)
        if left_endpoint not in lookup or right_endpoint not in lookup:
            raise AssertionError(f"missing mapped endpoint for {expected.label}")
        resolved_edge = (lookup[left_endpoint], lookup[right_endpoint])
        if not molecule.has_edge(*resolved_edge):
            raise AssertionError(f"missing exact resolver bond for {expected.label}")
        bond_data = molecule.edges[resolved_edge]
        descriptor = f"${expected.label}1"
        if tuple(bond_data.get("bonding", ())) != (descriptor, descriptor):
            raise AssertionError(f"wrong resolver label for {expected.label}")
        expected_pairs.add(frozenset((expected.left_name, expected.right_name)))

    if set(actual_by_pair) != expected_pairs:
        raise AssertionError("resolver produced missing or extra interfragment pairs")
    for pair, bonds in actual_by_pair.items():
        if len(bonds) != 1:
            raise AssertionError(
                f"expected one interfragment bond for {sorted(pair)}, got {len(bonds)}"
            )
    if sum(map(len, actual_by_pair.values())) != len(prepared.expected_edges):
        raise AssertionError("interfragment bond count differs from coarse edge count")


def normalized_result(
    prepared: PreparedResolution,
    molecule: nx.Graph,
) -> tuple[tuple[tuple[str, str], ...], tuple[tuple[object, ...], ...]]:
    nodes: dict[int, tuple[str, str]] = {}
    for resolved_node, data in molecule.nodes(data=True):
        instance_name, local_node = data["mapping"][0]
        nodes[resolved_node] = (
            prepared.public_by_name[instance_name],
            prepared.role_by_endpoint[(instance_name, local_node)],
        )

    edges = []
    for first, second, data in molecule.edges(data=True):
        endpoints = tuple(sorted((nodes[first], nodes[second])))
        label = tuple(data.get("bonding", ()))
        edges.append((endpoints[0], endpoints[1], data.get("order", 1), label))
    return tuple(sorted(nodes.values())), tuple(sorted(edges))


def resolve_exact(
    request_graph: nx.Graph,
    fragment_library: dict[str, nx.Graph],
) -> tuple[tuple[tuple[str, str], ...], tuple[tuple[object, ...], ...]]:
    prepared = prepare_exact_resolution(request_graph, fragment_library)
    _, molecule = invoke_native_resolver(prepared)
    strict_postvalidate(prepared, molecule)
    return normalized_result(prepared, molecule)


def request_graph(
    fixture: Fixture,
    node_order: list[str],
    edge_order: list[RequestedEdge],
) -> nx.Graph:
    graph = nx.Graph()
    for public_id in node_order:
        graph.add_node(public_id, fragment_type="TRI")
    for edge in edge_order:
        graph.add_edge(
            edge.left,
            edge.right,
            sites={edge.left: edge.left_site, edge.right: edge.right_site},
        )
    assert set(graph.nodes) == set(fixture.nodes)
    return graph


def two_shuffled_orders(
    fixture: Fixture,
    randomizer: random.Random,
) -> tuple[tuple[list[str], list[RequestedEdge]], ...]:
    orders = []
    for _ in range(2):
        nodes = list(fixture.nodes)
        edges = list(fixture.edges)
        randomizer.shuffle(nodes)
        randomizer.shuffle(edges)
        orders.append((nodes, edges))
    if orders[0][0] == orders[1][0]:
        orders[1][0].reverse()
    if len(fixture.edges) > 1 and orders[0][1] == orders[1][1]:
        orders[1][1].reverse()
    assert orders[0][0] != orders[1][0]
    assert orders[0][1] != orders[1][1]
    return tuple(orders)


def demonstrate_native_first_match(fragment_library: dict[str, nx.Graph]) -> None:
    def native_endpoints(reverse: bool) -> tuple[str, str]:
        fragments = {}
        for name in ("AMBIG_A", "AMBIG_B"):
            source = fragment_library["TRI"]
            fragment = nx.Graph()
            local_nodes = list(source.nodes)
            if reverse:
                local_nodes.reverse()
            for local_node in local_nodes:
                fragment.add_node(local_node, **copy.deepcopy(source.nodes[local_node]))
            for first, second, data in source.edges(data=True):
                fragment.add_edge(first, second, **copy.deepcopy(data))
            fragments[name] = fragment

        coarse = nx.Graph()
        coarse.add_node(0, fragname="VIRTUAL")
        coarse.add_node(1, fragname="AMBIG_A")
        coarse.add_node(2, fragname="AMBIG_B")
        coarse.add_edge(0, 1, order=0)
        coarse.add_edge(1, 2, order=1, requested_sites=("O", "O"))
        text = write_cgsmiles_graph(coarse)
        _, molecule = MoleculeResolver.from_fragment_dicts(
            text,
            [fragments],
            last_all_atom=False,
            legacy=True,
        ).resolve_all()
        roles = {}
        for node, data in molecule.nodes(data=True):
            instance_name, local_node = data["mapping"][0]
            roles[node] = (instance_name, source.nodes[local_node]["atomname"])
        interfragment = [
            (roles[first][1], roles[second][1])
            for first, second in molecule.edges
            if roles[first][0] != roles[second][0]
        ]
        assert len(interfragment) == 1
        return interfragment[0]

    forward = native_endpoints(False)
    reverse = native_endpoints(True)
    assert forward == ("C", "C"), forward
    assert reverse == ("N", "N"), reverse
    assert forward != reverse


def demonstrate_site_reuse(fragment_library: dict[str, nx.Graph]) -> None:
    fixture = Fixture(
        "reuse",
        ("hub", "left", "right"),
        (
            RequestedEdge("hub", "left", "C", "C"),
            RequestedEdge("hub", "right", "C", "C"),
        ),
    )
    graph = request_graph(fixture, list(fixture.nodes), list(fixture.edges))
    try:
        prepare_exact_resolution(graph, fragment_library)
    except ValueError as error:
        assert "reused" in str(error)
    else:
        raise AssertionError("site reuse reached the native resolver")


def demonstrate_legacy_false_rejected(fragment_library: dict[str, nx.Graph]) -> None:
    assert compatible("$E00011", "$DIFFERENT1", legacy=False)
    assert not compatible("$E00011", "$DIFFERENT1", legacy=True)
    fixture = Fixture(
        "legacy",
        ("a", "b"),
        (RequestedEdge("a", "b", "C", "O"),),
    )
    graph = request_graph(fixture, list(fixture.nodes), list(fixture.edges))
    try:
        prepare_exact_resolution(graph, fragment_library, legacy=False)
    except ValueError as error:
        assert "legacy=True" in str(error)
    else:
        raise AssertionError("legacy=False was accepted for exact labels")


def demonstrate_missing_match_detected(fragment_library: dict[str, nx.Graph]) -> None:
    fixture = Fixture(
        "missing",
        ("a", "b"),
        (RequestedEdge("a", "b", "C", "O"),),
    )
    graph = request_graph(fixture, list(fixture.nodes), list(fixture.edges))
    prepared = prepare_exact_resolution(graph, fragment_library)
    expected = prepared.expected_edges[0]
    prepared.fragments[expected.right_name].nodes[expected.right_local]["bonding"] = [
        "$BROKEN1"
    ]
    _, molecule = invoke_native_resolver(prepared)
    try:
        strict_postvalidate(prepared, molecule)
    except AssertionError as error:
        assert "missing exact resolver bond" in str(error)
    else:
        raise AssertionError("a silently skipped native match passed validation")


def fixtures() -> tuple[Fixture, ...]:
    return (
        Fixture(
            "branched",
            ("hub", "leaf-a", "leaf-b", "leaf-c"),
            (
                RequestedEdge("hub", "leaf-a", "C", "C"),
                RequestedEdge("hub", "leaf-b", "N", "C"),
                RequestedEdge("hub", "leaf-c", "O", "C"),
            ),
        ),
        Fixture(
            "cyclic",
            ("ring-a", "ring-b", "ring-c"),
            (
                RequestedEdge("ring-a", "ring-b", "C", "O"),
                RequestedEdge("ring-b", "ring-c", "C", "O"),
                RequestedEdge("ring-c", "ring-a", "C", "O"),
            ),
        ),
        Fixture(
            "linear",
            ("left", "middle", "right"),
            (
                RequestedEdge("left", "middle", "C", "O"),
                RequestedEdge("middle", "right", "N", "C"),
            ),
        ),
    )


def main() -> int:
    randomizer = random.Random(SEED)
    fragment_library = read_fragments(FRAGMENT_TEXT, all_atom=False)
    assert tuple(fragment_library) == ("TRI",)
    assert _site_nodes(fragment_library["TRI"])
    source_snapshot = copy.deepcopy(fragment_library["TRI"])

    output_lines = []
    for fixture in sorted(fixtures(), key=lambda item: item.name):
        results = []
        for node_order, edge_order in two_shuffled_orders(fixture, randomizer):
            graph = request_graph(fixture, node_order, edge_order)
            results.append(resolve_exact(graph, fragment_library))
        assert results[0] == results[1]
        output_lines.append(
            f"PASS fixture={fixture.name} insertion_orders=2 "
            f"nodes={len(fixture.nodes)} edges={len(fixture.edges)}"
        )

    negative_demonstrations = {
        "legacy_false": demonstrate_legacy_false_rejected,
        "missing_match": demonstrate_missing_match_detected,
        "native_first_match": demonstrate_native_first_match,
        "site_reuse": demonstrate_site_reuse,
    }
    for name in sorted(negative_demonstrations):
        negative_demonstrations[name](fragment_library)
        output_lines.append(f"PASS negative={name}")

    assert nx.utils.graphs_equal(fragment_library["TRI"], source_snapshot)
    print(f"Phase 0 exact-site CGSmiles spike (seed={SEED})")
    print("\n".join(output_lines))
    print("Exact-site resolution spike: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

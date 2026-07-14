#!/usr/bin/env python3
"""Phase 0 evidence for native mBuild assembly routes.

All helpers are deliberately local to this spike. They demonstrate validation
boundaries and native behavior; they are not a Polygraph production API.
"""

from __future__ import annotations

import random
from collections import deque

import mbuild as mb
import networkx as nx
import numpy as np
from mbuild.path import Path


SEED = 20260714
BOND_LENGTH = 0.154
POSITION_TOLERANCE = 1e-8
CLOSURE_TOLERANCE = 1e-6


def canonical_edge(first: str, second: str) -> tuple[str, str]:
    return tuple(sorted((first, second)))


def bond_order(data: dict[str, float]) -> float:
    return float(data["bond_order"])


def cyclomatic_rank(graph: nx.Graph) -> int:
    return graph.number_of_edges() - len(graph) + nx.number_connected_components(graph)


def is_simple_path(graph: nx.Graph) -> bool:
    """Express this spike's deliberately narrow Polymer route eligibility."""
    if graph.is_directed() or len(graph) == 0 or not nx.is_connected(graph):
        return False
    if len(graph) == 1:
        return graph.number_of_edges() == 0
    degrees = sorted(dict(graph.degree()).values())
    return graph.number_of_edges() == len(graph) - 1 and degrees == [1, 1] + [
        2
    ] * (len(graph) - 2)


def deterministic_bfs_edges(graph: nx.Graph, source: str) -> tuple[tuple[str, str], ...]:
    """Return a canonical BFS tree without relying on insertion-order iteration."""
    seen = {source}
    queue = deque([source])
    edges = []
    while queue:
        parent = queue.popleft()
        for child in sorted(graph.neighbors(parent)):
            if child not in seen:
                seen.add(child)
                queue.append(child)
                edges.append((parent, child))
    if seen != set(graph):
        raise ValueError("assembly graph must be connected")
    return tuple(edges)


def unique_ports(compound: mb.Compound) -> list[mb.Port]:
    return list({id(port): port for port in compound.all_ports()}.values())


def orient_port(port: mb.Port, orientation: np.ndarray) -> None:
    """Use native updates while avoiding its zero-axis antiparallel rotation."""
    target = np.asarray(orientation, dtype=float)
    target /= np.linalg.norm(target)
    current = port.direction
    if np.allclose(current, target, atol=1e-12):
        return
    if np.allclose(current, -target, atol=1e-12):
        basis = np.eye(3)[np.argmin(np.abs(current))]
        intermediate = np.cross(current, basis)
        port.update_orientation(-intermediate)
    port.update_orientation(-target)
    assert np.allclose(port.direction, target, atol=1e-10)


def remove_hydrogen_as_port(
    compound: mb.Compound,
    anchor: mb.Compound,
    label: str,
    orientation: np.ndarray,
) -> mb.Port:
    """Remove one native bonded H, then stabilize its replacement Port label."""
    before_ports = {id(port) for port in compound.all_ports()}
    before_particles = compound.n_particles
    before_bonds = compound.n_bonds
    hydrogens = sorted(
        (particle for particle in anchor.direct_bonds() if particle.name == "H"),
        key=lambda particle: tuple(particle.pos),
    )
    if not hydrogens:
        raise ValueError(f"no bonded hydrogen remains for port {label!r}")

    compound.remove(hydrogens[0])
    replacement = [
        port for port in compound.all_ports() if id(port) not in before_ports
    ]
    assert len(replacement) == 1
    port = replacement[0]
    assert port.anchor is anchor
    assert compound.n_particles == before_particles - 1
    assert compound.n_bonds == before_bonds - 1

    native_labels = [
        key for key, value in compound.labels.items() if value is port
    ]
    assert len(native_labels) == 1 and native_labels[0].startswith("port[")
    compound.add(port, label=label, containment=False)
    del compound.labels[native_labels[0]]
    orient_port(port, np.asarray(orientation, dtype=float))
    port.update_separation(BOND_LENGTH / 2)
    assert compound.labels[label] is port
    assert len({id(item) for item in compound.available_ports()}) == len(
        compound.available_ports()
    )
    return port


def compound_snapshot(compound: mb.Compound) -> tuple[object, ...]:
    particles = list(compound.particles())
    particle_index = {particle: index for index, particle in enumerate(particles)}
    bonds = tuple(
        sorted(
            (
                min(particle_index[first], particle_index[second]),
                max(particle_index[first], particle_index[second]),
                bond_order(data),
            )
            for first, second, data in compound.bonds(return_bond_order=True)
        )
    )
    ports = tuple(
        sorted(
            (
                label,
                particle_index[value.anchor],
                tuple(np.round(value.direction, 12)),
                round(value.separation, 12),
                value.used,
            )
            for label, value in compound.labels.items()
            if isinstance(value, mb.Port)
        )
    )
    return (
        tuple((particle.name, tuple(np.round(particle.pos, 12))) for particle in particles),
        bonds,
        ports,
    )


def assert_connected(compound: mb.Compound) -> None:
    particles = list(compound.particles())
    assert set(compound.bond_graph.nodes) == set(particles)
    assert nx.is_connected(compound.bond_graph)


def assert_valence(compound: mb.Compound) -> None:
    for particle in compound.particles():
        expected = 4 if particle.name == "C" else 1
        assert particle.name in {"C", "H"}
        assert particle.n_direct_bonds == expected


def instance_edge_data(
    root: mb.Compound,
    instances: dict[str, mb.Compound],
) -> dict[tuple[str, str], tuple[float, float]]:
    owner = {
        particle: name
        for name, instance in instances.items()
        for particle in instance.particles()
    }
    result = {}
    for first, second, data in root.bonds(return_bond_order=True):
        left = owner[first]
        right = owner[second]
        if left != right:
            edge = canonical_edge(left, right)
            assert edge not in result
            result[edge] = (
                bond_order(data),
                float(np.linalg.norm(first.pos - second.pos)),
            )
    return result


def configured_polymer() -> mb.Polymer:
    tagged_monomer = mb.load("C{head}C{tail}", smiles=True)
    assert sorted(
        particle.particle_tag
        for particle in tagged_monomer.particles()
        if particle.particle_tag
    ) == ["head", "tail"]
    polymer = mb.Polymer()
    polymer.add_monomer(
        tagged_monomer,
        head_tag="head",
        tail_tag="tail",
        separation=BOND_LENGTH,
        bond_order=1,
    )
    assert polymer._monomer_bond_orders == [1]
    return polymer


def repeat_core_center(repeat: mb.Compound, core_size: int) -> np.ndarray:
    """Exclude a native endpoint H cap appended after the repeat core."""
    core_particles = list(repeat.particles())[:core_size]
    return np.mean([particle.pos for particle in core_particles], axis=0)


def prove_linear_route() -> str:
    coordinates = np.array(
        [[0.0, 0.0, 0.0], [0.30, 0.0, 0.0], [0.60, 0.10, 0.0], [0.90, 0.10, 0.0]]
    )
    path = Path(coordinates=coordinates, bead_name="repeat")
    path.form_linear_bond_graph()
    assert is_simple_path(path.bond_graph)

    open_chain = configured_polymer()
    core_size = open_chain.monomers[0].n_particles
    open_chain.build_from_path(path, add_hydrogens=False, energy_minimize=False)
    assert open_chain.n_particles == 24
    assert open_chain.n_bonds == 23
    assert len(open_chain.children) == len(coordinates)
    assert all(child.parent is open_chain for child in open_chain.children)
    assert np.allclose(
        np.array([child.center for child in open_chain.children]),
        coordinates,
        atol=POSITION_TOLERANCE,
    )
    assert_connected(open_chain)
    open_ports = unique_ports(open_chain)
    assert len(open_ports) == 2
    assert len(open_chain.available_ports()) == 2
    assert open_chain.head_port in open_ports and open_chain.tail_port in open_ports
    assert all(not port.used for port in open_ports)
    assert {port.anchor.n_direct_bonds for port in open_ports} == {3}

    child_by_particle = {
        particle: index
        for index, child in enumerate(open_chain.children)
        for particle in child.particles()
    }
    inter_repeat_orders = sorted(
        bond_order(data)
        for first, second, data in open_chain.bonds(return_bond_order=True)
        if child_by_particle[first] != child_by_particle[second]
    )
    assert inter_repeat_orders == [0.0, 0.0, 0.0]

    capped_chain = configured_polymer()
    capped_chain.build_from_path(path, add_hydrogens=True, energy_minimize=False)
    assert capped_chain.n_particles == 26
    assert capped_chain.n_bonds == 25
    assert len(capped_chain.children) == len(coordinates)
    assert [child.n_particles for child in capped_chain.children] == [7, 6, 6, 7]
    assert np.allclose(
        np.array(
            [repeat_core_center(child, core_size) for child in capped_chain.children]
        ),
        coordinates,
        atol=POSITION_TOLERANCE,
    )
    assert_connected(capped_chain)
    assert_valence(capped_chain)
    assert capped_chain.head_port is None and capped_chain.tail_port is None
    assert unique_ports(capped_chain) == []
    assert capped_chain.available_ports() == []

    return (
        "PASS linear open_atoms=24 open_bonds=23 capped_atoms=26 "
        "capped_bonds=25 repeats=4 inter_repeat_order=0.0 known_gap=requested_1"
    )


def prove_path_policy_and_ignored_graph() -> str:
    linear = nx.path_graph(4)
    branch = nx.Graph([(0, 1), (1, 2), (1, 3)])
    cycle = nx.cycle_graph(4)
    assert is_simple_path(linear)
    assert not is_simple_path(branch)
    assert not is_simple_path(cycle)

    coordinates = np.array([[0.0, 0.0, 0.0], [0.25, 0.0, 0.0], [0.50, 0.0, 0.0]])
    decoy_graph = nx.Graph([(0, 2)])
    decoy_graph.add_node(1)
    path = Path(coordinates=coordinates, bond_graph=decoy_graph, bead_name="decoy")
    assert not is_simple_path(path.bond_graph)
    chain = configured_polymer()
    chain.build_from_path(path, add_hydrogens=False, energy_minimize=False)
    assert chain.n_particles == 18 and chain.n_bonds == 17
    assert len(chain.children) == 3
    child_by_particle = {
        particle: index
        for index, child in enumerate(chain.children)
        for particle in child.particles()
    }
    actual = {
        canonical_edge(child_by_particle[first], child_by_particle[second])
        for first, second in chain.bonds()
        if child_by_particle[first] != child_by_particle[second]
    }
    assert actual == {(0, 1), (1, 2)}
    assert actual != {canonical_edge(*edge) for edge in decoy_graph.edges}
    return "PASS path_policy linear_only=true build_from_path_uses_bond_graph=false"


def make_carbon_template(
    name: str,
    port_specs: tuple[tuple[str, tuple[float, float, float]], ...],
) -> mb.Compound:
    compound = mb.load("C", smiles=True)
    compound.name = name
    carbon = next(compound.particles_by_name("C"))
    for label, orientation in port_specs:
        remove_hydrogen_as_port(compound, carbon, label, np.asarray(orientation))
    assert len(unique_ports(compound)) == len(port_specs)
    assert len(compound.available_ports()) == len(port_specs)
    return compound


def prove_clone_and_alias_behavior(template: mb.Compound) -> str:
    decorated = mb.clone(template)
    decorated.spike_sidecar_is_required = "not cloned"
    cloned = mb.clone(decorated)
    assert not hasattr(cloned, "spike_sidecar_is_required")

    port = unique_ports(cloned)[0]
    before = len(cloned.available_ports())
    cloned.add(port, label="temporary-alias", containment=False)
    available = cloned.available_ports()
    assert len(available) == before + 1
    assert len({id(item) for item in available}) == before
    return "PASS native_findings arbitrary_attrs_cloned=false available_ports_aliases=count_twice"


def prove_branched_route() -> str:
    hub_template = make_carbon_template(
        "hub-template",
        (
            ("to-leaf-a", (1.0, 0.0, 0.0)),
            ("to-leaf-b", (-0.5, 0.866025403784, 0.0)),
            ("to-leaf-c", (-0.5, -0.866025403784, 0.0)),
        ),
    )
    leaf_templates = tuple(
        make_carbon_template(
            f"{name}-template",
            (("to-hub", (-1.0, float(index + 2), 0.5)),),
        )
        for index, name in enumerate(("leaf-a", "leaf-b", "leaf-c"))
    )
    snapshots = tuple(
        compound_snapshot(template) for template in (hub_template, *leaf_templates)
    )
    clone_finding = prove_clone_and_alias_behavior(leaf_templates[0])

    instances = {"hub": mb.clone(hub_template)}
    instances.update(
        {
            name: mb.clone(template)
            for name, template in zip(
                ("leaf-a", "leaf-b", "leaf-c"), leaf_templates
            )
        }
    )
    root = mb.Compound(name="branched-assembly")
    for name in sorted(instances):
        root.add(instances[name], label=name)
    assert len(root.children) == 4
    assert all(instance.parent is root for instance in instances.values())

    consumed = []
    for leaf_name in ("leaf-a", "leaf-b", "leaf-c"):
        hub_port = instances["hub"].labels[f"to-{leaf_name}"]
        leaf_port = instances[leaf_name].labels["to-hub"]
        consumed.extend((hub_port, leaf_port))
        mb.force_overlap(
            move_this=instances[leaf_name],
            from_positions=leaf_port,
            to_positions=hub_port,
            bond_order=1.0,
        )

    expected = {
        canonical_edge("hub", "leaf-a"),
        canonical_edge("hub", "leaf-b"),
        canonical_edge("hub", "leaf-c"),
    }
    inter = instance_edge_data(root, instances)
    assert set(inter) == expected
    assert all(order == 1.0 for order, _ in inter.values())
    assert all(
        np.isclose(length, BOND_LENGTH, atol=POSITION_TOLERANCE)
        for _, length in inter.values()
    )
    assert root.n_particles == 14
    assert root.n_bonds == 13
    assert {
        bond_order(data) for *_, data in root.bonds(return_bond_order=True)
    } == {1.0}
    assert_connected(root)
    assert_valence(root)
    assert all(unique_ports(instance) == [] for instance in instances.values())
    assert all(port.used and port.parent is None for port in consumed)
    assert tuple(
        compound_snapshot(template) for template in (hub_template, *leaf_templates)
    ) == snapshots

    return (
        "PASS branched atoms=14 bonds=13 fragments=4 inter_edges=3 "
        "ports_consumed=6 bond_order=1.0;" + clone_finding.removeprefix("PASS ")
    )


def relabel_port(compound: mb.Compound, old: str, new: str) -> mb.Port:
    assert new not in compound.labels
    port = compound.labels.pop(old)
    compound.labels[new] = port
    return port


def checked_closure(
    move_this: mb.Compound,
    from_port: mb.Port,
    to_port: mb.Port,
    *,
    tolerance: float = CLOSURE_TOLERANCE,
) -> float:
    distance = float(np.linalg.norm(from_port.center - to_port.center))
    if distance > tolerance:
        raise ValueError(
            f"pre-closure port distance {distance:.9f} exceeds {tolerance:.9f}"
        )
    mb.force_overlap(
        move_this=move_this,
        from_positions=from_port,
        to_positions=to_port,
        bond_order=1.0,
    )
    return distance


def prove_bad_closure_rejected(template: mb.Compound) -> None:
    first = mb.clone(template)
    second = mb.clone(template)
    root = mb.Compound(name="rejected-closure")
    root.add(first, label="first")
    root.add(second, label="second")
    first.translate_to([0.0, 0.0, 0.0])
    second.translate_to([1.0, 0.0, 0.0])
    first_port = first.labels["site-0"]
    second_port = second.labels["site-1"]
    before_xyz = root.xyz_with_ports.copy()
    before_bonds = root.n_bonds
    try:
        checked_closure(second, second_port, first_port)
    except ValueError as error:
        assert "pre-closure port distance" in str(error)
    else:
        raise AssertionError("unsafe closure reached force_overlap")
    assert np.array_equal(root.xyz_with_ports, before_xyz)
    assert root.n_bonds == before_bonds
    assert not first_port.used and not second_port.used


def prove_cycle_route(randomizer: random.Random) -> str:
    nodes = ("A", "B", "C", "D")
    requested_edges = [("A", "B"), ("B", "C"), ("C", "D"), ("D", "A")]
    insertion_orders = []
    for _ in range(2):
        shuffled = requested_edges.copy()
        randomizer.shuffle(shuffled)
        insertion_orders.append(shuffled)
    if insertion_orders[0] == insertion_orders[1]:
        insertion_orders[1].reverse()
    assert insertion_orders[0] != insertion_orders[1]

    trees = []
    graphs = []
    for insertion_order in insertion_orders:
        graph = nx.Graph()
        graph.add_nodes_from(reversed(nodes))
        graph.add_edges_from(insertion_order)
        graphs.append(graph)
        trees.append(deterministic_bfs_edges(graph, source="A"))
    assert trees[0] == trees[1] == (("A", "B"), ("A", "D"), ("B", "C"))
    graph = graphs[0]
    tree_edges = {canonical_edge(*edge) for edge in trees[0]}
    all_edges = {canonical_edge(*edge) for edge in graph.edges}
    non_tree_edges = sorted(all_edges - tree_edges)
    assert non_tree_edges == [("C", "D")]

    template = make_carbon_template(
        "ch2-template",
        (
            ("site-0", (1.0, 2.0, 3.0)),
            ("site-1", (-2.0, 1.0, 3.0)),
        ),
    )
    template_snapshot = compound_snapshot(template)
    prove_bad_closure_rejected(template)
    assert compound_snapshot(template) == template_snapshot

    coordinates = {
        "A": np.array([0.0, 0.0, 0.0]),
        "B": np.array([BOND_LENGTH, 0.0, 0.0]),
        "C": np.array([BOND_LENGTH, BOND_LENGTH, 0.0]),
        "D": np.array([0.0, BOND_LENGTH, 0.0]),
    }
    instances = {}
    for node in nodes:
        instance = mb.clone(template)
        for old_label, neighbor in zip(
            ("site-0", "site-1"), sorted(graph.neighbors(node))
        ):
            port = relabel_port(instance, old_label, f"to-{neighbor}")
            orient_port(port, coordinates[neighbor] - coordinates[node])
            port.update_separation(BOND_LENGTH / 2)
        instance.translate_to(coordinates[node])
        instances[node] = instance

    root = mb.Compound(name="cycle-assembly")
    for node in nodes:
        root.add(instances[node], label=node)
    assert len(root.children) == 4
    assert all(instance.parent is root for instance in instances.values())

    consumed = []
    for parent, child in trees[0]:
        parent_port = instances[parent].labels[f"to-{child}"]
        child_port = instances[child].labels[f"to-{parent}"]
        consumed.extend((parent_port, child_port))
        mb.force_overlap(
            move_this=instances[child],
            from_positions=child_port,
            to_positions=parent_port,
            bond_order=1.0,
        )

    # Tree placement chooses native port torsions. Re-map the bonded carbon
    # anchors to the requested square before evaluating the one closure.
    for node, instance in instances.items():
        carbon = next(instance.particles_by_name("C"))
        instance.translate(coordinates[node] - carbon.pos)
    closure_first, closure_second = non_tree_edges[0]
    orient_port(
        instances[closure_first].labels[f"to-{closure_second}"],
        coordinates[closure_second] - coordinates[closure_first],
    )
    orient_port(
        instances[closure_second].labels[f"to-{closure_first}"],
        coordinates[closure_first] - coordinates[closure_second],
    )

    closure_count = 0
    for first, second in non_tree_edges:
        first_port = instances[first].labels[f"to-{second}"]
        second_port = instances[second].labels[f"to-{first}"]
        consumed.extend((first_port, second_port))
        preclosure_distance = checked_closure(
            instances[second], second_port, first_port
        )
        assert preclosure_distance <= CLOSURE_TOLERANCE
        closure_count += 1
    assert closure_count == 1

    inter = instance_edge_data(root, instances)
    assert set(inter) == all_edges
    assert all(order == 1.0 for order, _ in inter.values())
    assert all(
        np.isclose(length, BOND_LENGTH, atol=POSITION_TOLERANCE)
        for _, length in inter.values()
    )
    assert root.n_particles == 12
    assert root.n_bonds == 12
    assert {
        bond_order(data) for *_, data in root.bonds(return_bond_order=True)
    } == {1.0}
    assert_connected(root)
    assert_valence(root)
    assert all(
        np.allclose(
            next(instances[node].particles_by_name("C")).pos,
            coordinates[node],
            atol=POSITION_TOLERANCE,
        )
        for node in nodes
    )
    assert cyclomatic_rank(root.bond_graph) == 1
    fragment_graph = nx.Graph()
    fragment_graph.add_edges_from(inter)
    assert cyclomatic_rank(fragment_graph) == 1
    assert all(unique_ports(instance) == [] for instance in instances.values())
    assert all(port.used and port.parent is None for port in consumed)
    assert compound_snapshot(template) == template_snapshot

    return (
        "PASS cycle atoms=12 bonds=12 fragments=4 tree_edges=3 closures=1 "
        "cyclomatic_rank=1 bond_order=1.0 bad_closure=rejected"
    )


def prove_crosslinked_route(randomizer: random.Random) -> str:
    nodes = ("A", "B", "C", "D")
    requested_edges = [
        (first, second)
        for index, first in enumerate(nodes)
        for second in nodes[index + 1 :]
    ]
    insertion_orders = []
    for _ in range(2):
        shuffled = requested_edges.copy()
        randomizer.shuffle(shuffled)
        insertion_orders.append(shuffled)
    if insertion_orders[0] == insertion_orders[1]:
        insertion_orders[1].reverse()
    assert insertion_orders[0] != insertion_orders[1]

    plans = []
    graphs = []
    for insertion_order in insertion_orders:
        graph = nx.Graph()
        graph.add_nodes_from(reversed(nodes))
        graph.add_edges_from(insertion_order)
        tree = deterministic_bfs_edges(graph, source="A")
        tree_set = {canonical_edge(*edge) for edge in tree}
        closures = tuple(
            sorted(
                canonical_edge(*edge)
                for edge in graph.edges
                if canonical_edge(*edge) not in tree_set
            )
        )
        graphs.append(graph)
        plans.append((tree, closures))
    expected_tree = (("A", "B"), ("A", "C"), ("A", "D"))
    expected_closures = (("B", "C"), ("B", "D"), ("C", "D"))
    assert plans[0] == plans[1] == (expected_tree, expected_closures)
    graph = graphs[0]
    all_edges = {canonical_edge(*edge) for edge in graph.edges}
    assert len(graph) == 4 and len(all_edges) == 6
    assert cyclomatic_rank(graph) == 3

    template = make_carbon_template(
        "ch-template",
        (
            ("site-0", (1.0, 2.0, 3.0)),
            ("site-1", (-2.0, 1.0, 3.0)),
            ("site-2", (3.0, -2.0, 1.0)),
        ),
    )
    template_snapshot = compound_snapshot(template)
    assert template.n_particles == 2 and template.n_bonds == 1

    height = np.sqrt(2.0 / 3.0) * BOND_LENGTH
    coordinates = {
        "A": np.array([0.0, 0.0, 0.0]),
        "B": np.array([BOND_LENGTH, 0.0, 0.0]),
        "C": np.array([BOND_LENGTH / 2, np.sqrt(3.0) * BOND_LENGTH / 2, 0.0]),
        "D": np.array(
            [BOND_LENGTH / 2, np.sqrt(3.0) * BOND_LENGTH / 6, height]
        ),
    }
    assert all(
        np.isclose(
            np.linalg.norm(coordinates[first] - coordinates[second]),
            BOND_LENGTH,
            atol=POSITION_TOLERANCE,
        )
        for first, second in requested_edges
    )

    instances = {}
    for node in nodes:
        instance = mb.clone(template)
        for old_label, neighbor in zip(
            ("site-0", "site-1", "site-2"), sorted(graph.neighbors(node))
        ):
            port = relabel_port(instance, old_label, f"to-{neighbor}")
            orient_port(port, coordinates[neighbor] - coordinates[node])
            port.update_separation(BOND_LENGTH / 2)
        carbon = next(instance.particles_by_name("C"))
        instance.translate(coordinates[node] - carbon.pos)
        instances[node] = instance

    root = mb.Compound(name="crosslinked-assembly")
    for node in nodes:
        root.add(instances[node], label=node)
    assert len(root.children) == 4
    assert all(instance.parent is root for instance in instances.values())

    consumed = []
    for parent, child in expected_tree:
        parent_port = instances[parent].labels[f"to-{child}"]
        child_port = instances[child].labels[f"to-{parent}"]
        consumed.extend((parent_port, child_port))
        mb.force_overlap(
            move_this=instances[child],
            from_positions=child_port,
            to_positions=parent_port,
            bond_order=1.0,
        )

    closure_distances = []
    for closure_index, (first, second) in enumerate(expected_closures):
        # Native tree and closure transforms may choose torsion. Restore the
        # plan geometry and every still-open closure direction before checking.
        for node, instance in instances.items():
            carbon = next(instance.particles_by_name("C"))
            instance.translate(coordinates[node] - carbon.pos)
        for pending_first, pending_second in expected_closures[closure_index:]:
            orient_port(
                instances[pending_first].labels[f"to-{pending_second}"],
                coordinates[pending_second] - coordinates[pending_first],
            )
            orient_port(
                instances[pending_second].labels[f"to-{pending_first}"],
                coordinates[pending_first] - coordinates[pending_second],
            )

        first_port = instances[first].labels[f"to-{second}"]
        second_port = instances[second].labels[f"to-{first}"]
        consumed.extend((first_port, second_port))
        closure_distances.append(
            checked_closure(instances[second], second_port, first_port)
        )
    assert len(closure_distances) == 3
    assert all(distance <= CLOSURE_TOLERANCE for distance in closure_distances)

    inter = instance_edge_data(root, instances)
    assert set(inter) == all_edges
    assert len(inter) == 6
    assert all(order == 1.0 for order, _ in inter.values())
    assert all(
        np.isclose(length, BOND_LENGTH, atol=POSITION_TOLERANCE)
        for _, length in inter.values()
    )
    assert root.n_particles == 8
    assert root.n_bonds == 10
    assert {
        bond_order(data) for *_, data in root.bonds(return_bond_order=True)
    } == {1.0}
    assert_connected(root)
    assert_valence(root)
    assert all(
        np.allclose(
            next(instances[node].particles_by_name("C")).pos,
            coordinates[node],
            atol=POSITION_TOLERANCE,
        )
        for node in nodes
    )
    assert cyclomatic_rank(root.bond_graph) == 3
    fragment_graph = nx.Graph()
    fragment_graph.add_edges_from(inter)
    assert len(fragment_graph) == 4
    assert fragment_graph.number_of_edges() == 6
    assert cyclomatic_rank(fragment_graph) == 3
    assert all(unique_ports(instance) == [] for instance in instances.values())
    assert len(consumed) == 12
    assert all(port.used and port.parent is None for port in consumed)
    assert compound_snapshot(template) == template_snapshot

    return (
        "PASS crosslinked atoms=8 bonds=10 fragments=4 inter_edges=6 "
        "tree_edges=3 closures=3 geometry_checks=3 cyclomatic_rank=3 "
        "ports_consumed=12 bond_order=1.0"
    )


def main() -> int:
    random.seed(SEED)
    np.random.seed(SEED)
    randomizer = random.Random(SEED)
    output_lines = sorted(
        (
            prove_branched_route(),
            prove_crosslinked_route(randomizer),
            prove_cycle_route(randomizer),
            prove_linear_route(),
            prove_path_policy_and_ignored_graph(),
        )
    )
    assert all(line.startswith("PASS ") for line in output_lines)
    print(f"Phase 0 native mBuild assembly spike (seed={SEED})")
    print("\n".join(output_lines))
    print("Native mBuild assembly spike: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

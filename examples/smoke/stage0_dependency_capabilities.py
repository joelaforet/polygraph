#!/usr/bin/env python3
"""Probe the Phase 0 dependency capabilities without importing Polygraph."""

from __future__ import annotations

import importlib
import importlib.metadata
import json
import random
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Callable


SEED = 20260714
PASS = "PASS"
FAIL = "FAIL"
UNAVAILABLE = "UNAVAILABLE"


@dataclass(frozen=True)
class DistributionInfo:
    version: str = "-"
    requires_python: str = "-"
    vcs_commit: str = "-"


@dataclass(frozen=True)
class Capability:
    name: str
    scope: str
    status: str
    version: str
    requires_python: str
    vcs_commit: str
    import_path: str
    detail: str


Probe = Callable[[], tuple[ModuleType, str]]


def distribution_info(distribution_name: str) -> DistributionInfo | None:
    try:
        distribution = importlib.metadata.distribution(distribution_name)
    except importlib.metadata.PackageNotFoundError:
        return None

    vcs_commit = "-"
    direct_url = distribution.read_text("direct_url.json")
    if direct_url:
        try:
            vcs_commit = json.loads(direct_url).get("vcs_info", {}).get(
                "commit_id", "-"
            )
        except (json.JSONDecodeError, TypeError):
            vcs_commit = "invalid-direct-url"

    return DistributionInfo(
        version=distribution.version,
        requires_python=distribution.metadata.get("Requires-Python") or "-",
        vcs_commit=vcs_commit,
    )


def module_path(module: ModuleType) -> str:
    source = getattr(module, "__file__", None)
    return str(Path(source).resolve()) if source else "-"


def module_version(module: ModuleType) -> str:
    version = getattr(module, "__version__", None)
    if version is None:
        version = getattr(getattr(module, "version", None), "version", None)
    return str(version) if version is not None else "-"


def run_probe(
    name: str,
    scope: str,
    distribution_name: str,
    probe: Probe,
) -> Capability:
    info = distribution_info(distribution_name)
    try:
        module, detail = probe()
    except Exception as error:  # Each row must report independently.
        status = (
            UNAVAILABLE
            if scope == "optional"
            and info is None
            and isinstance(error, ModuleNotFoundError)
            else FAIL
        )
        return Capability(
            name=name,
            scope=scope,
            status=status,
            version=info.version if info else "-",
            requires_python=info.requires_python if info else "-",
            vcs_commit=info.vcs_commit if info else "-",
            import_path="-",
            detail=f"{type(error).__name__}: {str(error).replace(chr(10), ' ')}",
        )

    info = info or DistributionInfo(version=module_version(module))
    return Capability(
        name=name,
        scope=scope,
        status=PASS,
        version=info.version,
        requires_python=info.requires_python,
        vcs_commit=info.vcs_commit,
        import_path=module_path(module),
        detail=detail,
    )


def probe_python() -> tuple[ModuleType, str]:
    assert sys.version_info >= (3, 12), sys.version
    return sys, f"version={sys.version.split()[0]} executable={Path(sys.executable).resolve()}"


def probe_numpy() -> tuple[ModuleType, str]:
    import numpy

    actual = numpy.random.default_rng(SEED).integers(0, 2**31, size=6).tolist()
    expected = [280004582, 2057685505, 960747980, 2074053359, 1519722298, 455522190]
    assert actual == expected, actual
    return numpy, f"default_rng_seed={SEED} values={actual}"


def probe_networkx() -> tuple[ModuleType, str]:
    import networkx

    nodes = [("alpha", {"mass": 1}), ("beta", {"mass": 2}), ("gamma", {"mass": 3})]
    edges = [("alpha", "beta", {"order": 1}), ("beta", "gamma", {"order": 2})]
    randomizer = random.Random(SEED)
    randomizer.shuffle(nodes)
    randomizer.shuffle(edges)

    graph = networkx.Graph()
    graph.add_nodes_from(nodes)
    graph.add_edges_from(edges)
    canonical_nodes = tuple(
        (node, tuple(sorted(data.items())))
        for node, data in sorted(graph.nodes(data=True))
    )
    canonical_edges = tuple(
        sorted(
            (min(left, right), max(left, right), tuple(sorted(data.items())))
            for left, right, data in graph.edges(data=True)
        )
    )
    assert canonical_nodes == (
        ("alpha", (("mass", 1),)),
        ("beta", (("mass", 2),)),
        ("gamma", (("mass", 3),)),
    )
    assert canonical_edges == (
        ("alpha", "beta", (("order", 1),)),
        ("beta", "gamma", (("order", 2),)),
    )
    return networkx, "canonical_nodes=3 canonical_edges=2"


def probe_mbuild() -> tuple[ModuleType, str]:
    import mbuild
    import numpy
    from mbuild.path import Path as MBuildPath

    assert isinstance(mbuild.Polymer(), mbuild.Polymer)
    assert callable(mbuild.Polymer.build_from_path)

    path = MBuildPath(coordinates=numpy.array([[0.0, 0.0, 0.0], [0.2, 0.0, 0.0]]))
    path.add_edge(0, 1)
    assert path.coordinates.shape == (2, 3)
    assert sorted(path.bond_graph.edges()) == [(0, 1)]

    anchor = mbuild.Compound(name="anchor", pos=[0.0, 0.0, 0.0])
    port = mbuild.Port(anchor=anchor)
    assert port.anchor is anchor
    moving = mbuild.Compound(name="moving", pos=[1.0, 0.0, 0.0])
    mbuild.force_overlap(moving, moving, anchor, add_bond=False)
    assert numpy.allclose(moving.pos, anchor.pos)
    return mbuild, "Polymer/Path/Port/force_overlap in-memory APIs"


def probe_cgsmiles() -> tuple[ModuleType, str]:
    import cgsmiles
    import networkx
    from cgsmiles import MoleculeResolver
    from cgsmiles.read_cgsmiles import read_cgsmiles
    from cgsmiles.write_cgsmiles import write_cgsmiles, write_cgsmiles_graph

    linear_graph = read_cgsmiles("{[#A][#B]}")
    assert sorted(linear_graph.edges()) == [(0, 1)]
    assert sorted(read_cgsmiles(write_cgsmiles_graph(linear_graph)).edges()) == [(0, 1)]

    resolver = MoleculeResolver.from_string(
        "{[#PEO][#PEO]}.{#PEO=[>]COC[<]}"
    )
    native_text = write_cgsmiles(resolver.molecule, resolver.fragment_dicts)
    assert len(MoleculeResolver.from_string(native_text).molecule) == 2
    meta_graph, molecule_graph = resolver.resolve()
    elements = sorted(data["element"] for _, data in molecule_graph.nodes(data=True))
    assert len(meta_graph) == 2
    assert networkx.is_connected(molecule_graph)
    assert elements == sorted(["C"] * 4 + ["O"] * 2 + ["H"] * 10)
    return cgsmiles, "native_read_write linear_meta_nodes=2 resolved_atoms=16"


def probe_rdkit() -> tuple[ModuleType, str]:
    import rdkit
    from rdkit import Chem

    info = Chem.AtomPDBResidueInfo(" CA ", 7, "A", "GLY", 11, "B", "SEG", 0, 1, True)
    atom = Chem.Atom(6)
    atom.SetMonomerInfo(info)
    restored = atom.GetPDBResidueInfo()
    assert restored is not None
    assert restored.GetName() == " CA "
    assert restored.GetSerialNumber() == 7
    assert restored.GetResidueName() == "GLY"
    assert restored.GetResidueNumber() == 11
    assert restored.GetChainId() == "B"
    assert restored.GetIsHeteroAtom()
    return rdkit, "AtomPDBResidueInfo in-memory round-trip"


def probe_ipywidgets() -> tuple[ModuleType, str]:
    import ipywidgets

    observed: list[int] = []
    source = ipywidgets.IntSlider(value=1)
    target = ipywidgets.IntSlider(value=0)
    source.observe(lambda change: observed.append(change["new"]), names="value")
    source.value = 3
    state = source.get_state(key="value")
    target.set_state(state)
    assert observed == [3]
    assert state == {"value": 3}
    assert target.value == 3
    source.close()
    target.close()
    return ipywidgets, "trait_notification_and_state_sync value=3"


def probe_jupyterlab() -> tuple[ModuleType, str]:
    import jupyterlab
    from jupyterlab.labapp import LabApp

    assert isinstance(LabApp.name, str)
    assert callable(LabApp.initialize)
    return jupyterlab, f"LabApp.name={LabApp.name}"


def import_only(module_name: str) -> Probe:
    def probe() -> tuple[ModuleType, str]:
        module = importlib.import_module(module_name)
        return module, f"import={module_name}"

    return probe


def main() -> int:
    python_module, python_detail = probe_python()
    results = [
        Capability(
            name="python",
            scope="required",
            status=PASS,
            version=sys.version.split()[0],
            requires_python=">=3.12",
            vcs_commit="-",
            import_path=str(Path(sys.executable).resolve()),
            detail=python_detail,
        )
    ]
    required = (
        ("cgsmiles", "cgsmiles", probe_cgsmiles),
        ("ipywidgets", "ipywidgets", probe_ipywidgets),
        ("jupyterlab", "jupyterlab", probe_jupyterlab),
        ("mbuild", "mbuild", probe_mbuild),
        ("networkx", "networkx", probe_networkx),
        ("numpy", "numpy", probe_numpy),
        ("rdkit", "rdkit", probe_rdkit),
    )
    optional = (
        ("anywidget", "anywidget", "anywidget"),
        ("gmso", "gmso", "gmso"),
        ("hoomd", "hoomd", "hoomd"),
        ("ipycytoscape", "ipycytoscape", "ipycytoscape"),
        ("jupytext", "jupytext", "jupytext"),
        ("openff-toolkit", "openff-toolkit", "openff.toolkit"),
        ("sphinx", "sphinx", "sphinx"),
    )
    results.extend(
        run_probe(name, "required", distribution_name, probe)
        for name, distribution_name, probe in required
    )
    results.extend(
        run_probe(name, "optional", distribution_name, import_only(module_name))
        for name, distribution_name, module_name in optional
    )

    print(f"Phase 0 dependency capability matrix (seed={SEED})")
    for result in sorted(results, key=lambda item: item.name):
        print(
            f"{result.name} [{result.scope}] {result.status} "
            f"version={result.version} requires_python={result.requires_python} "
            f"vcs_commit={result.vcs_commit} import_path={result.import_path} "
            f"detail={result.detail}"
        )

    failed_required = [
        result.name
        for result in results
        if result.scope == "required" and result.status != PASS
    ]
    if failed_required:
        print(f"Required capability failures: {','.join(sorted(failed_required))}")
        return 1
    print("Required capabilities: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

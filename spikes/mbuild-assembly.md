# Phase 0 native mBuild assembly spike

## Evidence boundary

- Date: 2026-07-14
- Python: 3.12.13
- mBuild: 1.3.1 develop
- mBuild commit: `d251a54562ac1ba276887673ca2d3d567bd366e3`
- Interpreter: `/projects/jola3134/software/anaconda/envs/mosdef/bin/python`
- Fixed seed: `20260714`

This spike establishes narrow native mBuild assembly routes. The helpers in
`examples/smoke/stage0_mbuild_assembly.py` are spike-local validation evidence,
not a proposed production or public API. The script operates entirely in
memory and writes no output files.

Run from the repository root:

```bash
/projects/jola3134/software/anaconda/envs/mosdef/bin/python examples/smoke/stage0_mbuild_assembly.py
```

Expected output:

```text
Phase 0 native mBuild assembly spike (seed=20260714)
PASS branched atoms=14 bonds=13 fragments=4 inter_edges=3 ports_consumed=6 bond_order=1.0;native_findings arbitrary_attrs_cloned=false available_ports_aliases=count_twice
PASS crosslinked atoms=8 bonds=10 fragments=4 inter_edges=6 tree_edges=3 closures=3 geometry_checks=3 cyclomatic_rank=3 ports_consumed=12 bond_order=1.0
PASS cycle atoms=12 bonds=12 fragments=4 tree_edges=3 closures=1 cyclomatic_rank=1 bond_order=1.0 bad_closure=rejected
PASS linear open_atoms=24 open_bonds=23 capped_atoms=26 capped_bonds=25 repeats=4 inter_repeat_order=0.0 known_gap=requested_1
PASS path_policy linear_only=true build_from_path_uses_bond_graph=false
Native mBuild assembly spike: PASS
```

All `PASS` evidence rows are sorted before printing. An assertion, rejected
native assumption, or unexpected native exception exits nonzero naturally.

## Native APIs exercised

The linear route loads the tagged SMILES `C{head}C{tail}` with
`mb.load(..., smiles=True)`, registers it through `mb.Polymer.add_monomer`,
constructs a native `mbuild.path.Path`, and calls
`Polymer.build_from_path`. The requested monomer bond order is 1. The open
four-repeat chain has 24 atoms and 23 bonds, exactly one direct child per
repeat, two exposed endpoint ports, connected topology, and repeat centers at
the four requested path coordinates. Native hydrogen capping gives 26 atoms
and 25 bonds, no endpoint ports, carbon valence four, connected topology, and
the same four repeat-core centers. The two cap hydrogens are appended inside
the terminal repeat children, so full terminal-child centers include those
caps; the center assertion deliberately measures the unchanged six-atom
repeat core.

The branched, cyclic, and multiply-crosslinked routes use native `mb.clone`,
hydrogen removal, `Port.update_orientation`, `Port.update_separation`, and
`mb.force_overlap`. No replacement port is constructed manually. Removing a
bonded hydrogen causes native `Compound.remove`/`remove_bond` behavior to add a
replacement port on the carbon anchor. The spike discovers that exact new
port, gives it a stable explicit site label, updates its direction and
separation, and removes the generated positional label alias.

The branched fixture clones one three-site central template and three
separately reusable one-site leaf templates. All four instances are direct
children of one root before any connection. Three explicit
`force_overlap(..., bond_order=1.0)` calls produce the complete requested
hub-to-leaf edge set. The result has 14 atoms, 13 bonds, three 0.154 nm
inter-fragment bonds of order 1.0, correct carbon/hydrogen valence, connected
topology, and no remaining instance ports. Saved references show each of the
six consumed ports is marked used and removed from its parent. Structural,
bond, coordinate, port-label, direction, separation, and used-state snapshots
show that all four source templates remain unchanged.

The cyclic fixture creates four CH2-like instances with ports explicitly
labelled for their graph neighbors. It builds the square request graph twice
with different edge insertion orders. A local canonical BFS visits sorted
neighbors, producing the same `A-B`, `A-D`, `B-C` spanning tree each time.
Those three edges are connected with native `force_overlap`. Native port
matching chooses connection torsion, so after tree assembly the carbon anchors
are mapped to the requested 0.154 nm square geometry. The only non-tree edge,
`C-D`, is then checked for coincident closure ports before exactly one closure
call. The result has 12 atoms, 12 bonds, four order-1.0 inter-fragment edges of
length 0.154 nm, cyclomatic rank one at both atom and fragment levels, four
direct instance children, correct valence, and no unconsumed ports.

The multiply-crosslinked fixture is a distinct K4 network, not another
single-cycle case. It clones four CH-like carbon instances from one unchanged
three-port template and labels each port for one of the other three instances.
Two shuffled input edge orders produce the same sorted-neighbor BFS tree
`A-B`, `A-C`, `A-D` and the same sorted closure plan `B-C`, `B-D`, `C-D`.
The tree uses three explicit native `force_overlap` calls. Before each of the
three closures, the bonded carbon anchors are restored to exact
regular-tetrahedron vertices with every pair separated by 0.154 nm, and all
still-open closure ports are oriented toward their requested neighbors. Each
closure passes the pre-closure port-distance gate before exactly one explicit
order-1.0 `force_overlap` call.

The resulting K4 has four direct fragment children, six unique inter-fragment
edges, three non-tree closures, and fragment-level cyclomatic rank three. Its
four carbons and four retained hydrogens give 8 atoms and 10 bonds, connected
atom-level topology with cyclomatic rank three, carbon valence four, and
hydrogen valence one. Every inter-fragment edge occurs exactly once at order
1.0 and length 0.154 nm. All twelve ports are marked used and removed, while
the source template's structure, coordinates, bonds, labels, port directions,
separations, and used states remain unchanged.

## Critical findings

- `Polymer.build_from_path` uses `path.coordinates`; it does not consult
  `Path.bond_graph`. A deliberately disconnected decoy bond graph still builds
  the coordinate-index linear chain. The graph cannot be treated as an
  assembly topology contract.
- `mb.clone` preserves supported mBuild structure and labels but does not
  preserve arbitrary Python attributes attached to a template. Assembly
  identity and requested-edge metadata need an explicit sidecar.
- Successful port-to-port `force_overlap` marks both ports used and removes
  them from their parents. Validation must not expect consumed ports to remain
  in the hierarchy, although saved references retain `used=True`.
- `available_ports()` iterates label values, not unique port identities. If a
  port has two direct aliases, it is returned twice. Stable relabelling must
  avoid aliases, and validation should compare unique identities when aliases
  may exist.
- `force_overlap` defaults `bond_order=None`, which reaches `add_bond` as
  order `0.0`. Arbitrary-graph assembly must always pass an explicit
  `bond_order` from the assembly plan.
- Native `Polymer` currently creates every inter-repeat bond with order `0.0`
  even when `Polymer.add_monomer(..., bond_order=1)` requested order 1. The
  spike reports the three observed `0.0` bonds as a known capability gap. It
  does not silently rewrite or normalize them.
- A closure `force_overlap` can move a fragment that already has tree bonds.
  It is safe only after planned geometry has made the closure ports coincident
  within an accepted distance tolerance. The negative check separates two
  candidate closure ports, rejects their pre-closure distance before calling
  `force_overlap`, and verifies coordinates, bonds, and port state are
  unchanged.

## Recommended production boundary

Production should consume an immutable, explicit `AssemblyPlan` containing
canonical instance IDs, template references, requested site labels, edge bond
orders, coordinates, and route choice. Metadata must remain in that plan or
other explicit sidecars rather than arbitrary attributes on mutable mBuild
objects. A private adapter should clone templates, perform native assembly,
and strictly postvalidate hierarchy, exact inter-instance edges, bond lengths,
bond orders, valence, connectivity, port consumption, and source-template
immutability.

Route eligibility should be deliberately narrow:

- Use `Polymer` only for a validated connected simple path: one node is
  allowed, otherwise there must be `N-1` edges, exactly two degree-one nodes,
  and all other nodes degree two. Reject branched, cyclic, disconnected, and
  otherwise ambiguous graphs before calling `build_from_path`.
- Use explicitly labelled `Port` objects and
  `force_overlap(..., bond_order=...)` for arbitrary graph plans. Build a
  deterministic spanning tree, establish planned geometry, distance-check
  each sorted non-tree closure, close each requested edge once, and strictly
  compare the resulting edge set with the plan. Multi-cycle plans must repeat
  geometry establishment and port orientation after any native transform that
  can perturb later closure sites; a single successful closure is not evidence
  that the remaining closure geometry is still acceptable.
- Normalize bond orders from the immutable plan in a later production adapter
  after native assembly and validation. Do not normalize the observed Polymer
  `0.0` behavior inside this evidence spike, because doing so would conceal
  the dependency capability gap.

## Limitations

- These are fixed in-memory methane/ethane-scale fixtures, not a survey of
  stereochemistry, aromaticity, charged fragments, periodic bonds, force-field
  typing, minimization, or large-system behavior.
- Path placement and square/tetrahedron remapping are geometry evidence, not a
  relaxation strategy. Native port matching may select torsion, and production
  geometry needs an explicit policy before every closure. The K4 proof shows
  three deterministic closures, not general strained-network embeddability.
- The spike validates the exact installed mBuild commit above. A released or
  later development build needs the same probe before its behavior is assumed.
- The script uses no Polygraph package because no production assembly adapter
  is being defined in Phase 0.

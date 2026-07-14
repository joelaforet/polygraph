# Phase 0 deterministic exact-site CGSmiles spike

## Evidence boundary

- Date: 2026-07-14
- Python: 3.12.13
- CGSmiles: 1.0.3.dev2
- CGSmiles commit: `48657d6f83047f144533c70787f2f94e59e7e8f5`
- Interpreter: `/projects/jola3134/software/anaconda/envs/mosdef/bin/python`
- Fixed seed: `20260714`

This spike is evidence for a narrow adapter strategy. The helper functions in
`examples/smoke/stage0_exact_sites.py` are intentionally local to the spike and
are not proposed as public or production package API. The probe uses native
`read_fragments`, `write_cgsmiles_graph`, `compatible`, and
`MoleculeResolver.from_fragment_dicts(...).resolve_all()` calls. It writes no
files.

Run from the repository root:

```bash
/projects/jola3134/software/anaconda/envs/mosdef/bin/python examples/smoke/stage0_exact_sites.py
```

Expected output:

```text
Phase 0 exact-site CGSmiles spike (seed=20260714)
PASS fixture=branched insertion_orders=2 nodes=4 edges=3
PASS fixture=cyclic insertion_orders=2 nodes=3 edges=3
PASS fixture=linear insertion_orders=2 nodes=3 edges=2
PASS negative=legacy_false
PASS negative=missing_match
PASS negative=native_first_match
PASS negative=site_reuse
Exact-site resolution spike: PASS
```

An assertion or unexpected native exception exits nonzero naturally.

## Native behavior observed

The test fragment has three compatible `$` sites on distinguishable local
`C`, `O`, and `N` nodes. Direct native resolution established the following:

- Attributes on a coarse edge do not select fragment sites. They are not
  represented by `write_cgsmiles_graph`, and the resolver does not consult
  them when matching descriptors.
- `match_bonding_descriptors` returns the first compatible pair in fragment
  node and descriptor insertion order. Reversing local node insertion changes
  the ambiguous bond from `C-C` to `N-N`.
- `legacy=False` compares only the descriptor operator. It therefore treats
  differently suffixed `$` labels as compatible and cannot enforce exact edge
  labels. Exact-site preparation must require `legacy=True`.
- A missing descriptor match raises internally but is caught by the resolver,
  which silently skips that coarse edge and continues. Resolver completion is
  not proof that every requested bond exists.
- Resolution mutates resolver working state across levels. The spike gives it
  disposable graph copies and treats both caller inputs and the resulting
  assembly description as immutable boundaries.

## Deterministic strategy

The spike maps every public node ID to a canonical, 1-based integer build ID.
It reserves numeric node 0 for a zero-order virtual node, so no real fragment
expansion relies on the upstream falsey `fragid == 0` branch. Numeric build IDs
are internal only; post-validation identifies resolved atoms through native
`mapping` records and unique instance names.

For each build node the spike deep-copies one graph produced by native
`read_fragments` and gives it a safe unique name such as `I0001_TRI`. Every
descriptor is first quarantined with an instance-, local-node-, and
descriptor-unique legacy label. Each requested endpoint pair then receives
one edge-unique `$E...` label after native `compatible(..., legacy=True)`
validation. Requested local-site reuse is rejected before resolver creation.

Per-instance fragment names are required because the fragment dictionary is
keyed by name: repeated coarse nodes otherwise share one descriptor namespace
and cannot carry independent edge choices. Per-edge labels are required
because one common compatible label leaves selection to native first-match
iteration. Quarantine labels prevent unused compatible sites from stealing a
requested edge.

After native `resolve_all()`, strict validation maps every output node back to
its instance name and original local node. It requires the exact requested
atom pair, the expected consumed edge label, no extra or missing interfragment
pairs, and exactly one interfragment bond per coarse edge. The missing-match
negative demonstration deliberately breaks one prepared label: native
resolution returns normally, while strict post-validation rejects it.

Linear, branched, and cyclic graphs all repeat `TRI`. Each fixture runs with
two independently shuffled public-node and edge insertion orders. Canonical
build IDs, instance names, edge labels, output nodes, and output edges compare
identically after normalization.

## Upstream constraints

- `merge_graphs` tests `if fragid`, so numeric `0` is falsey and follows a
  different offset path after another fragment has already expanded.
- String coarse IDs are not supported by numeric offset internals such as
  `max`, addition, sorting, and fragment offset calculations.
- `read_fragments` silently retains the first graph when a duplicate fragment
  name is supplied; later definitions with that name are ignored.
- `write_cgsmiles_fragments` traverses and serializes graph structure rather
  than preserving local-node IDs. A read-back can renumber local atoms, and
  fragment dictionary insertion order is not a canonical ordering contract.

These constraints rule out using public IDs, shared fragment names, local IDs
after a write/read fragment round trip, or dictionary order as assembly
identity.

## Recommended production boundary

Production should use a private adapter that wraps, but does not replace, the
native CGSmiles APIs. Its input should be an immutable assembly request. It
should canonicalize build IDs, clone per-instance fragments, apply exact
legacy labels, invoke the native resolver, and perform the strict mapping and
edge validation demonstrated here. Its output should be an immutable
`AssemblyPlan`; mutable NetworkX and resolver objects should remain private
implementation details.

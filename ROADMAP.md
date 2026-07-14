# PolyGraph Implementation Roadmap

Repository-level execution plan for building and releasing PolyGraph across multiple sessions. This roadmap uses dependency and verification gates, not calendar estimates.

## Traceability

| Field | Value |
| --- | --- |
| Roadmap schema/version | `1.3` |
| Last updated | `2026-07-14` |
| Current stage | `Stage 1: foundation` |
| Last completed stage | `Stage 0: risk spikes` |
| Next recommended item | `Stage 1 package and Pixi bootstrap` |
| Integration branch | `dev` |
| Active phase branch | `phase/0-risk-spikes` (closing; PR pending) |

## Purpose And Checkbox Rules

This file is the persistent handoff, ordering, and acceptance record for implementation work. Keep it executable: every completed item must point to code, verification, a smoke path, or documentation that exists in the repository.

- [ ] means incomplete. It may be started, blocked, or partially implemented.
- [x] means an implementation is complete with evidence, or a stable decision is accepted and present in the Resolved Decision Log.
- Check an implementation feature only after its implementation, automated tests, user-facing smoke path, and documentation are all complete, and cite a Verification Evidence Log ID such as `[V001]` nearby.
- Check a stage exit gate only after every required item in that stage is checked and its verification evidence IDs are recorded.
- Never check an item merely because an API stub, design note, or happy-path implementation exists.
- Update the traceability table whenever current stage, last completed stage, or next recommended item changes.
- Record exact commands, outcomes, and artifacts in the Verification Evidence Log. A commit/PR description alone is not persistent roadmap evidence.
- Preserve unchecked boxes for deferred work. Do not delete an incomplete requirement to make a stage appear complete.
- Add newly discovered work to the earliest stage whose exit gate depends on it.
- Use `[PARTIAL: short reason]` after an unchecked item when useful work exists but completion criteria are unmet.
- Use `[BLOCKED: owner/reason]` after an unchecked item when progress requires an external decision or dependency.
- Use `[DECISION: question]` after an unchecked item when a durable choice is still open.
- Remove status annotations only when resolved; add the resolution to the decisions and blockers register.

## Requirement Authority

- The central smoke table is a navigation index; each detailed per-stage checklist is the feature authority.
- Definition of Done is a reusable quality criteria template, not persistent completion state.
- Release Acceptance Tests are the stable v1 release gate.
- If duplicated text conflicts, the detailed per-stage requirement controls until the roadmap is reconciled.
- Stable decisions are tracked through the Resolved Decision Log rather than implementation evidence IDs.

## Session Operating Procedure

1. Read this roadmap, especially traceability, the current stage, and the blockers register.
2. Inspect `git status`, unstaged and staged diffs, and recent history before editing.
3. Follow the branch workflow: `dev` is cut from `main`; each `phase/<number>-<name>` branch is cut from `dev`; agents make atomic commits on the active phase branch. Do not merge a phase branch into `dev` or `main`, and do not tag a release, without the project owner's explicit decision.
4. Do not revert or overwrite unrelated work. Stop and report a direct conflict.
5. Choose the next unchecked item whose dependencies and preceding exit gates are satisfied. Cross-stage work may overlap only where that stage explicitly permits it.
6. State the acceptance path before implementation: tests, docs, and deterministic smoke artifact.
7. Make the smallest cohesive implementation and use atomic commits.
8. Add or update a deterministic example under `examples/smoke/` for each feature stage.
9. Run the applicable automated checks and the user-facing smoke path.
10. Add a Verification Evidence Log row with exact commands, outcomes, and artifacts; never claim or check completion without its evidence ID.
11. Update this roadmap in the feature commit, or in an immediate follow-up roadmap-only commit.
12. Reinspect the final diff and status. Commit only intended files and do not push unless requested.

## Verification Evidence Log

This log is mandatory. Use sequential, never-reused IDs. Every checked implementation or release item must cite a nearby evidence ID such as `[V001]`, or map unambiguously to a row naming that exact item. Documentation-only roadmap maintenance may be logged without marking feature work complete.

| ID | Date | Roadmap item/stage | Commit/PR | Exact command(s) | Outcome/artifact |
| --- | --- | --- | --- | --- | --- |
| V000 | 2026-07-14 | Roadmap v1.0 document only; no feature or stage completion | `337ef12` | `git diff --cached --check -- ROADMAP.md`; `file ROADMAP.md` | Whitespace check passed; `ROADMAP.md` reported as ASCII text. |
| V001 | 2026-07-14 | Stage 0 dependency capability matrix | `6fe04e1` | `pixi run --locked --manifest-path spikes/environment/pixi.toml python examples/smoke/stage0_dependency_capabilities.py` | PASS with seed `20260714`; required capabilities and selected optional integrations report versions/provenance, while unselected ipycytoscape is explicitly unavailable. Artifact: `spikes/dependency-capabilities.md`. |
| V002 | 2026-07-14 | Stage 0 exact CGSmiles endpoint sites | `cfb3a61` | `pixi run --locked --manifest-path spikes/environment/pixi.toml python examples/smoke/stage0_exact_sites.py` | PASS for repeated-fragment linear, branched, and cyclic fixtures under two insertion orders and four explicit negative cases on CGSmiles 1.0.2. Artifact: `spikes/exact-site-resolution.md`. |
| V003 | 2026-07-14 | Stage 0 native mBuild assembly routes | `2a46852`, `e6800f7` | `pixi run --locked --manifest-path spikes/environment/pixi.toml python examples/smoke/stage0_mbuild_assembly.py` | PASS for Polymer/Path linear, Port/force_overlap branched and cyclic, and K4 crosslinked assembly with three closures. Native Polymer inter-repeat bond order remains a documented `0.0` gap. Artifact: `spikes/mbuild-assembly.md`. |
| V004 | 2026-07-14 | Stage 0 molecular metadata round trips | `b4481c7` | `pixi run --locked --manifest-path spikes/environment/pixi.toml python examples/smoke/stage0_metadata_roundtrip.py` | PASS for declared CGSmiles, mBuild, RDKit PDB/SDF, and OpenFF preservation/loss contracts with seed `20260714`. Artifact: `spikes/metadata-roundtrip.md`. |
| V005 | 2026-07-14 | Stage 0 literal notebook editor candidate and headless checks | `14b20ba` | `pixi run --locked --manifest-path spikes/environment/pixi.toml python -m unittest spikes.widget.test_editor`; `pixi exec --spec nodejs node --test spikes/widget/test/editor.test.mjs`; `pixi run --locked --manifest-path spikes/environment/pixi.toml jupytext --paired-paths examples/smoke/stage0_drag_drop.py`; `pixi run --locked --manifest-path spikes/environment/pixi.toml jupytext --test --to py:percent -x examples/smoke/stage0_drag_drop.ipynb`; `pixi run --locked --manifest-path spikes/environment/pixi.toml jupytext --diff examples/smoke/stage0_drag_drop.py examples/smoke/stage0_drag_drop.ipynb` | PASS: 7 Python tests, 4 pure Node tests, paired path, round trip, and empty pair diff. anywidget 0.11 with bundled Cytoscape 3.34 implements native drag/drop; live JupyterLab and VS Code interaction remains unproven. Artifact: `spikes/notebook-editor.md`. |
| V006 | 2026-07-14 | Stage 0 clean provisional dependency lock | `7ad8962` | `pixi install --locked --manifest-path spikes/environment/pixi.toml`; `pixi run --locked --manifest-path spikes/environment/pixi.toml python -m pip check` | PASS: locked linux-64 environment installed and reported `No broken requirements found.` Manifest and lock are the accepted provisional Stage 1 input; final release ranges remain open. |
| V007 | 2026-07-14 | Stage 0 documentation dependency compatibility | `e0665a1` | `pixi run --locked --manifest-path spikes/environment/pixi.toml python -c "import myst_parser,sphinx,sphinx_rtd_theme; assert (sphinx.__version__,myst_parser.__version__,sphinx_rtd_theme.__version__)==('8.2.3','5.1.0','3.1.0')"` | PASS in the locked environment; the exact Sphinx 8.2.3, MyST 5.1, and Read the Docs theme 3.1 set is compatible and installed. |
| V008 | 2026-07-14 | Stage 0 notebook source-root discovery regression fix | `5c4b5b2` | `pixi run --locked --manifest-path spikes/environment/pixi.toml python examples/smoke/stage0_drag_drop.py`; from `examples/smoke`: `pixi run --locked --manifest-path ../../spikes/environment/pixi.toml python stage0_drag_drop.py`; `tmp=$(mktemp -d); pixi run --locked --manifest-path spikes/environment/pixi.toml jupyter nbconvert --to notebook --execute --output-dir "$tmp" examples/smoke/stage0_drag_drop.ipynb`; `pixi run --locked --manifest-path spikes/environment/pixi.toml jupytext --paired-paths examples/smoke/stage0_drag_drop.py`; `pixi run --locked --manifest-path spikes/environment/pixi.toml jupytext --test --to py:percent -x examples/smoke/stage0_drag_drop.ipynb`; `pixi run --locked --manifest-path spikes/environment/pixi.toml jupytext --diff examples/smoke/stage0_drag_drop.py examples/smoke/stage0_drag_drop.ipynb`; `pixi run --locked --manifest-path spikes/environment/pixi.toml python -m unittest spikes.widget.test_editor`; `git diff --check` | PASS: locked execution succeeded from repository root and `examples/smoke`, temporary nbconvert execution succeeded, the pair resolved and round-tripped with an empty diff, 7 widget tests passed, and the diff check passed. The pair discovers repository root without hard-coded paths when kernel cwd is either location. |
| V009 | 2026-07-14 | Stage 0 notebook UI owner acceptance | `14b20ba`, `5c4b5b2` | Project-owner manual smoke with the registered Phase 0 kernel and `examples/smoke/stage0_drag_drop.ipynb` | PASS for Stage 0 acceptance: the owner ran the notebook, accepted the anywidget/Cytoscape interaction direction as essentially what was envisioned, and authorized moving to Stage 1. This does not claim molecule export or the broader Stage 9 host matrix. |

## How To Smoke-Test Current Work

### Stage 0 Locked Environment (Available Now)

Run these commands from the repository root against the nested disposable Phase 0 manifest:

```bash
pixi install --locked --manifest-path spikes/environment/pixi.toml
pixi run --locked --manifest-path spikes/environment/pixi.toml python -m pip check
pixi run --locked --manifest-path spikes/environment/pixi.toml python examples/smoke/stage0_dependency_capabilities.py
pixi run --locked --manifest-path spikes/environment/pixi.toml python examples/smoke/stage0_exact_sites.py
pixi run --locked --manifest-path spikes/environment/pixi.toml python examples/smoke/stage0_mbuild_assembly.py
pixi run --locked --manifest-path spikes/environment/pixi.toml python examples/smoke/stage0_metadata_roundtrip.py
pixi run --locked --manifest-path spikes/environment/pixi.toml python -m unittest spikes.widget.test_editor
pixi exec --spec nodejs node --test spikes/widget/test/editor.test.mjs
pixi run --locked --manifest-path spikes/environment/pixi.toml jupytext --paired-paths examples/smoke/stage0_drag_drop.py
pixi run --locked --manifest-path spikes/environment/pixi.toml jupytext --test --to py:percent -x examples/smoke/stage0_drag_drop.ipynb
pixi run --locked --manifest-path spikes/environment/pixi.toml jupytext --diff examples/smoke/stage0_drag_drop.py examples/smoke/stage0_drag_drop.ipynb
```

The live interaction smoke is manual and is not replaced by the widget, Node, or Jupytext checks:

```bash
pixi run --locked --manifest-path spikes/environment/pixi.toml jupyter lab examples/smoke/stage0_drag_drop.ipynb
```

Stage 0 owner acceptance with the registered Phase 0 kernel is recorded in V009. Expanded JupyterLab/VS Code compatibility, accessibility, and polish remain Stage 9 work.

### Stage 1 Future Command Contract

The following environments and tasks remain unavailable until Stage 1 creates them. Once introduced, their names are compatibility commitments: change implementation details rather than casually renaming commands.

```bash
pixi install -e dev
pixi install -e docs
pixi install -e notebook
pixi install -e integration
```

```bash
pixi run format
pixi run lint
pixi run typecheck
pixi run test-unit
pixi run test-integration
pixi run docs
pixi run docs-linkcheck
pixi run notebook-smoke
pixi run package-smoke
pixi run ci-parity
```

- `format` runs Ruff formatting and must leave no unexpected diff in verification mode.
- `lint` runs Ruff linting.
- `typecheck` runs gating mypy checks.
- `test-unit` runs fast tests and enforces the configured coverage gate.
- `test-integration` runs marked dependency and end-to-end tests.
- `docs` builds Sphinx with warnings treated as errors.
- `docs-linkcheck` checks documentation links.
- `notebook-smoke` executes paired smoke notebooks non-interactively.
- `package-smoke` builds wheel/sdist, installs the wheel in isolation, imports `polygraph`, and reads bundled resources.
- `ci-parity` runs the complete required local equivalent of pull-request CI checks and fails if any required check fails.

### Interactive And Manual Smoke Tests

Automated checks are not substitutes for these visible user paths. This table is a navigation index; the detailed per-stage smoke section is authoritative. Each feature stage must add a small deterministic artifact under `examples/smoke/`; users must not have to infer test commands from the test suite.

| Stage/capability | Expected command or artifact | Visible success criteria |
| --- | --- | --- |
| 0 dependency capabilities | `pixi run --locked --manifest-path spikes/environment/pixi.toml python examples/smoke/stage0_dependency_capabilities.py` | Prints dependency versions and pass/fail capability matrix. |
| 0 literal drag/drop spike (manual) | `pixi run --locked --manifest-path spikes/environment/pixi.toml jupyter lab examples/smoke/stage0_drag_drop.ipynb` | The registered Phase 0 kernel renders the palette/editor and supports accepted live graph interaction; expanded host coverage is a Stage 9 gate. |
| 1 foundation | `pixi run package-smoke && pixi run docs` | Isolated artifact install/import/resource checks pass and a warning-free local docs site is built. |
| 2 graph JSON | `pixi run python examples/smoke/graph_json.py` | Connected graph is validated, serialized, reloaded, and reports stable IDs/sites. |
| 3 fragment validation | `pixi run python examples/smoke/fragment_validation.py` | Valid fragment/template passes and deliberately invalid site/mapping cases show exact diagnostics. |
| 4 resolver/plan | `pixi run python examples/smoke/assembly_plan.py` | CGSmiles round-trip resolves exact endpoint sites and prints a deterministic immutable plan. |
| 5 linear build | `pixi run python examples/smoke/build_linear.py` | Native mBuild Polymer path builds expected bonds, ports, caps, and atom count. |
| 5 branched build | `pixi run python examples/smoke/build_branched.py` | Native Port/`force_overlap` path builds all branches with expected connectivity. |
| 5 cyclic build | `pixi run python examples/smoke/build_cyclic.py` | Spanning-tree assembly closes the cycle once without duplicate bonds. |
| 6 conformers | `pixi run python examples/smoke/conformer_reproducibility.py` | Same seed gives matching coordinates/diagnostics; changed seed is reported. |
| 7 export bundle | `pixi run python examples/smoke/export_bundle.py` | PDB, SDF, and versioned JSON manifest are written and round-trip metadata checks pass. |
| 8 glycan/GLYCAM profile | `pixi run python examples/smoke/glycam_profile.py` | Curated glycans validate typed linkages and attachment sites; GLYCAM coverage/provenance are printed when enabled. |
| 9 notebook UI | `pixi run jupyter lab examples/smoke/polygraph_editor.ipynb` | Palette drag/drop, exact-site edge editing, undo/redo, validation, build, save/load, and export work visibly. |
| 10 paired notebooks | `pixi run notebook-smoke && pixi run jupyter lab examples/smoke/graph_to_export.ipynb` | The named deterministic notebook and all documented pairs synchronize and execute successfully. |
| 11 CI parity | `pixi run ci-parity` | Every required local CI-equivalent check passes and the task exits zero. |
| 12 release candidate | `bash examples/smoke/release_candidate.sh 0.1.0rc1` | Installs the requested TestPyPI artifact in isolation and completes the full graph-to-export, GLYCAM, and editor acceptance path. |

## Stable Decisions

- [x] `dev` is cut from `main`; each `phase/<number>-<name>` branch is cut from `dev`; agents commit atomic work to the active phase branch; phase merges and release tags require the project owner's explicit decision.
- [x] Product name is **PolyGraph**.
- [x] PyPI distribution name is `polygraph-builder`; Python import package is `polygraph`.
- [x] Supported Python is `>=3.12`; project license is MIT.
- [x] There is no CLI initially. Public workflows are Python APIs, notebooks, and exported files.
- [x] The canonical editable object is `networkx.Graph`.
- [x] Supported graphs are connected simple graphs, including branches, cycles, and crosslinks. Parallel edges are deferred.
- [x] Every edge identifies explicit endpoint attachment sites; implicit iteration-order site selection is invalid.
- [x] Core edge chemistry is authoritative only in explicit endpoint records and bond order. JSON-compatible namespaced edge annotations may carry user labels, notes, or profile data, but descriptive annotations never silently alter topology or chemistry.
- [x] Use the native CGSmiles reader/writer/resolver and native mBuild `Polymer`, `Path`, `Port`, and `force_overlap` APIs. Do not reimplement them.
- [x] Fragment chemistry authority is CGSmiles topology/ports combined with validated mBuild template geometry.
- [x] Canvas coordinates and layout are presentation-only and never chemistry authority.
- [x] Core outputs are `BuildResult`, mBuild, RDKit, and a PDB + SDF + versioned JSON manifest bundle.
- [x] OpenFF, GMSO, and HOOMD outputs are optional integrations.
- [x] RDKit atoms use `AtomPDBResidueInfo` for atom name, residue name/number, chain, and related PDB metadata.
- [x] PolyGraph exposes generic open attachment sites. PolyzyMD owns protein conjugation workflows.
- [x] GLYCAM_06j-1 XML is bundled and maintained with provenance, checksum, and citation only after redistribution/license confirmation.
- [x] The notebook editor is an optional installation extra but a required PolyGraph stable v1 feature; source and alpha core previews may precede Stage 9, but stable v1 and full-roadmap completion may not.
- [x] Documentation mirrors PolyzyMD's visual style while strictly separating Diataxis tutorials, how-to guides, reference, and explanation, plus a contributor guide.
- [x] Documentation uses Sphinx, the Read the Docs theme, and MyST.
- [x] Executable examples use paired Jupytext `.py` and `.ipynb` notebooks.
- [x] Glycan convenience is a first-party optional PolyGraph profile/module/resource pack, not a separate distribution initially. It uses the same profile extension boundary that may support external packs later.

## Public API Principles

- [ ] Keep the public surface small, typed, documented, and importable from intentional `polygraph` namespaces.
- [ ] Treat graph IDs, endpoint site IDs, fragment IDs, schema versions, seeds, and export metadata as explicit data.
- [ ] Keep generic authoritative edge fields separate from JSON-compatible namespaced annotations; validate annotation shape and never infer endpoint sites, bond order, or topology from free-form labels or notes.
- [ ] Validate at boundaries and return actionable diagnostics containing graph, node, edge, fragment, and site identifiers.
- [ ] Separate editable graph state, immutable assembly planning, generated coordinates, and presentation state.
- [ ] Make deterministic behavior the default where dependencies permit it; record seed, versions, and nondeterministic operations in `BuildResult` and manifests.
- [ ] Wrap dependency behavior only to enforce PolyGraph contracts; preserve native objects and APIs where they are the authority.
- [ ] Version serialized formats independently of the package version and provide explicit migration or rejection behavior.
- [ ] Keep optional dependencies behind extras/environments and fail with installation guidance, not import-time crashes.
- [ ] Avoid silent chemistry repair, inferred site substitution, lossy metadata conversion, or hidden network access.
- [ ] Treat profile-owned typed fields as validated views over core contracts: glycan linkage fields must agree with exact endpoint sites or fail explicitly.

## Target Repository Tree

```text
.
|-- pyproject.toml
|-- pixi.toml
|-- src/polygraph/
|   |-- graph.py
|   |-- fragments.py
|   |-- cgsmiles.py
|   |-- assembly.py
|   |-- conformers.py
|   |-- result.py
|   |-- export.py
|   |-- glycam.py
|   |-- notebook/
|   `-- resources/glycam/
|-- tests/
|   |-- unit/
|   |-- integration/
|   |-- notebook/
|   `-- data/
|-- docs/
|   |-- tutorials/
|   |-- how-to/
|   |-- reference/
|   |-- explanation/
|   `-- contributing/
|-- examples/
|   |-- smoke/
|   `-- notebooks/            # paired .py and .ipynb
`-- .github/workflows/
```

## Stage 0: Risk Spikes

**Dependencies:** none. Spikes produce checked-in evidence and decisions, not production abstractions.

### Deliverables

- [x] Build a dependency capability matrix for NetworkX, CGSmiles, mBuild, RDKit, Jupytext, Sphinx, and candidate optional OpenFF/GMSO/HOOMD and widget stacks on Python 3.12. [V001, V006, V007]
- [x] Exercise candidate version ranges in a disposable environment and record install conflicts, upstream gaps, minimum versions, and provisional pins. [V001, V006, V007]
- [x] Select and record an accepted provisional dependency set sufficient to complete Stage 1 environments and locks; final release ranges remain subject to later compatibility evidence. [V006, V007]
- [x] Prove deterministic CGSmiles read/write/resolution for exact site IDs at both endpoints, including repeated fragment types, branches, cycles, and invalid/missing sites. [V002, V006]
- [x] Prove a native mBuild `Polymer` + `Path` linear assembly route with controlled orientation and endpoint ports. [V003, V006]
- [x] Prove a native mBuild `Port` + `force_overlap` arbitrary graph route for branched, cyclic, and crosslinked examples, including explicit cycle closure. [V003, V006]
- [x] Prove metadata transfer into RDKit `AtomPDBResidueInfo`, PDB, SDF, and optional OpenFF conversion; identify unavoidable losses and PDB limits. [V004, V006]
- [x] Build a literal notebook drag/drop spike using real candidate widget technology, not a static mockup. [V005, V008, V009]
- [x] Demonstrate selection, fragment drop, edge creation between exact sites, and Python-side state synchronization in the spike. [V005, V008, V009]
- [x] Select and record the final notebook UI technology from literal spike evidence; this decision gates Stage 0 exit and Stage 9 implementation. [V005, V009]
- [x] Record accepted/rejected approaches and upstream API references in the interim `spikes/*.md` evidence artifacts. [V001, V002, V003, V004, V005]
- [x] Add deterministic `examples/smoke/stage0_dependency_capabilities.py` and `examples/smoke/stage0_drag_drop.ipynb`. [V001, V005, V008]

### Automated Tests

- [x] Add focused spike assertions for exact site resolution, mBuild topology/bond counts, metadata survival, and widget state messages. [V002, V003, V004, V005]
- [x] Capture dependency versions and random seeds in spike output. [V001, V002, V003, V004, V005, V006]
- [x] Ensure spike failures are explicit rather than skipped without a reason. [V001, V002, V003, V004, V005]

### Documentation

- [x] Document capability findings, reproducible commands, minimal code, dependency risks, and provisional decisions. [V001, V002, V003, V004, V005, V006, V007]
- [x] Document which behavior remains native to CGSmiles and mBuild. [V002, V003, V004]

### Interactive Smoke Test

- [x] Run the dependency capability smoke through the exact temporary locked environment command recorded above. [V001, V006]
- [x] Run the paired Stage 0 notebook with the registered Phase 0 kernel and accept its live interaction direction. The project owner accepted it [V005, V008, V009]; expanded JupyterLab and VS Code host compatibility is deferred to Stage 9.

### Exit Gate

- [x] **Stage 0 complete:** exact-site resolution, three mBuild topology classes, metadata transfer, and literal notebook interaction are proven; accepted provisional dependency and final UI technology decisions are recorded with verification evidence. [V002, V003, V004, V005, V006, V007, V008, V009]

## Stage 1: Foundation

**Dependencies and allowed overlap:** Stage 1 bootstrap work may overlap Stage 0 after enough dependency findings exist to scaffold environments. The Stage 1 exit gate cannot close until Stage 0 closes and its accepted provisional dependency and UI technology decisions are recorded.

### Deliverables

- [ ] Create `pyproject.toml` using Hatchling and package discovery from `src/`.
- [ ] Configure distribution metadata for `polygraph-builder`, import `polygraph`, Python `>=3.12`, and MIT licensing.
- [ ] Establish one authoritative package version source; runtime version access uses `importlib.metadata.version("polygraph-builder")` rather than a second literal.
- [ ] Create Pixi `dev`, `docs`, `notebook`, and `integration` environments with compatible locked dependencies.
- [ ] Define stable tasks: `format`, `lint`, `typecheck`, `test-unit`, `test-integration`, `docs`, `docs-linkcheck`, `notebook-smoke`, `package-smoke`, and `ci-parity`.
- [ ] Create the `src/`, `tests/`, `docs/`, `examples/smoke/`, and workflow skeletons.
- [ ] Configure Ruff as the only formatter and linter.
- [ ] Configure gating mypy for supported source and tests with explicit, narrowly scoped exceptions.
- [ ] Configure pytest unit/integration/notebook markers, strict marker handling, and an initial coverage gate.
- [ ] Add a CI skeleton for supported Python, lint, typecheck, unit tests, package build, and docs build.
- [ ] Add Sphinx, MyST, Read the Docs theme, warnings-as-errors build, and linkcheck skeleton.
- [ ] Include package resources in wheel/sdist and verify resource access through `importlib.resources` after wheel installation.
- [ ] Add a minimal deterministic package/import example under `examples/smoke/`.

### Automated Tests

- [ ] Test installed distribution/import naming, runtime version, package metadata, and absence of undeclared runtime imports.
- [ ] Build wheel and sdist; install the wheel into isolation and read a bundled sentinel resource.
- [ ] Run all stable tasks locally and in the applicable CI jobs.

### Documentation

- [ ] Document installation, development setup, task names, environment purposes, test markers, and package/version policy.
- [ ] Create a locally buildable, RTD-ready landing page with Diataxis placeholders and contributor setup; hosted RTD publication is not a Stage 1 requirement.

### Interactive Smoke Test

- [ ] Run all four `pixi install -e ...` commands, then `pixi run package-smoke && pixi run docs` from a clean checkout.
- [ ] Open the locally built docs and verify navigation, style baseline, and rendered MyST content.

### Exit Gate

- [ ] **Stage 1 complete:** Stage 0 is closed with accepted provisional dependency and UI technology decisions recorded; clean checkout installs all environments; every stable task exists; CI skeleton passes; wheel import/resource and local docs smoke paths succeed.

## Stage 2: NetworkX Graph Contract And Versioned JSON

**Dependencies:** Stage 1.

### Deliverables

- [ ] Define the canonical `networkx.Graph` schema for graph, node, and edge attributes.
- [ ] Require stable node IDs, fragment references, explicit source/target endpoint site IDs, and bond order on every edge; these fields are chemistry authority.
- [ ] Define JSON-compatible namespaced edge annotations for descriptive user labels/notes and typed profile data without allowing annotations to override core endpoints, bond order, or topology.
- [ ] Validate connected, nonempty simple graphs; reject disconnected graphs, self-loops unless explicitly supported later, parallel edges, missing sites, and malformed attributes.
- [ ] Represent canvas positions/styles separately as presentation data that cannot affect chemistry or assembly.
- [ ] Define a versioned JSON schema with deterministic ordering and canonical encoding rules.
- [ ] Implement typed load/dump APIs, schema version rejection, and migration hooks without silently accepting unknown versions.
- [ ] Preserve graph IDs, endpoint semantics, bond order, and namespaced annotations across NetworkX/JSON round trips.
- [ ] Add `examples/smoke/graph_json.py` with linear, branched, and cyclic fixtures.

### Automated Tests

- [ ] Test valid linear, branched, cyclic, and crosslinked simple graphs.
- [ ] Test disconnected, multiedge, malformed endpoint, unsupported schema, and presentation/chemistry separation failures.
- [ ] Test annotation namespace/JSON-shape validation, deterministic annotation round trips, and proof that changing or removing descriptive labels/notes cannot change chemistry or topology.
- [ ] Property-test deterministic round trips and independence from node/edge insertion order.

### Documentation

- [ ] Add graph contract reference, JSON schema reference, annotation namespace/non-authority rules, validation diagnostics, and migration/versioning explanation.
- [ ] Add a how-to for creating, validating, saving, and loading a graph.

### Interactive Smoke Test

- [ ] Run `pixi run python examples/smoke/graph_json.py` and inspect the stable JSON plus exact-site validation output.

### Exit Gate

- [ ] **Stage 2 complete:** all supported graph classes and namespaced annotations round-trip deterministically; invalid contracts fail actionably; presentation and descriptive annotations cannot alter chemistry.

## Stage 3: Fragment And Site Model

**Dependencies:** Stage 2 and Stage 0 template/mapping findings.

### Deliverables

- [ ] Define typed `FragmentLibrary`, `SiteSpec`, `FragmentSpec`, `DisplaySpec`, and `TemplateSource` public models.
- [ ] Model generic open attachment sites, leaving groups, capping options, bond metadata, and display/SNFG data explicitly.
- [ ] Define a profile extension boundary for packaged, programmatic, and future external palette/display/site metadata while keeping generic fragment chemistry independent of any profile.
- [ ] Store CGSmiles topology/ports as chemistry authority and validated mBuild template coordinates as geometry authority.
- [ ] Support packaged, user-provided, and programmatic template sources with provenance and checksums.
- [ ] Validate unique stable atom/site identifiers, site atom references, port definitions, template topology, element/bond consistency, and coordinates.
- [ ] Define explicit topology-to-template atom mapping by stable identifiers or validated graph isomorphism metadata.
- [ ] Prohibit atom mapping based on dictionary, atom, residue, or iterator order.
- [ ] Return structured diagnostics naming fragment, atom, site, template, and failed invariant.
- [ ] Add `examples/smoke/fragment_validation.py` with valid and deliberately invalid fragments.

### Automated Tests

- [ ] Test all model constructors, serialization, immutable/public boundaries, and invalid field combinations.
- [ ] Randomize input atom/collection order and prove mapping/validation results are unchanged.
- [ ] Test mismatched topology, duplicate sites, bad leaving groups, missing ports, and geometry source provenance.
- [ ] Test profile metadata namespacing, profile-independent generic fragments, and rejection of profile site metadata that references unknown authoritative sites.

### Documentation

- [ ] Add complete model/API reference and fragment authoring how-to.
- [ ] Document the profile extension boundary, namespacing, provenance, and separation between profile display/site metadata and generic chemistry authority.
- [ ] Explain topology versus geometry authority, open sites, and why iteration-order mapping is forbidden.

### Interactive Smoke Test

- [ ] Run `pixi run python examples/smoke/fragment_validation.py` and inspect both successful mapping and exact failure diagnostics.

### Exit Gate

- [ ] **Stage 3 complete:** fragment/site/template contracts are typed and documented; mappings survive order randomization; all invalid fixtures fail precisely.

## Stage 4: Deterministic CGSmiles Compilation And AssemblyPlan

**Dependencies:** Stages 2-3 and Stage 0 CGSmiles spike.

### Deliverables

- [ ] Compile each build from the current canonical graph and fragment library without mutating either.
- [ ] Use native CGSmiles read/write/resolver APIs for topology and site resolution; do not create a competing parser/resolver.
- [ ] Resolve both explicit edge endpoint sites exactly and reject unavailable, ambiguous, reused, or incompatible sites.
- [ ] Validate typed profile linkage annotations against authoritative endpoint sites before planning; reject mismatches rather than changing endpoints or chemistry.
- [ ] Define an immutable `AssemblyPlan` containing normalized nodes, bonds, site consumption, leaving/capping actions, open sites, traversal-independent IDs, and provenance.
- [ ] Make plan ordering deterministic across NetworkX insertion orders.
- [ ] Keep build-specific resolved state out of reusable `FragmentSpec` instances.
- [ ] Preserve native CGSmiles diagnostics and enrich them with graph/node/edge/site context.
- [ ] Add `examples/smoke/assembly_plan.py` covering repeated fragment types, branches, and cycles.

### Automated Tests

- [ ] Test native CGSmiles round trips and exact endpoint resolution for all supported graph classes.
- [ ] Test deterministic plan equality/serialization under shuffled graph and library insertion order.
- [ ] Test site reuse, incompatible bonds, unresolved sites, repeated fragment types, and malformed resolver output.
- [ ] Test matching and mismatched typed glycan linkage annotations, including explicit anomeric-to-anomeric endpoint pairs.

### Documentation

- [ ] Add `AssemblyPlan` reference, graph-to-CGSmiles flow, deterministic ordering rules, and resolver error how-to.
- [ ] Document typed profile linkage-to-endpoint consistency checks and mismatch diagnostics.
- [ ] Identify native CGSmiles APIs and the narrow PolyGraph contract around them.

### Interactive Smoke Test

- [ ] Run `pixi run python examples/smoke/assembly_plan.py` and inspect exact endpoint consumption and stable plan output.

### Exit Gate

- [ ] **Stage 4 complete:** supported graphs compile reproducibly through native CGSmiles APIs into immutable plans, with exact sites and actionable failures.

## Stage 5: Native mBuild Assembly

**Dependencies:** Stage 4 and Stage 0 mBuild spikes.

### Deliverables

- [ ] Route eligible linear chains through native mBuild `Polymer` and `Path` APIs.
- [ ] Route branched, cyclic, crosslinked, or otherwise arbitrary graphs through native mBuild `Port` and `force_overlap` APIs.
- [ ] Define route eligibility explicitly and prove both routes satisfy one topology/metadata contract.
- [ ] Build arbitrary graphs along a deterministic spanning tree, then close non-tree cycle/crosslink edges exactly once.
- [ ] Use validated template geometry and explicit ports for placement and orientation.
- [ ] Apply leaving-group deletion at bond formation with atom mapping retained.
- [ ] Apply requested capping after assembly and preserve uncapped sites as generic open attachment sites.
- [ ] Preserve fragment, residue, chain, atom, node, site, and source identifiers through assembly.
- [ ] Detect impossible geometry, consumed/missing ports, duplicate bonds, and cycle-closure failures with plan context.
- [ ] Add deterministic `build_linear.py`, `build_branched.py`, and `build_cyclic.py` under `examples/smoke/`.

### Automated Tests

- [ ] Test atom/bond counts, connectivity, port consumption, leaving groups, caps, open sites, and metadata for each route.
- [ ] Test spanning-tree independence and one-time closure for cycles and crosslinks.
- [ ] Compare linear output contracts from the Polymer route against an equivalent arbitrary route fixture.
- [ ] Test unsupported placement and malformed templates without silently falling back to invented assembly logic.

### Documentation

- [ ] Add assembly API reference and explanation of native route selection, spanning trees, cycle closure, capping, and open sites.
- [ ] Add how-to guides for linear, branched, cyclic, crosslinked, capped, and open-site builds.

### Interactive Smoke Test

- [ ] Run all three Stage 5 smoke scripts and visually inspect generated structures in the documented viewer.
- [ ] Confirm printed expected/actual topology and open-site summaries match.

### Exit Gate

- [ ] **Stage 5 complete:** native mBuild routes construct all supported graph classes with exact connectivity, deterministic decisions, retained metadata, and no reinvented placement APIs.

## Stage 6: Conformers, Reproducibility, And Diagnostics

**Dependencies:** Stage 5.

### Deliverables

- [ ] Define conformer configuration with explicit random seed, attempt limits, placement controls, and optional relaxation settings.
- [ ] Provide deterministic initial coordinate behavior where dependencies support it and record known nondeterminism.
- [ ] Add geometry diagnostics for clashes, bond lengths, closure strain, disconnected coordinates, and nonfinite values.
- [ ] Return partial diagnostic context without presenting invalid structures as successful builds.
- [ ] Add optional relaxation behind an extra/environment with method, parameters, versions, energy, and convergence recorded.
- [ ] Keep topology/metadata identity stable across conformer generation and relaxation.
- [ ] Add `examples/smoke/conformer_reproducibility.py`.

### Automated Tests

- [ ] Test same-seed reproducibility within documented tolerances and explicit differences for changed seeds.
- [ ] Test diagnostic thresholds, failed attempts, cycle strain, nonfinite coordinates, and optional relaxer availability errors.
- [ ] Test topology and atom mapping before/after optional relaxation.

### Documentation

- [ ] Add conformer/diagnostic API reference and explanation of reproducibility limits.
- [ ] Add how-to guides for seeds, interpreting diagnostics, and enabling optional relaxation.

### Interactive Smoke Test

- [ ] Run `pixi run python examples/smoke/conformer_reproducibility.py`; compare repeated coordinate hashes/tolerances and inspect a deliberate clash report.

### Exit Gate

- [ ] **Stage 6 complete:** seeded builds are reproducible within declared bounds, failures are diagnostic, and optional relaxation is fully provenance-recorded.

## Stage 7: BuildResult, Metadata, And Export

**Dependencies:** Stage 6.

### Deliverables

- [ ] Define typed `BuildResult` with mBuild object, graph/plan identity, coordinates, atom mapping, open sites, diagnostics, provenance, and export methods.
- [ ] Provide RDKit conversion with `AtomPDBResidueInfo` populated for atom name, residue name/number, chain ID, insertion/hetero metadata where applicable.
- [ ] Provide core PDB and SDF exports plus a versioned JSON manifest that links files, hashes, units, mappings, versions, seeds, warnings, and open sites.
- [ ] Detect PDB field, serial, residue, chain, naming, and size limits before writing; fail or warn according to a documented non-lossy policy.
- [ ] Define round trips for graph/manifest and metadata-preserving conversions where format capabilities permit.
- [ ] Provide optional OpenFF and GMSO conversions with capability/loss reports; keep HOOMD export optional and downstream-oriented.
- [ ] Keep unavailable optional outputs out of the core dependency set and provide actionable extra installation messages.
- [ ] Add `examples/smoke/export_bundle.py`.

### Automated Tests

- [ ] Test `BuildResult` invariants and stable mappings among graph, mBuild, RDKit, PDB, SDF, and manifest.
- [ ] Test every `AtomPDBResidueInfo` field and round-trip metadata behavior.
- [ ] Test manifest schema/version/hash validation, bundle relocation, corruption detection, and unsupported future versions.
- [ ] Test PDB limit boundaries and explicit loss reports for optional converters.

### Documentation

- [ ] Add `BuildResult`, conversion, manifest schema, PDB-limit, and metadata reference.
- [ ] Add how-to guides for core bundle export, round trips, open sites, and optional integrations.

### Interactive Smoke Test

- [ ] Run `pixi run python examples/smoke/export_bundle.py`, inspect generated PDB/SDF/JSON, and open at least one structure in a documented viewer.
- [ ] Verify the script reloads the bundle and visibly reports matching hashes, topology, residue/chain metadata, and open sites.

### Exit Gate

- [ ] **Stage 7 complete:** core outputs preserve the declared contract, bundles self-describe and validate, PDB limits are detected, and optional conversions report losses.

## Stage 8: First-Party Glycan And GLYCAM Profile

**Dependencies:** Stages 3, 5, and 7. Redistribution/license confirmation blocks distributable vendoring, the Stage 8 exit gate, and release, but does not block local parser/template investigation.

### Deliverables

- [ ] Implement glycan convenience as a first-party optional PolyGraph profile/module/resource pack, not a separate distribution, behind the Stage 3 profile extension boundary.
- [ ] Provide an SNFG residue palette, familiar residue names, valid attachment positions, typed glycan linkage annotations, and deterministic automatic labels such as `beta(1->4)`.
- [ ] Model production glycan donor endpoints as anomeric C1 for aldoses or C2 where chemically appropriate for ketoses, with acceptor oxygen sites; do not promote the Stage 0 palette's anomeric O1 wording to chemistry authority.
- [ ] Represent special anomeric-to-anomeric linkages with both authoritative endpoints explicit rather than inferring either endpoint from a display label.
- [ ] Require typed linkage donor/acceptor positions and anomeric configuration to agree with authoritative exact endpoint sites; reject mismatches without silently rewriting chemistry.
- [ ] Keep the profile boundary usable by future external annotation/profile packs without making those packs part of the initial distribution contract.
- [ ] Confirm redistribution/license terms before committing distributable GLYCAM_06j-1 XML to package resources.
- [ ] Bundle the approved GLYCAM_06j-1 XML with source URL, upstream version/date, checksum, license/provenance note, and required citation.
- [ ] Implement a focused parser for required atom types, residues/templates, bonds, charges, and contextual naming data.
- [ ] Reject unsupported/ambiguous records explicitly and preserve source locations in diagnostics.
- [ ] Implement contextual residue/atom naming required for GLYCAM/PDB/downstream use without mutating chemical identity.
- [ ] Map validated glycan residue/linkage fields to GLYCAM names and templates while preserving the generic authoritative edge contract.
- [ ] Curate and validate a base template set against CGSmiles topology/ports and mBuild geometry.
- [ ] Generate a machine-readable and human-readable coverage report for supported residues/linkages and known gaps.
- [ ] Validate exported names, charges, topology, and atom types with at least one independent downstream tool/workflow.
- [ ] Keep the profile broad but capability-driven; unsupported GLYCAM entries remain reported rather than guessed.
- [ ] Add `examples/smoke/glycam_profile.py` with representative linear, branched, and cyclic/edge-case glycans where chemically applicable, including conditional GLYCAM evidence.

### Automated Tests

- [ ] Test XML checksum/provenance, parser fixtures, contextual naming, charges, template validation, and coverage generation.
- [ ] Test representative supported residues/linkages and explicit unsupported cases.
- [ ] Test aldose C1 and applicable ketose C2 donors, acceptor oxygen positions, automatic linkage labels, linkage/site mismatches, and explicit anomeric-to-anomeric cases.
- [ ] Run marked downstream validation against selected GLYCAM-aware or force-field tooling.
- [ ] Test wheel installation and resource access for the XML, templates, provenance, and citation.

### Documentation

- [ ] Add profile scope, provenance, checksum, citation, coverage report, naming rules, parser limitations, and update procedure.
- [ ] Explain generic versus profile authority, typed glycan linkage validation, donor C1/C2 and acceptor oxygen semantics, automatic labels, explicit special linkages, and the spike-only status of anomeric O1 wording.
- [ ] Add how-to guides for GLYCAM builds and downstream validation.

### Interactive Smoke Test

- [ ] Run `pixi run python examples/smoke/glycam_profile.py`; inspect linkage/site validation and GLYCAM coverage/provenance, then view/export a representative glycan.

### Exit Gate

- [ ] **Stage 8 complete:** the first-party glycan profile validates typed linkage/site semantics end-to-end, legal redistribution is confirmed, GLYCAM resources are traceable, and all gaps are explicit.

## Stage 9: Notebook Editor (Optional Install, Required For v1)

**Dependencies:** Stages 2-8 as consumed by the UI; Stage 0 UI technology decision.

### Deliverables

- [ ] Implement the selected notebook widget/editor as an optional installation extra and required stable v1 feature, with a typed Python state boundary.
- [ ] Provide generic and first-party glycan fragment palettes with search/filtering, SNFG display, familiar residue names, valid attachment positions, and broad supported profile coverage.
- [ ] Support literal drag/drop to a canvas and deterministic graph node creation.
- [ ] Apply SNFG styling from `DisplaySpec` while keeping canvas layout presentation-only.
- [ ] Provide an exact-site edge editor showing available/consumed endpoint sites and compatibility errors.
- [ ] Display automatic typed glycan linkage labels such as `beta(1->4)` from validated linkage fields and exact endpoints, never by parsing free-form labels.
- [ ] Allow editing JSON-compatible namespaced user labels/notes and profile annotations while visually separating them from authoritative endpoint and bond-order controls.
- [ ] Support node/edge selection, delete, move, reconnect, and keyboard-accessible alternatives.
- [ ] Implement undo/redo for graph and presentation edits without rolling back external build artifacts incorrectly.
- [ ] Surface graph, fragment, resolver, assembly, and conformer validation diagnostics in context.
- [ ] Provide build, inspect, and export actions using the same public Python APIs as non-UI workflows.
- [ ] Support save/load through the Stage 2 versioned JSON format.
- [ ] Complete supported JupyterLab and VS Code host compatibility, lifecycle, sizing, focus, and interaction polish; Stage 0 direction acceptance is not the full host matrix.
- [ ] Add `examples/smoke/polygraph_editor.ipynb` and its paired Jupytext `.py` file.

### Automated Tests

- [ ] Test Python widget state, serialization, command history, exact-site edge actions, and build/export dispatch.
- [ ] Add frontend/widget tests for drag/drop messages, palette, SNFG rendering, undo/redo, diagnostics, and accessibility controls.
- [ ] Test automatic linkage labels, user annotation editing/round trips, annotation non-authority, and linkage/site mismatch diagnostics in the UI.
- [ ] Execute the paired notebook in `notebook-smoke` without requiring manual clicks.

### Documentation

- [ ] Add a notebook editor tutorial, UI how-to/reference, accessibility notes, state model explanation, and troubleshooting.
- [ ] Document authoritative edge controls versus descriptive annotation editing, profile-provided palette behavior, and supported JupyterLab/VS Code hosts.
- [ ] Clearly label the editor installation extra as optional, state that the feature is required for stable v1, and show equivalent Python API operations.

### Interactive Smoke Test

- [ ] Run `pixi run jupyter lab examples/smoke/polygraph_editor.ipynb` and the documented VS Code smoke; complete palette drag/drop, exact-site branch/cycle editing, annotation editing, undo/redo, validation, build, save/load, and export.

### Exit Gate

- [ ] **Stage 9 complete:** a user can visibly author and export a supported graph in a notebook without the UI becoming chemistry authority, and automated widget/state tests pass.

## Stage 10: Diataxis Documentation And Paired Notebooks

**Dependencies:** Stable APIs from Stages 2-9; documentation evolves in every earlier stage.

### Deliverables

- [ ] Mirror PolyzyMD's visual language through maintainable Sphinx theme configuration without copying product identity.
- [ ] Enforce distinct Diataxis sections: tutorials, how-to guides, reference, and explanation.
- [ ] Add a contributor guide covering setup, architecture, contracts, tests, docs, resources, commits, and roadmap updates.
- [ ] Complete installation, quickstart, graph-to-export tutorial, GLYCAM tutorial, and editor tutorial with optional-extra installation instructions.
- [ ] Generate or maintain API/schema reference without mixing tutorial prose into reference pages.
- [ ] Document architecture, native dependency boundaries, deterministic planning, metadata, security/provenance, and limitations.
- [ ] Document authoritative generic edge fields versus namespaced non-authoritative annotations, annotation round trips, profile extension boundaries, and validation rules.
- [ ] Document the first-party optional glycan profile, SNFG/familiar naming, donor C1/C2 and acceptor oxygen semantics, typed/automatic linkage labels, explicit special linkages, and GLYCAM mappings.
- [ ] Establish paired Jupytext `.py`/`.ipynb` policy, pairing metadata, synchronization check, deterministic execution, output-cleaning rule, and review process.
- [ ] Make all examples small, deterministic, offline-capable after installation, and linked from relevant docs.
- [ ] Add deterministic paired `examples/smoke/graph_to_export.py` and `examples/smoke/graph_to_export.ipynb` artifacts.
- [ ] Add redirects/versioning policy and prepare Read the Docs configuration.
- [ ] Publish and verify hosted Read the Docs output after the GitHub/RTD connection is available; local docs work may proceed while that external connection is blocked.

### Automated Tests

- [ ] Build docs with warnings as errors and run linkcheck.
- [ ] Check notebook pairing/synchronization and execute all documented smoke notebooks.
- [ ] Test every copied command/snippet feasible through doctest, pytest, or scripted docs tests.
- [ ] Check internal references, orphan pages, API coverage, and required Diataxis navigation.

### Documentation

- [ ] Complete and review all four Diataxis sections plus contributor guide for audience and section purity.
- [ ] Record visual-style provenance and any intentional differences from PolyzyMD.

### Interactive Smoke Test

- [ ] Run `pixi run docs`, open the local site, and follow a new-user tutorial from clean install through export.
- [ ] Run `pixi run jupyter lab examples/smoke/graph_to_export.ipynb` and verify visible outputs and narrative match `examples/smoke/graph_to_export.py`.

### Exit Gate

- [ ] **Stage 10 complete:** local and hosted docs build/linkcheck/notebooks pass, the named deterministic notebook succeeds, a new user can complete the core path, and all public APIs and limitations have appropriate Diataxis coverage.

## Stage 11: CI And Integration Matrices

**Dependencies:** Stages 1-10 tasks and acceptance paths.

### Deliverables

- [ ] Gate pull requests on Ruff format/lint, mypy, unit tests/coverage, package smoke, docs, and notebook synchronization/smoke.
- [ ] Run supported Python and operating-system matrices appropriate to dependency support.
- [ ] Add integration jobs for CGSmiles, mBuild, RDKit, graph classes, exports, and GLYCAM downstream validation.
- [ ] Add optional OpenFF/GMSO/HOOMD jobs that report capability without destabilizing core jobs.
- [ ] Test wheel and sdist artifacts, clean isolated installs, package resources, and import/distribution names.
- [ ] Cache safely without hiding lock or package-build errors.
- [ ] Add scheduled upstream compatibility jobs using permitted newer dependency versions.
- [ ] Separate upstream-compatibility alerts from pinned release gates and document triage/upgrade policy.
- [ ] Upload useful diagnostics, coverage, docs, notebook, and bundle artifacts on failure where safe.

### Automated Tests

- [ ] Prove each stable Pixi task runs in CI from a clean checkout.
- [ ] Exercise matrix include/exclude rules and required/optional failure semantics.
- [ ] Trigger or simulate scheduled compatibility reporting and artifact publication.

### Documentation

- [ ] Document CI jobs, required checks, local equivalents, markers, upstream compatibility triage, and artifact inspection.
- [ ] Add maintainer instructions for dependency upgrades and matrix changes.

### Interactive Smoke Test

- [ ] Run `pixi run ci-parity`; confirm every required local CI-equivalent check passes with exit status zero, then inspect one CI workflow run's logs/artifacts for parity.

### Exit Gate

- [ ] **Stage 11 complete:** required checks cover every release gate on clean artifacts; optional/scheduled failures are visible and correctly classified.

## Stage 12: Release Progression And Gates

**Dependencies:** Stages 0-11 and all blockers affecting release resolved. No calendar-based release promises.

### Deliverables

- [ ] Define release progression: internal development, source preview, packaged alpha, beta after API/format review, release candidate after complete acceptance, stable only after downstream validation.
- [ ] Permit source/alpha core previews before Stage 9 when labeled incomplete; require Stage 9 editor completion for stable v1 and full-roadmap exit.
- [ ] Reserve/own `polygraph-builder` on PyPI and verify trusted publishing identity.
- [ ] Connect GitHub to Read the Docs and verify versioned preview and release builds.
- [ ] Resolve exact release dependency pins/ranges from Stage 0 and scheduled compatibility evidence.
- [ ] Verify the Stage 0 UI technology decision remains supported and the required stable v1 editor is included as an optional installation extra.
- [ ] Confirm GLYCAM redistribution/license and audit bundled provenance, checksum, citation, and update process.
- [ ] Review public APIs, JSON/manifest schemas, deprecation policy, and compatibility guarantees.
- [ ] Audit licenses, notices, secrets, supply chain, artifact reproducibility, and optional dependency boundaries.
- [ ] Produce changelog/release notes, signed/tagged release process, rollback/yank procedure, and support/security contacts.
- [ ] Build final wheel/sdist only from a clean tagged commit and publish first to TestPyPI.
- [ ] Install from TestPyPI in isolation and complete all release acceptance tests before PyPI publication.
- [ ] Add executable deterministic `examples/smoke/release_candidate.sh`, accepting a version argument and running the isolated TestPyPI full acceptance path without redefining `package-smoke`.

### Automated Tests

- [ ] Run the full Stage 11 required/integration matrices against the exact release commit and artifacts.
- [ ] Verify artifact hashes, metadata, contents, license/provenance resources, import name, and reproducible package smoke.
- [ ] Verify no network is required for core examples after declared installation/resources are present.

### Documentation

- [ ] Publish complete versioned docs, installation commands, compatibility table, release notes, citations, limitations, and migration guidance.
- [ ] Verify all release links, PyPI metadata, RTD versions, notebook pairs, and contributor/release instructions.

### Interactive Smoke Test

- [ ] Run `bash examples/smoke/release_candidate.sh 0.1.0rc1`; confirm it installs that TestPyPI version in a fresh Python 3.12 environment and completes graph JSON, fragment validation, resolver, linear/branched/cyclic assembly, export bundle, GLYCAM, and editor smoke paths.

### Exit Gate

- [ ] **Stage 12 complete:** every release acceptance item passes against immutable artifacts, all blockers affecting release are resolved, and published docs/artifacts match the tagged source.

## Decisions And Blockers Register

Statuses here do not replace stage checkboxes. Add an owner, evidence link, and resolution when closing an item.

### Blocks Starting Stage 0/1

Nothing blocks starting Stage 0 or Stage 1 as of `2026-07-14`.

Record any newly discovered starting blocker here before changing current-stage status.

### Blocks Stage 0 Exit And Stage 9 Implementation

- [x] anywidget 0.11 with bundled Cytoscape 3.34 is accepted for the notebook editor after native implementation, automated evidence, import-path correction, and project-owner live acceptance [V005, V008, V009]. Expanded JupyterLab/VS Code compatibility and polish remain Stage 9 requirements, not Stage 0 blockers.

### Blocks Stage 1 Completion

- [x] Accepted the provisional dependency set from the clean nested lock [V006], including the documentation compatibility adjustment [V007]. Final release ranges remain a separate release-only decision.

### Blocks Stage 8 Exit And Release

- [ ] `[BLOCKED: legal/provenance review]` Confirm GLYCAM_06j-1 redistribution/license terms before distributable vendoring, Stage 8 exit, or release. Local parser/template investigation may proceed without vendoring the resource.

### Blocks Stage 10 Hosted Docs Completion And Release

- [ ] `[BLOCKED: repository/docs admin]` Connect the GitHub repository to Read the Docs. This blocks hosted publication, the hosted-doc portion of Stage 10 completion, and release, but not the local Stage 1 docs skeleton.

### Blocks Release Only

- [ ] `[BLOCKED: project owner]` Reserve and own the `polygraph-builder` project on PyPI.
- [ ] `[PARTIAL: compatibility evidence required]` Finalize release dependency ranges/pins after Stage 0 provisional selection, integration matrices, and scheduled upstream compatibility testing.

### Non-Blocking Decisions

- [ ] `[DECISION: branding owner]` Create/finalize logo and branding assets. This does not block implementation or release unless release owners later promote it to a gate.
- [ ] Decide optional OpenFF/GMSO/HOOMD support levels from capability and maintenance evidence.
- [ ] Decide initial coverage threshold in Stage 1 and ratchet policy before Stage 11.

### Resolved Decision Log

- [x] `2026-07-14`: Adopted product, naming, graph, chemistry authority, output, GLYCAM, editor, documentation, and packaging decisions recorded in Stable Decisions.
- [x] `2026-07-14`: Defined the editor as an optional installation extra and required stable v1 feature; source/alpha core previews may precede Stage 9.
- [x] `2026-07-14`: Adopted the branch workflow: `dev` is cut from `main`; phase branches are cut from `dev`; agents commit atomic work to the active phase branch; merges to `dev`/`main` and release tags require the project owner's explicit decision.
- [x] `2026-07-14`: Accepted the provisional Stage 1 dependency input [V006, V007]: released CGSmiles 1.0.2, released GMSO 0.16.2, mBuild commit `d251a54562ac1ba276887673ca2d3d567bd366e3`, anywidget 0.11 candidate, and Sphinx 8.2.3/MyST 5.1/Read the Docs theme 3.1. Final release ranges remain unresolved.
- [x] `2026-07-14`: Accepted anywidget 0.11 with bundled Cytoscape 3.34 as the notebook UI technology after owner live smoke [V005, V008, V009]; expanded JupyterLab/VS Code host coverage and polish are Stage 9 work.
- [x] `2026-07-14`: Closed Stage 0 and authorized Stage 1 foundation work after the project owner accepted the notebook interaction direction [V009]. No molecule export capability was claimed by the spike.
- [x] `2026-07-14`: Kept PolyGraph general-purpose: exact edge endpoints and bond order are chemistry authority; JSON-compatible namespaced labels, notes, and profile annotations are non-authoritative unless validated typed fields explicitly agree with the core contract.
- [x] `2026-07-14`: Defined glycan convenience as a first-party optional PolyGraph profile/module/resource pack initially, with SNFG and typed linkage behavior layered on the generic profile extension boundary; future external packs may use the same boundary.

## Definition Of Done

Apply this reusable criteria template to each feature or stage. Do not check these criteria globally; record the result in that item's Verification Evidence Log row.

- Implementation uses the declared public contracts and native dependency boundaries.
- Unit, integration, regression, and failure-path tests exist at the appropriate level and pass.
- Determinism, metadata, schema/version, and optional-dependency behavior are tested where relevant.
- A small deterministic user-facing artifact exists under `examples/smoke/` and succeeds visibly.
- Public API reference and the appropriate tutorial/how-to/explanation content are complete.
- Diagnostics are actionable and identify relevant graph/node/edge/fragment/site context.
- Verification commands and outcomes are recorded; generated artifacts and worktree diff are inspected.
- This roadmap and traceability fields reflect the result in the same commit or an immediate follow-up roadmap commit.
- The change is an atomic commit with no unrelated files.

## Release Acceptance Tests

- [ ] Clean Python 3.12 environments install `dev`, `docs`, `notebook`, and `integration` Pixi environments.
- [ ] `format`, `lint`, `typecheck`, `test-unit`, `test-integration`, `docs`, `docs-linkcheck`, `notebook-smoke`, `package-smoke`, and `ci-parity` pass.
- [ ] Wheel/sdist metadata names distribution `polygraph-builder`, imports `polygraph`, declares Python `>=3.12` and MIT, and exposes one consistent version.
- [ ] Installed wheel contains and reads all approved templates, GLYCAM resources, schema files, provenance, checksums, and citations.
- [ ] Linear, branched, cyclic, and crosslinked simple graphs validate and build with exact endpoint sites; disconnected/multiedge/invalid graphs fail clearly.
- [ ] JSON-compatible namespaced edge annotations round-trip deterministically, and changing free-form labels/notes cannot alter authoritative endpoints, bond order, topology, assembly, or exported chemistry.
- [ ] CGSmiles compilation and immutable assembly planning are deterministic across insertion order.
- [ ] Native mBuild Polymer/Path and Port/`force_overlap` paths produce validated topology, geometry, caps, and open sites.
- [ ] Same-seed conformer builds meet documented reproducibility bounds and diagnostic failures are actionable.
- [ ] `BuildResult`, mBuild, RDKit `AtomPDBResidueInfo`, PDB, SDF, and versioned manifest preserve required mappings and metadata.
- [ ] PDB limits and optional OpenFF/GMSO/HOOMD conversion losses are detected and reported.
- [ ] GLYCAM representative builds pass coverage, naming, provenance, checksum, citation, and independent downstream validation.
- [ ] Glycan typed linkage fields agree with authoritative donor C1/C2 and acceptor oxygen sites, automatic labels are deterministic, mismatches fail, and special anomeric-to-anomeric linkages retain both explicit endpoints.
- [ ] Notebook editor visibly completes drag/drop, exact-site editing, undo/redo, validation, build, save/load, and export.
- [ ] Paired Jupytext notebooks are synchronized, deterministic, executable, and reflected in strict Diataxis docs.
- [ ] `bash examples/smoke/release_candidate.sh 0.1.0rc1` (using the actual candidate version) installs the TestPyPI artifact in isolation and completes the full documented graph-to-export workflow without source-tree imports.
- [ ] All release blockers are resolved, immutable artifact hashes are recorded, and tagged source, PyPI artifacts, and RTD docs agree.

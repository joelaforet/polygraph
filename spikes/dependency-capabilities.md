# Phase 0 dependency capability spike

## Evidence boundary

- Date: 2026-07-14
- Conda environment: `/projects/jola3134/software/anaconda/envs/mosdef`
- Python: 3.12.13
- Interpreter: `/projects/jola3134/software/anaconda/envs/mosdef/bin/python`
- Fixed smoke seed: `20260714`

This is capability evidence from the existing `mosdef` environment, not an
accepted dependency lock. The smoke probe imports no Polygraph package because
the Stage 1 package does not exist. It performs only compact in-memory checks;
it does not write probe artifacts.

Run from the repository root:

```bash
/projects/jola3134/software/anaconda/envs/mosdef/bin/python examples/smoke/stage0_dependency_capabilities.py
```

Do not add `-I` to this command. In this setup, isolated mode with the absolute
interpreter omits the active conda environment's site-packages unless that
behavior is separately verified.

Expected behavior is a capability-name-sorted matrix containing only `PASS`,
`FAIL`, and `UNAVAILABLE` statuses. A failed required capability exits nonzero.
An unavailable optional capability remains explicit and does not affect the
zero exit status.

## Required core

| Capability | Observed version | Result | Evidence |
| --- | --- | --- | --- |
| Python >=3.12 | 3.12.13 | PASS | Interpreter version and executable |
| NumPy | 2.2.6 | PASS | `default_rng(20260714)` produced the asserted integer sequence |
| NetworkX | 3.6.1 | PASS | Canonical nodes and edges survived shuffled insertion |
| mBuild | 1.3.1 develop | PASS | `Polymer`, `mbuild.path.Path`, `Port`, and `force_overlap` in memory |
| CGSmiles | 1.0.3.dev2 | PASS | Native read/write round-trip and a 2-unit linear resolution to 16 atoms |
| RDKit | 2026.3.3 | PASS | `AtomPDBResidueInfo` metadata round-trip on an in-memory atom |
| ipywidgets | 8.1.8 | PASS | Trait notification plus widget state synchronization |
| JupyterLab | 4.6.1 | PASS | `jupyterlab` and `LabApp` imports/basic API |

The observed run exited 0 and ended with `Required capabilities: PASS`.
Distribution metadata, `Requires-Python`, import paths, and available
`direct_url.json` VCS commits are printed by every smoke run.

## Optional capabilities

| Capability | Observed version | Result | Notes |
| --- | --- | --- | --- |
| openff-toolkit | 0.18.1 | PASS | `openff.toolkit` imports |
| GMSO | 0.16.2 | PASS | Installed from the VCS commit recorded below |
| HOOMD | 7.1.0 | PASS | Imports; no Python distribution metadata was exposed, so version came from `hoomd.version.version` |
| jupytext | not installed | UNAVAILABLE | Missing in `mosdef` |
| Sphinx | not installed | UNAVAILABLE | Missing in `mosdef` |
| anywidget | not installed | UNAVAILABLE | Missing in `mosdef` |
| ipycytoscape | not installed | UNAVAILABLE | Missing in `mosdef` |

The optional absences are not Phase 0 smoke failures. They must be installed
and tested before accepting a notebook, documentation, or visualization lock
that depends on them.

## VCS provenance

The installed distributions expose these commits through `direct_url.json`:

| Distribution | Installed version | Commit |
| --- | --- | --- |
| mBuild | 1.3.1 | `d251a54562ac1ba276887673ca2d3d567bd366e3` |
| CGSmiles | 1.0.3.dev2 | `48657d6f83047f144533c70787f2f94e59e7e8f5` |
| GMSO | 0.16.2 | `e047da8d6ce464a0318fd0ee50572370bdd7bf3b` |

## Provisional pins

No pins are accepted by this spike. The following exact pins are provisional
inputs for a clean-environment matrix:

| Required dependency | Provisional exact pin | Reason |
| --- | --- | --- |
| Python | `3.12.13` | Exact evidence interpreter; retain the Python >=3.12 requirement |
| NumPy | `numpy==2.2.6` | Matches deterministic RNG evidence |
| NetworkX | `networkx==3.6.1` | Matches canonical graph evidence |
| mBuild | `mbuild @ git+https://github.com/mosdef-hub/mbuild.git@d251a54562ac1ba276887673ca2d3d567bd366e3` | Released 1.3.1 lacks the required new `mbuild.path.Path` API even though the installed develop build also reports 1.3.1 |
| CGSmiles | `cgsmiles==1.0.2` | Prefer the released 1.0.2 for future matrix testing |
| RDKit | `rdkit==2026.3.3` | Matches PDB residue metadata evidence |
| ipywidgets | `ipywidgets==8.1.8` | Matches trait synchronization evidence |
| JupyterLab | `jupyterlab==4.6.1` | Matches the tested LabApp surface |

CGSmiles 1.0.2 is the preferred provisional release pin, but it was not the
artifact tested here. Phase 0 evidence currently uses installed
`cgsmiles==1.0.3.dev2` at commit
`48657d6f83047f144533c70787f2f94e59e7e8f5`. The 1.0.2 candidate therefore
needs its own clean matrix run before acceptance.

## Environment contamination

`pip check` in `mosdef` reports unrelated PolyzyMD contamination:

```text
polyzymd 1.3.0 requires biopandas, which is not installed.
polyzymd 1.3.0 requires click, which is not installed.
polyzymd 1.3.0 requires click-option-group, which is not installed.
polyzymd 1.3.0 requires rust-sasa-python, which is not installed.
polyzymd 1.3.0 has requirement numpy<2.0.0,>=1.21.0, but you have numpy 2.2.6.
```

Those conflicts are outside this spike, but they mean `mosdef` is
evidence-only and cannot establish a clean or accepted lock. Acceptance needs
a fresh environment, successful `pip check`, the released CGSmiles 1.0.2
matrix run, and installation/testing of whichever optional capabilities the
project chooses to support.

# Phase 0 dependency capability spike

## Acceptance boundary

- Date: 2026-07-14
- Pixi: 0.65.0
- Platform: `linux-64`
- Channel: `conda-forge`
- Python: 3.12.13
- Manifest: `spikes/environment/pixi.toml`
- Lock: `spikes/environment/pixi.lock`, schema version 6
- Fixed smoke seed: `20260714`

This nested Pixi workspace is disposable Phase 0 evidence. It is the accepted
provisional dependency input for Stage 1, not a root project environment and
not a final release support policy. Final lower/upper ranges require a later
compatibility matrix. `PYTHONNOUSERSITE=1` is part of activation so host user
packages cannot contaminate Python imports or `pip check`.

The lock is linux-64-only and records exact conda artifacts with hashes. Its
mBuild entry is the immutable source:

```text
git+https://github.com/mosdef-hub/mbuild.git?rev=d251a54562ac1ba276887673ca2d3d567bd366e3#d251a54562ac1ba276887673ca2d3d567bd366e3
```

## Solve and install

Run from the repository root:

```bash
pixi lock --manifest-path spikes/environment/pixi.toml
pixi install --locked --manifest-path spikes/environment/pixi.toml
```

Both commands completed successfully. The final lock rerun reported
`Lock-file was already up-to-date`, and locked installation reported that the
default environment was installed. `.pixi` is ignored disposable state and is
not evidence to commit; the manifest and lock are the reproducible inputs.

## Accepted provisional pins

| Capability | Accepted provisional input | Clean result |
| --- | --- | --- |
| Python | `python==3.12.13` | PASS |
| NumPy | `numpy==2.2.6` | PASS deterministic RNG |
| NetworkX | `networkx==3.6.1` | PASS canonical graph data |
| mBuild | Git commit `d251a54562ac1ba276887673ca2d3d567bd366e3` (reports 1.3.1) | PASS new `mbuild.path.Path`, native assembly, and provenance |
| CGSmiles | `cgsmiles==1.0.2` | PASS released parser/writer/resolver and exact-site checks |
| RDKit | `rdkit==2026.03.3` (metadata normalizes to 2026.3.3) | PASS PDB metadata and round trips |
| OpenFF Toolkit | `openff-toolkit-base==0.18.1` (distribution `openff-toolkit`) | PASS import and metadata round trip |
| GMSO | released `gmso==0.16.2` | PASS import; no VCS provenance |
| HOOMD | `hoomd==7.1.0=cpu_py312_h9c6d337_0` | PASS CPU build import |
| ipywidgets | `ipywidgets==8.1.8` | PASS trait synchronization |
| JupyterLab | `jupyterlab==4.6.1` | PASS import and `jupyter lab --version` |
| Jupytext | `jupytext==1.19.4` | PASS pair and round-trip checks |
| Sphinx | `sphinx==8.2.3` | PASS import and warning-as-error HTML build |
| Read the Docs theme | `sphinx-rtd-theme==3.1.0` | PASS import and themed HTML build |
| anywidget | `anywidget==0.11.0` | PASS import and Python widget tests |
| MyST parser | `myst-parser==5.1.0` | PASS import and rendered Markdown with Sphinx 8.2.3 |
| mBuild runtime support | `treelib==1.7.1`, `numba==0.65.1` | PASS mBuild and Path imports |
| Verification tool | `pip==26.1.2` | PASS `python -m pip check` |

The GMSO input is the released conda-forge 0.16.2 artifact. It does not use or
silently substitute the earlier installed `cecam` Git branch at commit
`e047da8d6ce464a0318fd0ee50572370bdd7bf3b`.

The released CGSmiles 1.0.2 candidate is now accepted provisionally: it passed
the capability, exact-site, and metadata probes. The previous `mosdef`
evidence used 1.0.3.dev2 at
`48657d6f83047f144533c70787f2f94e59e7e8f5`; that development commit is not in
the accepted Pixi set.

## Verification

These commands ran against the locked environment from the repository root:

```bash
pixi run --locked --manifest-path spikes/environment/pixi.toml python -m pip check
pixi run --locked --manifest-path spikes/environment/pixi.toml python -c "import myst_parser,sphinx,sphinx_rtd_theme; assert (sphinx.__version__,myst_parser.__version__,sphinx_rtd_theme.__version__)==('8.2.3','5.1.0','3.1.0')"
pixi run --locked --manifest-path spikes/environment/pixi.toml python examples/smoke/stage0_dependency_capabilities.py
pixi run --locked --manifest-path spikes/environment/pixi.toml python examples/smoke/stage0_exact_sites.py
pixi run --locked --manifest-path spikes/environment/pixi.toml python examples/smoke/stage0_mbuild_assembly.py
pixi run --locked --manifest-path spikes/environment/pixi.toml python examples/smoke/stage0_metadata_roundtrip.py
pixi run --locked --manifest-path spikes/environment/pixi.toml python -m unittest spikes.widget.test_editor
pixi exec --spec nodejs npm --prefix spikes/widget test
pixi run --locked --manifest-path spikes/environment/pixi.toml jupytext --paired-paths examples/smoke/stage0_drag_drop.py
pixi run --locked --manifest-path spikes/environment/pixi.toml jupytext --test --to py:percent -x examples/smoke/stage0_drag_drop.ipynb
pixi run --locked --manifest-path spikes/environment/pixi.toml jupytext --diff examples/smoke/stage0_drag_drop.py examples/smoke/stage0_drag_drop.ipynb
```

| Check | Deterministic result |
| --- | --- |
| Exact version and provenance assertions | PASS; Python 3.12.13, CGSmiles 1.0.2, released GMSO 0.16.2, CPU HOOMD 7.1.0, user site disabled, and exact mBuild commit confirmed through `direct_url.json` |
| `python -m pip check` | `No broken requirements found.` |
| Dependency capability matrix | All required capabilities PASS; all accepted optional capabilities PASS; unselected `ipycytoscape` remains explicitly UNAVAILABLE |
| Exact-site CGSmiles | PASS linear, branched, cyclic, and four negative cases on released 1.0.2 |
| Native mBuild assembly | PASS linear, branched, cycle, and crosslinked K4 with three closures |
| Metadata round trip | PASS CGSmiles, OpenFF, PDB, SDF, and mBuild projections |
| Widget Python tests | 7 tests PASS |
| Pure Node tests | 4 tests PASS with host `nodejs` 26.5.0 |
| Jupytext | paired path resolved to the committed notebook, round-trip PASS, pair diff empty |
| Documentation imports | PASS `sphinx==8.2.3`, `myst-parser==5.1.0`, and `sphinx-rtd-theme==3.1.0` |
| Documentation build | PASS in `TemporaryDirectory` under `sphinx -W --keep-going -b html`; rendered a MyST note with `html_theme = 'sphinx_rtd_theme'` and left no output |

The smoke script required no clean-environment compatibility change.

## Adjustments and warnings

- Released mBuild 1.3.1 lacks the required new Path API, so mBuild remains the
  one Git pin. The installed commit reports the same 1.3.1 version; the VCS
  commit, not that version string, is authoritative.
- The pinned mBuild commit's package metadata has no `Requires-Dist` entries.
  Clean imports exposed undeclared `treelib` and `numba` requirements. They are
  explicit exact conda dependencies in the manifest. Other tested mBuild
  requirements are supplied by the requested chemistry stack.
- Sphinx 8.2.3 is the newest conda-forge Sphinx 8.x and is the accepted
  provisional pin because compatibility with the Stage 1 required Read the
  Docs theme takes priority over unneeded Sphinx 9.1. The exact combination
  `sphinx==8.2.3`, `sphinx-rtd-theme==3.1.0`, and `myst-parser==5.1.0` solved
  with `docutils==0.21.2` and passed the temporary warning-as-error build.
- Pixi initially warned that its default security policy skipped the
  `ocl-icd-system` post-link script. No insecure override was enabled. The
  locked CPU HOOMD import and all accepted probes still pass.
- Native mBuild Polymer assembly still emits inter-repeat bond order 0.0 when
  order 1 was requested. The assembly spike records this capability gap; a
  future adapter must validate and normalize from the immutable plan.
- Node is a spike build/test tool invoked through host `pixi exec`; it is not a
  Python runtime dependency and is absent from the environment lock.

## Superseded environment evidence

The earlier `/projects/jola3134/software/anaconda/envs/mosdef` run remains
useful historical evidence for the development commits, but its unrelated
PolyzyMD missing requirements and NumPy conflict made it unsuitable as a lock.
The nested Pixi environment replaces it for provisional Stage 1 dependency
acceptance: user-site packages are disabled, released CGSmiles and GMSO are
used, installation is lock-backed, and `pip check` is clean.

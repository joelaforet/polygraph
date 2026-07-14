# Phase 0 literal notebook editor spike

## Decision and evidence boundary

- Date: 2026-07-14
- Provisional final UI: `anywidget==0.11.0` with a locally bundled
  `cytoscape==3.34.0` frontend
- Python: 3.12.13
- `ipywidgets==8.1.8`, `networkx==3.6.1`, `traitlets==5.15.1`,
  `jupytext==1.19.4`
- Frontend build: Node 26.5.0, npm 11.17.0, `esbuild==0.25.6`, and
  the committed npm lock

This is a Phase 0 risk spike, not a production editor API. Headless Python and
Node tests plus a successful offline bundle build do not prove live rendering
or literal interaction in JupyterLab or VS Code. Those two manual host gates
remain pending until a person runs the acceptance steps below.

## Technology comparison

| Option | Result | Reason |
| --- | --- | --- |
| anywidget + Cytoscape.js | Selected provisionally | Anywidget provides a small trait-synchronized Python boundary while a local Cytoscape bundle supports a real external HTML palette, native drag events, pan/zoom coordinate conversion, preset positions, and graph interaction. |
| ipycytoscape | Rejected for this requirement | It provides Cytoscape integration, but its stock widget API does not establish the required literal native drag from an external fragment palette into the canvas. Adding a separate custom frontend bridge would erase the simplicity advantage. |
| Pure stock ipywidgets | Rejected for this requirement | Standard controls can provide an accessible add form, but they do not provide a graph canvas drop target with pan/zoom-aware native external drag/drop without custom browser code. |

## Architecture

`NotebookGraphEditor` accepts and owns the supplied undirected
`networkx.Graph`; that object is the only canonical chemistry state. Nodes store
only a fragment ID. Undirected edges store stable edge IDs and both explicit
`{node_id, site_id}` endpoint records, so endpoint sites are never reconstructed
from NetworkX edge iteration order.

Presentation positions and selection live outside NetworkX. Python sends a
deterministically ordered JSON snapshot containing separate `graph` and
`presentation` sections, Python-provided palette/display specs, a revision, and
visible command acknowledgement. The browser sends revisioned commands with a
unique command ID. Python validates the whole command before mutation and
increments the revision only after acceptance. Replayed IDs, stale revisions,
unknown fragments/sites, same-node edges, duplicate simple-graph edges, and
consumed sites are rejected without partial graph or presentation mutation.

The frontend uses native `dragstart`, `dragover`, and `drop`. Drop coordinates
are translated from viewport coordinates through the canvas bounding box and
current Cytoscape pan/zoom before an `add_node` command is sent. Cytoscape uses
the preset layout. Python supplies every shape, color, and label; JavaScript
does not infer chemistry. Cytoscape 3.34.0 is included in the checked-in
`static/editor.js`, CSS is checked in, and runtime makes no CDN or network
request. `THIRD_PARTY_NOTICES.md` carries the bundled license notice.

The canvas is supplemental. Each palette item has a keyboard-focusable Add
button, exact-site edges use labeled native selects and a submit button, graph
state is repeated in semantic node/edge lists with selection buttons, and
status is announced through an `aria-live` region. Widget disposal unregisters
model and DOM listeners and destroys the Cytoscape instance.

## Reproduction

Run from the repository root. The npm lock makes dependency installation and
the generated static bundle reproducible:

```bash
pixi exec --spec nodejs npm --prefix spikes/widget ci
pixi exec --spec nodejs npm --prefix spikes/widget run build
pixi exec --spec nodejs npm --prefix spikes/widget test
pixi exec --spec python=3.12 --spec anywidget=0.11.0 --spec ipywidgets=8.1.8 --spec networkx=3.6.1 --spec traitlets python -m unittest spikes.widget.test_editor
pixi exec --spec jupytext=1.19.4 jupytext --sync examples/smoke/stage0_drag_drop.py
pixi exec --spec jupytext=1.19.4 jupytext --paired-paths examples/smoke/stage0_drag_drop.py
pixi exec --spec jupytext=1.19.4 jupytext --test --to py:percent -x examples/smoke/stage0_drag_drop.ipynb
git diff --check
```

`npm run build` must leave `spikes/widget/static/editor.js` and
`spikes/widget/static/editor.css` identical to the committed resources. The
paired `.py` and `.ipynb` smoke notebook instantiate an empty canonical graph
with Glucose and Galactose in the palette. Its post-interaction assertion only
runs when an edge exists, so noninteractive execution does not claim an
interaction happened or fail because none could happen.

## Manual acceptance gates

### JupyterLab

1. Start a JupyterLab host in an environment containing the exact Python dependencies above and open `examples/smoke/stage0_drag_drop.ipynb` from the repository root.
2. Run the widget cell and confirm the palette and Cytoscape canvas render without a network request.
3. Drag Glucose from the external palette to two visibly distinct canvas positions, then pan/zoom and drop Galactose; confirm each node appears at the pointer-relative location.
4. Click a node and confirm selection and the live revision/status synchronize to Python.
5. Add `Glucose/O4` to `Galactose/O1` with the semantic form. Confirm the lists and `editor.graph` contain the exact endpoint records and a second use of either site is visibly rejected without mutation.
6. Use keyboard navigation only to activate an Add button, create an exact-site edge, select through available controls/canvas as applicable, and read the semantic lists and live status.
7. Delete a selected edge and node, then rerun the Python assertion cell.

### VS Code

1. Open the same notebook in VS Code with the exact Python environment selected as its kernel.
2. Repeat the render, offline-network, literal palette drag/drop, pan/zoom placement, node selection, exact-site edge, rejection, keyboard, semantic-list, deletion, and Python-state checks above.
3. Reopen the notebook and restart the kernel to check that widget disposal/recreation does not duplicate event handling.

## Remaining risks

- Live JupyterLab rendering and literal interaction are not yet manually verified.
- Live VS Code notebook rendering and literal interaction are not yet manually verified.
- Browser/host differences in native drag data transfer, notebook output sizing,
  focus order, screen-reader announcements, and widget disposal require the
  manual matrix above.
- The spike keeps presentation state in memory only and intentionally defines
  no persistence or production migration contract.

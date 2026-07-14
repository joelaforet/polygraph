import cytoscape from "cytoscape";
import "./editor.css";

export const FRAGMENT_MIME = "application/x-polygraph-fragment";

export function parseDragPayload(raw) {
  let value;
  try {
    value = JSON.parse(raw);
  } catch {
    throw new Error("The dropped fragment payload is not valid JSON.");
  }
  if (
    value === null ||
    typeof value !== "object" ||
    Array.isArray(value) ||
    typeof value.fragment_id !== "string" ||
    value.fragment_id.length === 0 ||
    Object.keys(value).some((key) => key !== "fragment_id")
  ) {
    throw new Error("The dropped fragment payload is malformed.");
  }
  return { fragment_id: value.fragment_id };
}

export function dropToModelPosition(clientX, clientY, rect, pan, zoom) {
  const values = [clientX, clientY, rect.left, rect.top, pan.x, pan.y, zoom];
  if (values.some((value) => !Number.isFinite(value)) || zoom <= 0) {
    throw new Error("Drop coordinates require finite values and positive zoom.");
  }
  return {
    x: (clientX - rect.left - pan.x) / zoom,
    y: (clientY - rect.top - pan.y) / zoom,
  };
}

let commandSequence = 0;

function commandId() {
  if (globalThis.crypto?.randomUUID) {
    return globalThis.crypto.randomUUID();
  }
  commandSequence += 1;
  return `widget-${Date.now()}-${commandSequence}`;
}

function replaceOptions(select, options, selectedValue) {
  select.replaceChildren();
  for (const item of options) {
    const option = document.createElement("option");
    option.value = item.value;
    option.textContent = item.label;
    option.disabled = Boolean(item.disabled);
    select.append(option);
  }
  if (options.some((item) => item.value === selectedValue && !item.disabled)) {
    select.value = selectedValue;
  }
}

function nodeOptions(snapshot) {
  return snapshot.graph.nodes.map((node) => ({
    value: node.node_id,
    label: `${node.node_id}: ${node.label}`,
  }));
}

export function render({ model, el }) {
  el.classList.add("polygraph-widget");
  el.innerHTML = `
    <section class="pg-editor" aria-label="PolyGraph fragment editor">
      <header class="pg-header">
        <div><span class="pg-kicker">Phase 0 spike</span><h2>Fragment graph</h2></div>
        <p>Drag a fragment into the canvas, or use its Add button.</p>
      </header>
      <div class="pg-workspace">
        <aside class="pg-palette" aria-label="Fragment palette">
          <h3>Fragment palette</h3>
          <div data-palette></div>
        </aside>
        <div class="pg-canvas-panel">
          <div class="pg-canvas" data-canvas role="img" aria-label="Interactive supplemental fragment graph canvas"></div>
        </div>
      </div>
      <form class="pg-edge-form" data-edge-form>
        <fieldset>
          <legend>Add an exact-site edge</legend>
          <label>First node<select data-source-node></select></label>
          <label>First site<select data-source-site></select></label>
          <label>Second node<select data-target-node></select></label>
          <label>Second site<select data-target-site></select></label>
          <button type="submit">Add edge</button>
        </fieldset>
      </form>
      <div class="pg-actions"><button type="button" data-delete>Delete selected node or edge</button></div>
      <div class="pg-data-lists">
        <section><h3>Nodes</h3><ul data-node-list></ul></section>
        <section><h3>Edges</h3><ul data-edge-list></ul></section>
      </div>
      <p class="pg-status" data-status role="status" aria-live="polite"></p>
    </section>`;

  const canvas = el.querySelector("[data-canvas]");
  const palette = el.querySelector("[data-palette]");
  const edgeForm = el.querySelector("[data-edge-form]");
  const sourceNode = el.querySelector("[data-source-node]");
  const sourceSite = el.querySelector("[data-source-site]");
  const targetNode = el.querySelector("[data-target-node]");
  const targetSite = el.querySelector("[data-target-site]");
  const nodeList = el.querySelector("[data-node-list]");
  const edgeList = el.querySelector("[data-edge-list]");
  const status = el.querySelector("[data-status]");
  const deleteButton = el.querySelector("[data-delete]");

  const cy = cytoscape({
    container: canvas,
    elements: [],
    layout: { name: "preset" },
    style: [
      {
        selector: "node",
        style: {
          "background-color": "data(color)",
          shape: "data(shape)",
          label: "data(displayLabel)",
          color: "#172033",
          "font-size": 12,
          "font-weight": 700,
          "text-valign": "center",
          "text-halign": "center",
          width: 56,
          height: 56,
          "border-width": 2,
          "border-color": "#ffffff",
        },
      },
      {
        selector: "edge",
        style: {
          width: 3,
          "line-color": "#65748b",
          "curve-style": "bezier",
        },
      },
      {
        selector: ":selected",
        style: { "border-color": "#f04e30", "border-width": 5, "line-color": "#f04e30" },
      },
    ],
  });

  function send(type, payload = {}) {
    const snapshot = model.get("snapshot");
    model.set("command", {
      command_id: commandId(),
      revision: snapshot.revision,
      type,
      payload,
    });
    model.save_changes();
  }

  function sitesFor(snapshot, nodeId) {
    const node = snapshot.graph.nodes.find((item) => item.node_id === nodeId);
    return (node?.sites ?? []).map((site) => ({
      value: site.site_id,
      label: `${site.site_id}: ${site.label}${site.consumed ? " (used)" : ""}`,
      disabled: site.consumed,
    }));
  }

  function refreshSites(select, nodeSelect) {
    const snapshot = model.get("snapshot");
    replaceOptions(select, sitesFor(snapshot, nodeSelect.value), select.value);
  }

  function update() {
    const snapshot = model.get("snapshot");
    const previousSource = sourceNode.value;
    const previousTarget = targetNode.value;

    palette.replaceChildren();
    for (const fragment of snapshot.palette) {
      const item = document.createElement("article");
      item.className = "pg-fragment";
      item.draggable = true;
      item.dataset.fragmentId = fragment.fragment_id;
      item.style.setProperty("--fragment-color", fragment.display.color);
      const name = document.createElement("strong");
      name.textContent = `${fragment.display.label} ${fragment.label}`;
      const sites = document.createElement("span");
      sites.textContent = `Sites: ${fragment.sites.map((site) => site.site_id).join(", ")}`;
      const add = document.createElement("button");
      add.type = "button";
      add.dataset.addFragment = fragment.fragment_id;
      add.textContent = `Add ${fragment.label}`;
      item.append(name, sites, add);
      palette.append(item);
    }

    const positions = snapshot.presentation.positions;
    const elements = snapshot.graph.nodes.map((node) => ({
      group: "nodes",
      data: {
        id: node.node_id,
        displayLabel: node.display.label,
        color: node.display.color,
        shape: node.display.shape,
      },
      position: positions[node.node_id],
    }));
    for (const edge of snapshot.graph.edges) {
      elements.push({
        group: "edges",
        data: {
          id: edge.edge_id,
          source: edge.endpoints[0].node_id,
          target: edge.endpoints[1].node_id,
        },
      });
    }
    cy.elements().remove();
    cy.add(elements);
    cy.layout({ name: "preset", fit: false }).run();
    const selection = snapshot.presentation.selection;
    if (selection) {
      cy.getElementById(selection.id).select();
    }

    const nodes = nodeOptions(snapshot);
    replaceOptions(sourceNode, nodes, previousSource);
    replaceOptions(targetNode, nodes, previousTarget || nodes.at(1)?.value);
    refreshSites(sourceSite, sourceNode);
    refreshSites(targetSite, targetNode);
    edgeForm.querySelector("button").disabled = nodes.length < 2;

    nodeList.replaceChildren();
    for (const node of snapshot.graph.nodes) {
      const item = document.createElement("li");
      const used = node.sites.filter((site) => site.consumed).map((site) => site.site_id);
      const description = document.createElement("span");
      description.textContent = `${node.node_id}, ${node.label}; used sites: ${used.join(", ") || "none"} `;
      const select = document.createElement("button");
      select.type = "button";
      select.dataset.selectNode = node.node_id;
      select.textContent = `Select ${node.node_id}`;
      item.append(description, select);
      nodeList.append(item);
    }
    edgeList.replaceChildren();
    for (const edge of snapshot.graph.edges) {
      const item = document.createElement("li");
      const [first, second] = edge.endpoints;
      const description = document.createElement("span");
      description.textContent = `${edge.edge_id}: ${first.node_id}/${first.site_id} to ${second.node_id}/${second.site_id} `;
      const select = document.createElement("button");
      select.type = "button";
      select.dataset.selectEdge = edge.edge_id;
      select.textContent = `Select ${edge.edge_id}`;
      item.append(description, select);
      edgeList.append(item);
    }
    status.textContent = `Revision ${snapshot.revision}. ${snapshot.ack.message}`;
    deleteButton.disabled = selection === null;
  }

  function onPaletteClick(event) {
    const button = event.target.closest("[data-add-fragment]");
    if (button) {
      const count = model.get("snapshot").graph.nodes.length;
      send("add_node", {
        fragment_id: button.dataset.addFragment,
        position: { x: 90 + (count % 5) * 85, y: 90 + Math.floor(count / 5) * 85 },
      });
    }
  }

  function onDragStart(event) {
    const fragment = event.target.closest("[data-fragment-id]");
    if (!fragment || !event.dataTransfer) return;
    event.dataTransfer.effectAllowed = "copy";
    event.dataTransfer.setData(
      FRAGMENT_MIME,
      JSON.stringify({ fragment_id: fragment.dataset.fragmentId }),
    );
  }

  function onDragOver(event) {
    event.preventDefault();
    if (event.dataTransfer) event.dataTransfer.dropEffect = "copy";
  }

  function onDrop(event) {
    event.preventDefault();
    try {
      const payload = parseDragPayload(event.dataTransfer?.getData(FRAGMENT_MIME) ?? "");
      const position = dropToModelPosition(
        event.clientX,
        event.clientY,
        canvas.getBoundingClientRect(),
        cy.pan(),
        cy.zoom(),
      );
      send("add_node", { ...payload, position });
    } catch (error) {
      status.textContent = error instanceof Error ? error.message : String(error);
    }
  }

  function onNodeChange(event) {
    refreshSites(event.currentTarget === sourceNode ? sourceSite : targetSite, event.currentTarget);
  }

  function onEdgeSubmit(event) {
    event.preventDefault();
    send("add_edge", {
      source: { node_id: sourceNode.value, site_id: sourceSite.value },
      target: { node_id: targetNode.value, site_id: targetSite.value },
    });
  }

  function onDelete() {
    send("delete_selected");
  }

  function onListClick(event) {
    const nodeButton = event.target.closest("[data-select-node]");
    const edgeButton = event.target.closest("[data-select-edge]");
    if (nodeButton) send("select_node", { node_id: nodeButton.dataset.selectNode });
    if (edgeButton) send("select_edge", { edge_id: edgeButton.dataset.selectEdge });
  }

  const onNodeTap = (event) => send("select_node", { node_id: event.target.id() });
  const onEdgeTap = (event) => send("select_edge", { edge_id: event.target.id() });
  const onDragFree = (event) => send("move_node", {
    node_id: event.target.id(),
    position: event.target.position(),
  });

  palette.addEventListener("click", onPaletteClick);
  palette.addEventListener("dragstart", onDragStart);
  canvas.addEventListener("dragover", onDragOver);
  canvas.addEventListener("drop", onDrop);
  sourceNode.addEventListener("change", onNodeChange);
  targetNode.addEventListener("change", onNodeChange);
  edgeForm.addEventListener("submit", onEdgeSubmit);
  deleteButton.addEventListener("click", onDelete);
  nodeList.addEventListener("click", onListClick);
  edgeList.addEventListener("click", onListClick);
  cy.on("tap", "node", onNodeTap);
  cy.on("tap", "edge", onEdgeTap);
  cy.on("dragfree", "node", onDragFree);
  model.on("change:snapshot", update);
  update();

  return () => {
    model.off("change:snapshot", update);
    palette.removeEventListener("click", onPaletteClick);
    palette.removeEventListener("dragstart", onDragStart);
    canvas.removeEventListener("dragover", onDragOver);
    canvas.removeEventListener("drop", onDrop);
    sourceNode.removeEventListener("change", onNodeChange);
    targetNode.removeEventListener("change", onNodeChange);
    edgeForm.removeEventListener("submit", onEdgeSubmit);
    deleteButton.removeEventListener("click", onDelete);
    nodeList.removeEventListener("click", onListClick);
    edgeList.removeEventListener("click", onListClick);
    cy.destroy();
  };
}

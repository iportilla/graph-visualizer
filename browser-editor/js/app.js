const STORAGE_KEY = "graph-visualizer.browser-editor.v1";
const NODE_COLORS = ["#4f8cff", "#f05d6c", "#57c07a", "#f2aa4c", "#a86bff", "#2cd9c5"];
const SAMPLE_GRAPH = {
  nodes: [
    { id: 1, x: 220, y: 220, label: "Alice", color: "#4f8cff", radius: 30 },
    { id: 2, x: 480, y: 180, label: "Bob", color: "#f05d6c", radius: 30 },
    { id: 3, x: 620, y: 400, label: "Carol", color: "#57c07a", radius: 30 },
    { id: 4, x: 320, y: 480, label: "Docs", color: "#f2aa4c", radius: 30 }
  ],
  edges: [
    { id: 1, src: 1, dst: 2, label: "KNOWS" },
    { id: 2, src: 2, dst: 3, label: "REVIEWS" },
    { id: 3, src: 1, dst: 4, label: "USES" },
    { id: 4, src: 4, dst: 3, label: "LINKS" }
  ]
};

const state = {
  graph: cloneGraph(SAMPLE_GRAPH),
  camera: { x: 0, y: 0, width: 1600, height: 1000 },
  mode: "select",
  selection: null,
  connectSource: null,
  interaction: null,
  saveTimer: null
};

const svg = document.getElementById("graph-canvas");
const edgesLayer = document.getElementById("edges-layer");
const previewLayer = document.getElementById("edge-preview-layer");
const nodesLayer = document.getElementById("nodes-layer");
const fileInput = document.getElementById("file-input");
const statusBar = document.getElementById("status-bar");

const buttons = {
  select: document.getElementById("select-mode"),
  add: document.getElementById("add-node"),
  connect: document.getElementById("connect-mode"),
  delete: document.getElementById("delete-mode"),
  fit: document.getElementById("fit-view"),
  sample: document.getElementById("load-sample"),
  clear: document.getElementById("clear-graph"),
  import: document.getElementById("import-json"),
  export: document.getElementById("export-json"),
  deleteNode: document.getElementById("delete-node"),
  deleteEdge: document.getElementById("delete-edge")
};

const inspector = {
  empty: document.getElementById("empty-selection"),
  node: document.getElementById("node-properties"),
  edge: document.getElementById("edge-properties"),
  nodeId: document.getElementById("node-id"),
  nodeLabel: document.getElementById("node-label"),
  nodeColor: document.getElementById("node-color"),
  nodeRadius: document.getElementById("node-radius"),
  nodeX: document.getElementById("node-x"),
  nodeY: document.getElementById("node-y"),
  edgeId: document.getElementById("edge-id"),
  edgeLabel: document.getElementById("edge-label"),
  edgeEnds: document.getElementById("edge-ends"),
  nodeCount: document.getElementById("node-count"),
  edgeCount: document.getElementById("edge-count"),
  mode: document.getElementById("mode-label"),
  zoom: document.getElementById("zoom-label")
};

function cloneGraph(graph) {
  return {
    nodes: graph.nodes.map((node) => ({ ...node })),
    edges: graph.edges.map((edge) => ({ ...edge }))
  };
}

function normalizeGraph(raw) {
  if (!raw || !Array.isArray(raw.nodes) || !Array.isArray(raw.edges)) {
    throw new Error("Invalid graph JSON");
  }

  const nodes = raw.nodes.map((node, index) => ({
    id: Number.isFinite(Number(node.id)) ? Number(node.id) : index + 1,
    x: Number(node.x) || 0,
    y: Number(node.y) || 0,
    label: String(node.label || `Node ${index + 1}`),
    color: String(node.color || NODE_COLORS[index % NODE_COLORS.length]),
    radius: clampRadius(node.radius)
  }));

  const nodeIds = new Set(nodes.map((node) => node.id));
  const edges = raw.edges
    .filter((edge) => nodeIds.has(Number(edge.src)) && nodeIds.has(Number(edge.dst)))
    .map((edge, index) => ({
      id: Number.isFinite(Number(edge.id)) ? Number(edge.id) : index + 1,
      src: Number(edge.src),
      dst: Number(edge.dst),
      label: String(edge.label || "")
    }));

  return { nodes, edges };
}

function clampRadius(value) {
  const radius = Number(value);
  if (!Number.isFinite(radius)) {
    return 30;
  }
  return Math.max(12, Math.min(80, Math.round(radius)));
}

function getNode(id) {
  return state.graph.nodes.find((node) => node.id === id) || null;
}

function getEdge(id) {
  return state.graph.edges.find((edge) => edge.id === id) || null;
}

function nextId(items) {
  return items.reduce((max, item) => Math.max(max, item.id || 0), 0) + 1;
}

function worldPoint(event) {
  const point = svg.createSVGPoint();
  point.x = event.clientX;
  point.y = event.clientY;
  return point.matrixTransform(svg.getScreenCTM().inverse());
}

function graphBounds() {
  if (!state.graph.nodes.length) {
    return { x: -800, y: -500, width: 1600, height: 1000 };
  }

  const padding = 140;
  const xs = state.graph.nodes.map((node) => node.x);
  const ys = state.graph.nodes.map((node) => node.y);
  const minX = Math.min(...xs) - padding;
  const maxX = Math.max(...xs) + padding;
  const minY = Math.min(...ys) - padding;
  const maxY = Math.max(...ys) + padding;
  const width = Math.max(800, maxX - minX);
  const height = Math.max(600, maxY - minY);
  return { x: minX, y: minY, width, height };
}

function fitView() {
  state.camera = graphBounds();
  render();
  persistSoon();
}

function setMode(mode) {
  state.mode = mode;
  if (mode !== "connect") {
    state.connectSource = null;
  }
  if (mode !== "delete") {
    state.interaction = null;
  }
  syncButtons();
  render();
}

function syncButtons() {
  buttons.select.classList.toggle("is-active", state.mode === "select");
  buttons.add.classList.toggle("is-active", state.mode === "add");
  buttons.connect.classList.toggle("is-active", state.mode === "connect");
  buttons.delete.classList.toggle("is-active", state.mode === "delete");
}

function persistSoon() {
  window.clearTimeout(state.saveTimer);
  state.saveTimer = window.setTimeout(() => {
    const payload = {
      version: 1,
      camera: state.camera,
      graph: state.graph
    };
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
    statusBar.textContent = "Saved locally";
  }, 150);
}

function loadFromStorage() {
  const raw = window.localStorage.getItem(STORAGE_KEY);
  if (!raw) {
    return false;
  }

  const parsed = JSON.parse(raw);
  state.graph = normalizeGraph(parsed.graph);
  if (parsed.camera) {
    state.camera = {
      x: Number(parsed.camera.x) || 0,
      y: Number(parsed.camera.y) || 0,
      width: Math.max(600, Number(parsed.camera.width) || 1600),
      height: Math.max(400, Number(parsed.camera.height) || 1000)
    };
  } else {
    state.camera = graphBounds();
  }
  return true;
}

function saveImmediately() {
  window.clearTimeout(state.saveTimer);
  const payload = {
    version: 1,
    camera: state.camera,
    graph: state.graph
  };
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
  statusBar.textContent = "Saved locally";
}

function render() {
  svg.setAttribute(
    "viewBox",
    `${state.camera.x} ${state.camera.y} ${state.camera.width} ${state.camera.height}`
  );

  edgesLayer.innerHTML = state.graph.edges.map(renderEdge).join("");
  previewLayer.innerHTML = renderPreview();
  nodesLayer.innerHTML = state.graph.nodes.map(renderNode).join("");
  syncInspector();
  syncStats();
  syncButtons();
  if (state.mode === "connect" && state.connectSource) {
    const node = getNode(state.connectSource);
    if (node) {
      statusBar.textContent = `Connect mode: pick a target for "${node.label}"`;
    }
  } else if (state.mode === "add") {
    statusBar.textContent = "Add mode: click the canvas to place a node";
  } else if (state.mode === "delete") {
    statusBar.textContent = "Delete mode: click a node or edge to remove it";
  } else {
    statusBar.textContent = "Select mode: drag nodes or pan the canvas";
  }
}

function renderEdge(edge) {
  const src = getNode(edge.src);
  const dst = getNode(edge.dst);
  if (!src || !dst) {
    return "";
  }

  const selected = state.selection?.type === "edge" && state.selection.id === edge.id;
  const midX = (src.x + dst.x) / 2;
  const midY = (src.y + dst.y) / 2 - 8;

  return `
    <g class="edge${selected ? " is-selected" : ""}" data-edge-id="${edge.id}">
      <line x1="${src.x}" y1="${src.y}" x2="${dst.x}" y2="${dst.y}" stroke="rgba(144, 155, 214, 0.85)" stroke-width="3" marker-end="url(#arrow)"></line>
      ${edge.label ? `<text x="${midX}" y="${midY}" text-anchor="middle">${escapeXml(edge.label)}</text>` : ""}
    </g>
  `;
}

function renderPreview() {
  if (state.mode !== "connect" || !state.connectSource || !state.interaction?.pointer) {
    return "";
  }

  const source = getNode(state.connectSource);
  if (!source) {
    return "";
  }

  const target = state.interaction.pointer;
  return `
    <g class="edge-preview">
      <line x1="${source.x}" y1="${source.y}" x2="${target.x}" y2="${target.y}"></line>
      <circle cx="${target.x}" cy="${target.y}" r="5"></circle>
    </g>
  `;
}

function renderNode(node) {
  const selected = state.selection?.type === "node" && state.selection.id === node.id;
  return `
    <g class="node${selected ? " is-selected" : ""}" data-node-id="${node.id}">
      <circle cx="${node.x}" cy="${node.y}" r="${node.radius}" fill="${node.color}" stroke="rgba(255,255,255,0.15)"></circle>
      <text x="${node.x}" y="${node.y + 5}" text-anchor="middle">${escapeXml(node.label)}</text>
    </g>
  `;
}

function escapeXml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&apos;");
}

function syncStats() {
  inspector.nodeCount.textContent = String(state.graph.nodes.length);
  inspector.edgeCount.textContent = String(state.graph.edges.length);
  inspector.mode.textContent = state.mode;
  inspector.zoom.textContent = `${Math.round((1600 / state.camera.width) * 100)}%`;
}

function syncInspector() {
  const selection = state.selection;
  const hasNode = selection?.type === "node";
  const hasEdge = selection?.type === "edge";

  inspector.empty.classList.toggle("is-hidden", hasNode || hasEdge);
  inspector.node.classList.toggle("is-hidden", !hasNode);
  inspector.edge.classList.toggle("is-hidden", !hasEdge);

  if (hasNode) {
    const node = getNode(selection.id);
    if (!node) {
      state.selection = null;
      return syncInspector();
    }

    inspector.nodeId.value = String(node.id);
    inspector.nodeLabel.value = node.label;
    inspector.nodeColor.value = normalizeHex(node.color);
    inspector.nodeRadius.value = String(node.radius);
    inspector.nodeX.value = String(Math.round(node.x));
    inspector.nodeY.value = String(Math.round(node.y));
  } else if (hasEdge) {
    const edge = getEdge(selection.id);
    if (!edge) {
      state.selection = null;
      return syncInspector();
    }

    const src = getNode(edge.src);
    const dst = getNode(edge.dst);
    inspector.edgeId.value = String(edge.id);
    inspector.edgeLabel.value = edge.label;
    inspector.edgeEnds.textContent = `${src ? src.label : edge.src} → ${dst ? dst.label : edge.dst}`;
  }
}

function normalizeHex(value) {
  const hex = String(value || "#ffffff").trim();
  return /^#[0-9a-fA-F]{6}$/.test(hex) ? hex : "#ffffff";
}

function selectNode(id) {
  state.selection = { type: "node", id };
  render();
}

function selectEdge(id) {
  state.selection = { type: "edge", id };
  render();
}

function clearSelection() {
  state.selection = null;
  render();
}

function addNodeAt(point) {
  const label = window.prompt("Node label", `Node ${nextId(state.graph.nodes)}`);
  if (label === null) {
    return;
  }

  const id = nextId(state.graph.nodes);
  state.graph.nodes.push({
    id,
    x: point.x,
    y: point.y,
    label: label.trim() || `Node ${id}`,
    color: NODE_COLORS[state.graph.nodes.length % NODE_COLORS.length],
    radius: 30
  });

  persistSoon();
  setMode("select");
}

function deleteNode(id) {
  const node = getNode(id);
  if (!node) {
    return;
  }

  state.graph.nodes = state.graph.nodes.filter((item) => item.id !== id);
  state.graph.edges = state.graph.edges.filter((edge) => edge.src !== id && edge.dst !== id);
  if (state.selection?.type === "node" && state.selection.id === id) {
    state.selection = null;
  }
  if (state.connectSource === id) {
    state.connectSource = null;
  }
  persistSoon();
  render();
}

function deleteEdge(id) {
  state.graph.edges = state.graph.edges.filter((edge) => edge.id !== id);
  if (state.selection?.type === "edge" && state.selection.id === id) {
    state.selection = null;
  }
  persistSoon();
  render();
}

function createEdge(srcId, dstId) {
  if (srcId === dstId) {
    return;
  }

  const exists = state.graph.edges.some(
    (edge) =>
      (edge.src === srcId && edge.dst === dstId) ||
      (edge.src === dstId && edge.dst === srcId)
  );
  if (exists) {
    statusBar.textContent = "That edge already exists";
    return;
  }

  state.graph.edges.push({
    id: nextId(state.graph.edges),
    src: srcId,
    dst: dstId,
    label: ""
  });
  persistSoon();
  render();
}

function startPan(event) {
  state.interaction = {
    kind: "pan",
    start: worldPoint(event),
    camera: { ...state.camera },
    pointerId: event.pointerId,
    pointer: null
  };
  svg.setPointerCapture(event.pointerId);
}

function startNodeDrag(event, node) {
  const point = worldPoint(event);
  state.interaction = {
    kind: "drag-node",
    nodeId: node.id,
    offsetX: point.x - node.x,
    offsetY: point.y - node.y,
    pointerId: event.pointerId,
    pointer: null
  };
  svg.setPointerCapture(event.pointerId);
}

function handlePointerDown(event) {
  const nodeElement = event.target.closest?.("[data-node-id]");
  const edgeElement = event.target.closest?.("[data-edge-id]");
  const point = worldPoint(event);

  if (nodeElement) {
    const nodeId = Number(nodeElement.dataset.nodeId);
    if (state.mode === "delete") {
      deleteNode(nodeId);
      return;
    }
    if (state.mode === "connect") {
      if (state.connectSource === null) {
        state.connectSource = nodeId;
        state.interaction = { kind: "connect", pointer: point, pointerId: event.pointerId };
        svg.setPointerCapture(event.pointerId);
        render();
      } else if (state.connectSource !== nodeId) {
        createEdge(state.connectSource, nodeId);
        state.connectSource = null;
        state.interaction = null;
        setMode("select");
      }
      return;
    }
    selectNode(nodeId);
    startNodeDrag(event, getNode(nodeId));
    return;
  }

  if (edgeElement) {
    const edgeId = Number(edgeElement.dataset.edgeId);
    if (state.mode === "delete") {
      deleteEdge(edgeId);
      return;
    }
    selectEdge(edgeId);
    return;
  }

  if (state.mode === "add") {
    addNodeAt(point);
    return;
  }

  if (state.mode === "select") {
    clearSelection();
    startPan(event);
    return;
  }

  if (state.mode === "connect") {
    clearSelection();
    state.interaction = { kind: "connect", pointer: point, pointerId: event.pointerId };
    svg.setPointerCapture(event.pointerId);
    return;
  }

  if (state.mode === "delete") {
    clearSelection();
  }
}

function handlePointerMove(event) {
  if (!state.interaction) {
    return;
  }

  const point = worldPoint(event);
  state.interaction.pointer = point;

  if (state.interaction.kind === "pan") {
    const dx = state.interaction.start.x - point.x;
    const dy = state.interaction.start.y - point.y;
    state.camera = {
      x: state.interaction.camera.x + dx,
      y: state.interaction.camera.y + dy,
      width: state.interaction.camera.width,
      height: state.interaction.camera.height
    };
    render();
    return;
  }

  if (state.interaction.kind === "drag-node") {
    const node = getNode(state.interaction.nodeId);
    if (!node) {
      return;
    }
    node.x = point.x - state.interaction.offsetX;
    node.y = point.y - state.interaction.offsetY;
    render();
    persistSoon();
  }

  if (state.interaction.kind === "connect") {
    render();
  }
}

function handlePointerUp(event) {
  if (!state.interaction) {
    return;
  }

  if (state.interaction.pointerId === event.pointerId && svg.hasPointerCapture(event.pointerId)) {
    svg.releasePointerCapture(event.pointerId);
  }
  state.interaction = state.mode === "connect" && state.connectSource
    ? { kind: "connect", pointer: state.interaction.pointer, pointerId: event.pointerId }
    : null;
  if (!state.interaction) {
    render();
  }
}

function handleClick(event) {
  const nodeElement = event.target.closest?.("[data-node-id]");
  const edgeElement = event.target.closest?.("[data-edge-id]");

  if (nodeElement && state.mode === "delete") {
    return;
  }

  if (nodeElement) {
    const nodeId = Number(nodeElement.dataset.nodeId);
    if (state.mode === "select") {
      selectNode(nodeId);
    } else if (state.mode === "connect") {
      if (state.connectSource === null) {
        state.connectSource = nodeId;
        render();
      } else if (state.connectSource !== nodeId) {
        createEdge(state.connectSource, nodeId);
        state.connectSource = null;
        setMode("select");
      }
    }
    return;
  }

  if (edgeElement) {
    const edgeId = Number(edgeElement.dataset.edgeId);
    if (state.mode === "select") {
      selectEdge(edgeId);
    }
    return;
  }

  if (state.mode === "select") {
    clearSelection();
  }
}

function handleWheel(event) {
  event.preventDefault();
  const zoomFactor = event.deltaY > 0 ? 1.1 : 0.9;
  const before = worldPoint(event);

  const nextWidth = Math.min(6000, Math.max(400, state.camera.width * zoomFactor));
  const nextHeight = Math.min(4000, Math.max(300, state.camera.height * zoomFactor));
  state.camera = {
    x: before.x - ((before.x - state.camera.x) * nextWidth) / state.camera.width,
    y: before.y - ((before.y - state.camera.y) * nextHeight) / state.camera.height,
    width: nextWidth,
    height: nextHeight
  };
  render();
  persistSoon();
}

function handleImport() {
  fileInput.value = "";
  fileInput.click();
}

async function importGraphFile(file) {
  const text = await file.text();
  const parsed = JSON.parse(text);
  state.graph = normalizeGraph(parsed);
  state.selection = null;
  state.connectSource = null;
  state.camera = graphBounds();
  render();
  saveImmediately();
}

function exportGraph() {
  const payload = JSON.stringify(state.graph, null, 2);
  const blob = new Blob([payload], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = "graph.json";
  anchor.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 0);
  statusBar.textContent = "Exported graph.json";
}

function clearGraph() {
  state.graph = { nodes: [], edges: [] };
  state.selection = null;
  state.connectSource = null;
  state.camera = { x: -800, y: -500, width: 1600, height: 1000 };
  render();
  persistSoon();
}

function loadSampleGraph() {
  state.graph = cloneGraph(SAMPLE_GRAPH);
  state.selection = null;
  state.connectSource = null;
  state.camera = graphBounds();
  render();
  saveImmediately();
}

function bindInspectorEvents() {
  inspector.nodeLabel.addEventListener("input", () => {
    if (state.selection?.type !== "node") {
      return;
    }
    const node = getNode(state.selection.id);
    if (!node) {
      return;
    }
    node.label = inspector.nodeLabel.value;
    persistSoon();
    render();
  });

  inspector.nodeColor.addEventListener("input", () => {
    if (state.selection?.type !== "node") {
      return;
    }
    const node = getNode(state.selection.id);
    if (!node) {
      return;
    }
    node.color = inspector.nodeColor.value;
    persistSoon();
    render();
  });

  inspector.nodeRadius.addEventListener("input", () => {
    if (state.selection?.type !== "node") {
      return;
    }
    const node = getNode(state.selection.id);
    if (!node) {
      return;
    }
    node.radius = clampRadius(inspector.nodeRadius.value);
    persistSoon();
    render();
  });

  inspector.nodeX.addEventListener("input", () => {
    if (state.selection?.type !== "node") {
      return;
    }
    const node = getNode(state.selection.id);
    if (!node) {
      return;
    }
    node.x = Number(inspector.nodeX.value) || 0;
    persistSoon();
    render();
  });

  inspector.nodeY.addEventListener("input", () => {
    if (state.selection?.type !== "node") {
      return;
    }
    const node = getNode(state.selection.id);
    if (!node) {
      return;
    }
    node.y = Number(inspector.nodeY.value) || 0;
    persistSoon();
    render();
  });

  inspector.edgeLabel.addEventListener("input", () => {
    if (state.selection?.type !== "edge") {
      return;
    }
    const edge = getEdge(state.selection.id);
    if (!edge) {
      return;
    }
    edge.label = inspector.edgeLabel.value;
    persistSoon();
    render();
  });
}

function bindToolbarEvents() {
  buttons.select.addEventListener("click", () => setMode("select"));
  buttons.add.addEventListener("click", () => setMode("add"));
  buttons.connect.addEventListener("click", () => setMode("connect"));
  buttons.delete.addEventListener("click", () => setMode("delete"));
  buttons.fit.addEventListener("click", fitView);
  buttons.sample.addEventListener("click", loadSampleGraph);
  buttons.clear.addEventListener("click", clearGraph);
  buttons.import.addEventListener("click", handleImport);
  buttons.export.addEventListener("click", exportGraph);
  buttons.deleteNode.addEventListener("click", () => {
    if (state.selection?.type === "node") {
      deleteNode(state.selection.id);
    }
  });
  buttons.deleteEdge.addEventListener("click", () => {
    if (state.selection?.type === "edge") {
      deleteEdge(state.selection.id);
    }
  });

  fileInput.addEventListener("change", async () => {
    const file = fileInput.files?.[0];
    if (!file) {
      return;
    }
    try {
      await importGraphFile(file);
    } catch (error) {
      window.alert(`Could not import graph: ${error.message}`);
    }
  });
}

function bindCanvasEvents() {
  svg.addEventListener("pointerdown", handlePointerDown);
  svg.addEventListener("pointermove", handlePointerMove);
  svg.addEventListener("pointerup", handlePointerUp);
  svg.addEventListener("pointercancel", handlePointerUp);
  svg.addEventListener("click", handleClick);
  svg.addEventListener("wheel", handleWheel, { passive: false });
}

function bindKeyboardEvents() {
  window.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      state.connectSource = null;
      state.interaction = null;
      setMode("select");
    }

    if (event.key === "Delete" || event.key === "Backspace") {
      if (state.selection?.type === "node") {
        deleteNode(state.selection.id);
      } else if (state.selection?.type === "edge") {
        deleteEdge(state.selection.id);
      }
    }
  });
}

function bootstrap() {
  try {
    const restored = loadFromStorage();
    if (!restored) {
      state.camera = graphBounds();
    }
  } catch (error) {
    state.graph = cloneGraph(SAMPLE_GRAPH);
    state.camera = graphBounds();
    console.warn(error);
  }

  bindToolbarEvents();
  bindInspectorEvents();
  bindCanvasEvents();
  bindKeyboardEvents();
  render();
  persistSoon();
}

bootstrap();

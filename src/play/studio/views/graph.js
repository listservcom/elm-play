// the studio's graph view: the drawing, its header controls, the settings rail, and the sample.
// Loaded before the page's main script; it uses the page's state and helpers as globals.

// the graph's views: json, drawn, panes (one slot each, ghosts keep the places when the graph is not shown)
function graphModes(on) {
  const ghost = `<span class="slot ghost"></span>`;
  const modes = [["json", "braces", "json"], ["panes", "columns", "panes"], ["drawn", "graph-star", "graph"]];
  return on ? modes.map(([m, ic, tip]) => `<button class="slot ${state.show === m ? "on" : ""}" data-show="${m}" title="${tip}">${icon(ic)}</button>`).join("") : ghost.repeat(3);
}

// the drawing's ids and labels switches: on the right of the Graph section header, above the drawing
function drawnSwitches() {
  return iconButton("hash", "s", `data-ids title="ids"`, state.showIds ? "on" : "")
    + iconButton("circle-dot", "s", `data-node-labels title="node labels"`, state.showNodeLabels ? "on" : "")
    + iconButton("spline", "s", `data-edge-labels title="edge labels"`, state.showEdgeLabels ? "on" : "");
}
// the Graph section header's right side: two slots that line up in every view; what they hold follows the view
function graphSlots() {
  if (state.show === "drawn") return drawnSwitches();
  const empty = `<span class="pslot"></span>`;
  if (state.show === "json") {
    // the rightmost slot: the view's name is the tooltip (compact or full)
    return empty + iconButton(state.view === "compact" ? "minimize" : "maximize", "s", `data-toggleview title="${state.view}"`);
  }
  return empty + empty;
}
// the graph's controls on the right of its bar: refocus, picture and the settings gear
function graphTools(on) {
  const ghost = `<span class="slot ghost"></span>`;
  // the run's details (the info button) are in every graph view; the slot stays in place when the graph is not shown
  const info = on ? `<button class="slot ${state.showInfo ? "on" : ""}" data-info title="details">${icon("info")}</button>` : ghost;
  // the drawing's own switches; the slots stay in place in the other views
  const c = on && state.show === "drawn"
    ? `<button class="slot" data-focus title="refocus">${icon("focus")}</button>`
      + `<button class="slot" data-shot title="save picture of the graph">${icon("camera")}</button>`
      + `<button class="slot ${state.rail ? "on" : ""}" data-rail-toggle title="graph settings">${icon("gear")}</button>`
    : ghost.repeat(3);
  // panes mode: the compact | full toggle is the rightmost slot, the same place as in the json view
  if (on && state.show === "panes") {
    return info + ghost.repeat(2) + `<button class="slot" data-toggleview title="${state.view}">${icon(state.view === "compact" ? "minimize" : "maximize")}</button>`;
  }
  return info + c;
}

// the graph's own header, under the tab bar: its views on the left, its controls and gear on the right
function graphHeader(on) {
  return `<div class="ptabs"><div class="tabs">${graphModes(on)}</div><div class="controls">${graphTools(on)}</div></div>`;
}

// the drawing in its work shell: the drawing on the left, the settings rail on the right when open
function drawnHTML(attrs) {
  return workShellHTML({ main: `<div id="graph" ${attrs}></div>`, rail: settingsRailHTML(), open: state.rail });
}
function settingsRailHTML() {
  const rows = SETTINGS.map((s) => `<div class="set-row"><span class="set-label">${s.label}</span><span class="pills">`
    + s.options.map(([v, label]) => `<button class="pill ${state.set[s.key] === v ? "on" : ""}" data-setting="${s.key}" data-value="${v}">${label}</button>`).join("")
    + `</span></div>`).join("");
  const follow = `<div class="set-row"><span class="set-label">edge labels</span><span class="pills">`
    + `<button class="pill ${state.rotateLabels ? "on" : ""}" data-rotate>follow line</button></span></div>`;
  return railHeadHTML("graph settings", "data-rail-toggle") + `<div class="rail-body set-rows">${rows}${follow}</div>`;
}

// labels on the drawing are cut to LABEL_MAX characters; the full caption shows on hover
const LABEL_MAX = 24;
// what an item shows as its text: its id, its label, or both
// a node's or an edge's label: its id (both kinds, when on) and its label, each switched on or off by its kind
const labelOf = (ele) => {
  const label = ele.isNode() ? state.showNodeLabels : state.showEdgeLabels;
  return [state.showIds ? ele.data("idText") : null, label ? ele.data("label") : null].filter(Boolean).join("  ·  ");
};
const shortLabel = (s) => (s && s.length > LABEL_MAX ? s.slice(0, LABEL_MAX - 1) + "…" : s || "");
// the drawing's layout and view are kept per graph, so redrawing (for a switch) keeps them where they were
const layoutKey = () => "layout:" + ($("graph").dataset.for || "graph");
const savedLayout = () => { try { return JSON.parse(localStorage.getItem(layoutKey()) || "null"); } catch { return null; } };
let layoutSaveTimer = null;
function saveLayout(cy) {
  if (state.rail) return; // the sample is not the graph: its positions are not saved
  clearTimeout(layoutSaveTimer);
  layoutSaveTimer = setTimeout(() => {
    const nodes = {};
    cy.nodes().forEach((n) => { nodes[n.id().slice(5)] = n.position(); });
    remember(layoutKey(), JSON.stringify({ nodes, zoom: cy.zoom(), pan: cy.pan() }));
  }, 250);
}

// spread the nodes so they use the pane at normal zoom (1), with the same spacing in both directions.
// Only positions change: the zoom stays at 1. If the graph is too big for the pane it is packed to fit instead.
function spreadToFit(cy) {
  const nodes = cy.nodes();
  if (!nodes.length) return;
  const w = cy.width(), h = cy.height(), pad = 40;
  const bb = nodes.boundingBox({ includeLabels: false });
  const bw = Math.max(bb.w, 1), bh = Math.max(bb.h, 1);
  const s = Math.min((w - 2 * pad) / bw, (h - 2 * pad) / bh, 3);
  const cx = (bb.x1 + bb.x2) / 2, cy0 = (bb.y1 + bb.y2) / 2;
  cy.zoom(1); cy.pan({ x: 0, y: 0 });
  nodes.positions((n) => {
    const p = n.position();
    return { x: (p.x - cx) * s + w / 2, y: (p.y - cy0) * s + h / 2 };
  });
}

// move nodes apart until their dots and labels no longer overlap (boxes estimated from the label text)
function untangle(cy) {
  const z = cy.zoom() || 1, nodes = cy.nodes().toArray();
  const box = (n) => {
    const p = n.position(), text = labelOf(n), w = Math.min(text.length * 7, 180);
    const lines = Math.max(1, Math.ceil((text.length * 7) / 180));
    const half = Math.max(8, w / 2) / z;
    return { x1: p.x - half, x2: p.x + half, y1: p.y - 8 / z, y2: p.y + (13 + lines * 16) / z };
  };
  for (let pass = 0; pass < 200; pass++) {
    let moved = false;
    for (let i = 0; i < nodes.length; i++) {
      for (let j = i + 1; j < nodes.length; j++) {
        const a = nodes[i], b = nodes[j], A = box(a), B = box(b);
        const ox = Math.min(A.x2, B.x2) - Math.max(A.x1, B.x1), oy = Math.min(A.y2, B.y2) - Math.max(A.y1, B.y1);
        if (ox <= 0 || oy <= 0) continue;
        const pa = a.position(), pb = b.position(), gap = 4 / z;
        if (ox < oy) {
          const s = pa.x <= pb.x ? 1 : -1, d = ox / 2 + gap;
          a.position({ x: pa.x - s * d, y: pa.y }); b.position({ x: pb.x + s * d, y: pb.y });
        } else {
          const s = pa.y <= pb.y ? 1 : -1, d = oy / 2 + gap;
          a.position({ x: pa.x, y: pa.y - s * d }); b.position({ x: pb.x, y: pb.y + s * d });
        }
        moved = true;
      }
    }
    if (!moved) break;
  }
}

// the focus button and the drawing's attribute follow the state, and the pane's cached HTML is brought up to date,
// so changing focus does not redraw the drawing (its layout stays where it is)
function focusButtonInPlace() {
  const btn = document.querySelector("[data-focus]");
  if (btn) btn.classList.remove("on"); // refocus is a plain button now
  const g = $("graph");
  if (g) g.dataset.modeFocus = String(state.focus);
  $("pane")._html = paneHTML();
}

// the drawing's colours come from the page's theme variables; a theme switch re-applies them
const cssVar = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
// the graph settings: the value kept in state.set maps to a size, colour or fade here
const SETTINGS = [
  { key: "nodeSize", label: "node size", options: [["small", "small"], ["medium", "medium"], ["large", "large"]] },
  { key: "nodeColor", label: "node colour", options: [["accent", "accent"], ["orange", "orange"], ["green", "green"], ["red", "red"]] },
  { key: "labelSize", label: "label size", options: [["small", "small"], ["medium", "medium"], ["large", "large"]] },
  { key: "labelFade", label: "label fade", options: [["always", "always"], ["zoomed", "zoomed out"], ["far", "far out"]] },
];
const NODE_PX = { small: 10, medium: 16, large: 22 };
const LABEL_PX = { small: 9, medium: 10, large: 12 };
const FADE_PX = { always: 0, zoomed: 8, far: 12 }; // a label hides when its drawn size is below this
const NODE_COLOUR = { accent: "--accent", orange: "--orange", green: "--green", red: "--red" };

function graphStyle() {
  const s = state.set;
  return [
    // no grey disc where the pointer is pressed on the empty canvas
    { selector: "core", style: { "active-bg-opacity": 0, "selection-box-opacity": 0 } },
    { selector: "node", style: {
      "label": labelOf, "text-wrap": "wrap", "text-max-width": 150, "font-size": LABEL_PX[s.labelSize],
      "min-zoomed-font-size": FADE_PX[s.labelFade],
      "text-valign": "bottom", "text-margin-y": 5, "color": cssVar("--soft"), "text-opacity": 0.8,
      "background-color": cssVar(NODE_COLOUR[s.nodeColor]), "width": NODE_PX[s.nodeSize], "height": NODE_PX[s.nodeSize], "opacity": "mapData(support, 0, 1, 0.3, 1)",
      "overlay-opacity": 0, "active-bg-opacity": 0 } },
    { selector: ".dim", style: { "opacity": 0.12 } },
    { selector: ".ghost", style: { "background-opacity": 0, "border-width": 1.5, "border-style": "dashed", "border-color": cssVar("--red"), "color": cssVar("--red"), "text-opacity": 1 } },
    { selector: "edge", style: {
      "label": labelOf, "text-wrap": "wrap", "font-size": LABEL_PX[s.labelSize] - 1, "min-zoomed-font-size": FADE_PX[s.labelFade], "color": cssVar("--soft"), "text-opacity": 0.8,
      "text-rotation": state.rotateLabels ? "autorotate" : 0,
      "text-background-color": cssVar("--card"), "text-background-opacity": 1, "text-background-padding": 2,
      "width": 1.5, "line-color": cssVar("--edge"), "target-arrow-color": cssVar("--edge"),
      "target-arrow-shape": "triangle", "curve-style": "bezier", "opacity": "mapData(support, 0, 1, 0.3, 1)",
      "overlay-opacity": 0, "active-bg-opacity": 0 } },
    // the selected item and the ghosts come after the general rules, so their colours win over the edge defaults
    { selector: ".picked", style: { "background-color": cssVar("--orange"), "line-color": cssVar("--orange"), "target-arrow-color": cssVar("--orange") } },
    { selector: "edge.picked", style: { "width": 2.5 } },
    { selector: "edge.ghost", style: { "line-style": "dashed", "line-color": cssVar("--red"), "target-arrow-color": cssVar("--red") } },
  ];
}

// the item in the header pane: a single tap selects it (orange), a double tap zooms to it and its neighbours
// while the settings rail is open the drawing shows a sample: the node with the most edges and its direct edges
function sampleOf(g) {
  const count = new Map();
  for (const e of g.edges) {
    count.set(e.source, (count.get(e.source) || 0) + 1);
    count.set(e.target, (count.get(e.target) || 0) + 1);
  }
  let hub = null, best = -1;
  for (const n of g.nodes) { const c = count.get(n.id) || 0; if (c > best) { best = c; hub = n.id; } }
  if (hub === null) return g;
  const edges = g.edges.filter((e) => e.source === hub || e.target === hub);
  const keep = new Set([hub, ...edges.flatMap((e) => [e.source, e.target])]);
  return { ...g, nodes: g.nodes.filter((n) => keep.has(n.id)), edges };
}

function drawGraph(g) {
  if (state.rail) g = sampleOf(g);
  if (!window.cytoscape) { $("graph").innerHTML = `<div class="nothing">The drawing library didn't load (no internet?). Switch to json to see the graph.</div>`; return; }
  const ids = new Set(g.nodes.map((n) => n.id));
  // an edge that points at something that is not a node: that id is drawn as a dashed ghost, so the edge shows
  const missing = [...new Set(g.edges.flatMap((e) => [e.source, e.target]).filter((id) => !ids.has(id)))];
  // every node starts on a circle, in the order the graph lists them, so a fresh layout comes out the same each time
  const all = [...g.nodes.map((n) => n.id), ...missing];
  const start = new Map(all.map((id, i) => {
    const r = 60 + 22 * all.length, a = (2 * Math.PI * i) / all.length;
    return [id, { x: r * Math.cos(a), y: r * Math.sin(a) }];
  }));
  const elements = [
    ...g.nodes.map((n) => ({ position: start.get(n.id), data: { id: "node:" + n.id, label: shortLabel(n.label ?? n.id), idText: n.id, full: caption(n, []), support: supportOf(n) } })),
    ...missing.map((id) => ({ position: start.get(id), data: { id: "node:" + id, label: shortLabel(id), idText: id, full: "not a node in this graph", support: 1 }, classes: "ghost" })),
    ...g.edges.map((e) => ({
      data: { id: "edge:" + e.id, source: "node:" + e.source, target: "node:" + e.target, label: shortLabel(e.label), idText: e.id, full: e.label || "(no predicate)", support: supportOf(e) },
      classes: ids.has(e.source) && ids.has(e.target) ? "" : "ghost",
    })),
  ];
  // where the nodes were last left; a new or changed graph is laid out fresh
  const saved = savedLayout();
  const placed = saved && [...g.nodes.map((n) => n.id), ...missing].every((id) => saved.nodes && saved.nodes[id]);
  const layout = placed
    ? { name: "preset", positions: (n) => saved.nodes[n.id().slice(5)], fit: false }
    : { name: "cose", animate: false, fit: false, padding: 40, randomize: false, gravity: 0.2,
        nodeRepulsion: () => 250000, idealEdgeLength: () => 80, nodeOverlap: 40 };

  const tip = document.createElement("div");
  tip.className = "gtip"; tip.hidden = true;
  $("graph").appendChild(tip);
  const cy = cytoscape({
    container: $("graph"), elements, wheelSensitivity: 0.3, maxZoom: 1.3, layout,
    style: graphStyle(),
  });
  $("graph")._cy = cy; // for the browser checks: the drawing's instance
  if (placed && saved.zoom) { cy.zoom(saved.zoom); cy.pan(saved.pan); }
  else if (!placed) { spreadToFit(cy); untangle(cy); cy.fit(undefined, 24); saveLayout(cy); } // a fresh layout is done by now (no animation), so keep it, fitted to the view
  else cy.fit(undefined, 40);

  // the item last tapped is orange; the focus dimming follows the item chosen when focus was switched on
  const itemOf = (sel) => (sel ? (sel.kind === "node" ? cy.getElementById("node:" + sel.id) : cy.getElementById("edge:" + sel.id)) : null);
  const markPicked = () => {
    cy.elements().removeClass("picked");
    const el = itemOf(state.sel);
    if (el && el.length) el.addClass("picked");
  };
  // a problem picked in the rail: its ghost and the edges into it stay lit, with their other ends; the rest fade
  const focusOn = () => {
    cy.elements().removeClass("dim");
    const ghost = state.problem ? cy.getElementById("node:" + state.problem) : null;
    if (ghost && ghost.length) {
      const edges = ghost.connectedEdges();
      cy.elements().not(ghost.union(edges).union(edges.connectedNodes())).addClass("dim");
      return;
    }
    const el = itemOf(state.focus ? state.focusAnchor : null);
    if (!el || !el.length) return;
    const near = el.isNode() ? el.closedNeighborhood() : el.union(el.connectedNodes());
    cy.elements().not(near).addClass("dim");
  };
  markPicked();
  focusOn();
  $("graph")._applyFocus = () => { focusOn(); };
  const near = (el) => (el.isNode() ? el.closedNeighborhood() : el.union(el.connectedNodes()));

  // a single tap is information only: the header shows the item and it turns orange.
  // The drawing's shape, position and focus stay as they are.
  cy.on("tap", (e) => {
    const t = e.target;
    closeMenu();
    if (t === cy || Date.now() - movedAt < 400) return; // a drag is not a tap
    // while neighbours are highlighted, a faded node (not a neighbour of the anchor) takes the focus
    if (t.isNode() && state.focus) {
      const anchor = state.focusAnchor ? cy.getElementById("node:" + state.focusAnchor.id) : null;
      if (!anchor || !anchor.length || !anchor.closedNeighborhood("node").contains(t)) state.focusAnchor = { kind: "node", id: t.id().slice(5) };
      focusOn();
    }
    state.sel = { kind: t.isNode() ? "node" : "edge", id: t.id().slice(5) };
    markPicked();
    renderAll();
  });

  // right-click on a node: a small menu with Show neighbours (the same gathering, or highlighting if none is on)
  let menuEl = null, menuOff = null;
  function closeMenu() {
    if (menuEl) menuEl.remove();
    if (menuOff) document.removeEventListener("pointerdown", menuOff, true);
    menuEl = null; menuOff = null;
  }
  cy.on("cxttap", "node", (e) => {
    closeMenu();
    const node = e.target;
    menuEl = document.createElement("div");
    menuEl.className = "gmenu";
    // while neighbours are highlighted, the menu only offers Unfocus
    menuEl.innerHTML = state.focus ? `<button data-unfocus>Unfocus</button>` : `<button data-show-neighbours>Show neighbours</button>`;
    menuEl.style.left = e.renderedPosition.x + 8 + "px";
    menuEl.style.top = e.renderedPosition.y + 8 + "px";
    // the drawing must not see presses on the menu (its tap would close the menu before the click lands)
    ["pointerdown", "mousedown", "mouseup", "touchstart", "touchend"].forEach((k) => menuEl.addEventListener(k, (ev) => ev.stopPropagation()));
    menuEl.addEventListener("click", (ev) => {
      ev.stopPropagation();
      const unfocus = ev.target.closest("[data-unfocus]");
      closeMenu();
      if (unfocus) { // back to the normal view: nothing faded, nothing moved
        remember("focus", "no"); state.focus = false; state.focusAnchor = null;
        focusOn(); focusButtonInPlace(); renderAll();
        return;
      }
      // the node turns orange and the others fade; the drawing itself is not redrawn
      if (!state.focus) { remember("focus", "yes"); state.focus = true; }
      state.focusAnchor = { kind: "node", id: node.id().slice(5) };
      state.sel = { kind: "node", id: node.id().slice(5) };
      markPicked();
      focusOn();
      focusButtonInPlace();
      renderAll();
    });
    menuOff = (ev) => { if (menuEl && !menuEl.contains(ev.target)) closeMenu(); };
    document.addEventListener("pointerdown", menuOff, true);
    $("graph").appendChild(menuEl);
  });
  cy.on("cxttap", (e) => { if (e.target === cy) closeMenu(); });
  // a double tap zooms to the item and what it touches
  cy.on("dbltap", "node, edge", (e) => { cy.animate({ fit: { eles: near(e.target), padding: 60 }, duration: 200 }); saveLayout(cy); });

  // ctrl (or cmd) + drag on a node moves its neighbours with it
  // cytoscape uses ctrl to select many, so a ctrl-press on a node is followed here: the node and its
  // neighbours move by the pointer's movement
  let anchor = null, movedAt = 0;
  cy.on("grab", "node", (e) => {
    const oe = e.originalEvent || {};
    anchor = null;
    if (!(oe.ctrlKey || oe.metaKey)) return;
    const n = e.target;
    anchor = { node: n, start: null, pos: { ...n.position() },
      // direct targets only, and not those that also point to another node (a link back to the selected node is fine)
      others: n.outgoers("node").toArray()
        .filter((m) => m.outgoers("node").toArray().every((x) => x.id() === n.id()))
        .map((m) => [m, { ...m.position() }]) };
  });
  cy.on("mousemove", (e) => {
    if (!anchor) return;
    if (!anchor.start) { anchor.start = { ...e.renderedPosition }; return; } // where the pointer was when the drag began
    movedAt = Date.now();
    const z = cy.zoom(), dx = (e.renderedPosition.x - anchor.start.x) / z, dy = (e.renderedPosition.y - anchor.start.y) / z;
    anchor.node.position({ x: anchor.pos.x + dx, y: anchor.pos.y + dy });
    anchor.others.forEach(([m, p]) => m.position({ x: p.x + dx, y: p.y + dy }));
  });
  cy.on("mouseup", () => { pressing = false; if (anchor) { anchor = null; saveLayout(cy); } });
  cy.on("dragfree", "node", () => saveLayout(cy));
  cy.on("zoom pan", () => saveLayout(cy));

  // a small, see-through note above the item under the pointer. It waits a moment before it shows.
  // tooltips are for hovering only: while the pointer is pressed (click or drag) none shows
  let tipTimer = null, pressing = false;
  cy.on("tapstart", () => { pressing = true; clearTimeout(tipTimer); tip.hidden = true; });
  cy.on("tapend", () => { pressing = false; });
  cy.on("mouseover", "node, edge", (e) => {
    if (pressing) return;
    const p = e.renderedPosition;
    const text = e.target.data("full");
    clearTimeout(tipTimer);
    tipTimer = setTimeout(() => {
      if (pressing) return;
      tip.textContent = text;
      tip.style.left = p.x + "px"; tip.style.top = (p.y - 12) + "px";
      tip.hidden = false;
    }, 700);
  });
  cy.on("mouseout", "node, edge", () => { clearTimeout(tipTimer); tip.hidden = true; });
}

/* sets mode: a set of files, run several times, with progress per file */


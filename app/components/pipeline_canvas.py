"""Isolated interactive pan/zoom/synchronized pipeline canvas component."""

from __future__ import annotations

from typing import Any

import streamlit as st

from pipeforge.design_tokens import BRAND, STATUS_TOKENS
from pipeforge.models import EventStatus, PipelineScenario
from pipeforge.renderer.incident_board import _topology_positions

_CANVAS_HTML = """
<div class="pf-shell">
  <div class="pf-toolbar">
    <div class="pf-toolbar-group">
      <span class="pf-toolbar-title">Interactive Pipeline Canvas</span>
      <span class="pf-toolbar-hint" id="pf-hint">
        Drag to pan · Scroll to zoom · Click node to inspect
      </span>
    </div>
    <div class="pf-toolbar-group">
      <button type="button" class="pf-btn" id="pf-zoom-out" title="Zoom out">−</button>
      <span class="pf-zoom-readout" id="pf-zoom-pct">100%</span>
      <button type="button" class="pf-btn" id="pf-zoom-in" title="Zoom in">+</button>
      <button type="button" class="pf-btn" id="pf-fit">Fit</button>
      <button type="button" class="pf-btn" id="pf-isolate">Highlight Lineage</button>
    </div>
  </div>
  <div class="pf-viewport" id="pf-viewport">
    <svg class="pf-svg" id="pf-svg" viewBox="0 0 1120 420" preserveAspectRatio="xMidYMid meet">
      <defs>
        <pattern id="pfGrid" width="24" height="24" patternUnits="userSpaceOnUse">
          <circle cx="2" cy="2" r="1" fill="#B4C5D8" opacity="0.55"></circle>
        </pattern>
        <marker id="pfArrowMuted" viewBox="0 0 10 10" refX="8" refY="5"
                markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#7B8FA4"></path>
        </marker>
        <marker id="pfArrowAlert" viewBox="0 0 10 10" refX="8" refY="5"
                markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#C44755"></path>
        </marker>
        <marker id="pfArrowTeal" viewBox="0 0 10 10" refX="8" refY="5"
                markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#19A7A1"></path>
        </marker>
      </defs>
      <rect width="100%" height="100%" fill="url(#pfGrid)"></rect>
      <g id="pf-stage"></g>
    </svg>
  </div>
  <div class="pf-legend" id="pf-legend"></div>
</div>
"""

_CANVAS_CSS = f"""
:host {{
  display: block;
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}}
.pf-shell {{
  background: {BRAND["surface"]};
  border: 1px solid {BRAND["line"]};
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 2px 8px rgba(16, 29, 50, 0.05);
}}
.pf-toolbar {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  padding: 10px 14px;
  background: {BRAND["navy"]};
  color: #FFFFFF;
  border-bottom: 1px solid {BRAND["dark_panel"]};
}}
.pf-toolbar-group {{
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}}
.pf-toolbar-title {{
  font-weight: 700;
  font-size: 0.88rem;
  letter-spacing: -0.01em;
}}
.pf-toolbar-hint {{
  font-size: 0.76rem;
  color: #B6C6D8;
}}
.pf-btn {{
  background: {BRAND["dark_panel"]};
  color: #E9EFF6;
  border: 1px solid #2F4666;
  border-radius: 7px;
  padding: 4px 10px;
  font-size: 0.78rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 120ms ease, border-color 120ms ease;
}}
.pf-btn:hover {{
  background: #233B5B;
  border-color: {BRAND["teal"]};
}}
.pf-btn.active {{
  background: {BRAND["teal"]};
  border-color: {BRAND["teal"]};
  color: #FFFFFF;
}}
.pf-zoom-readout {{
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 0.76rem;
  color: #CFE0F0;
  min-width: 42px;
  text-align: center;
}}
.pf-viewport {{
  position: relative;
  width: 100%;
  height: 390px;
  background: {BRAND["surface_subtle"]};
  overflow: hidden;
  cursor: grab;
  user-select: none;
}}
.pf-viewport.panning {{
  cursor: grabbing;
}}
.pf-svg {{
  width: 100%;
  height: 100%;
  display: block;
}}
.pf-node {{
  cursor: pointer;
  transition: opacity 150ms ease;
}}
.pf-node:hover .pf-card-bg {{
  filter: drop-shadow(0 4px 10px rgba(16, 29, 50, 0.14));
}}
.pf-legend {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 10px;
  padding: 9px 14px;
  background: {BRAND["surface"]};
  border-top: 1px solid {BRAND["line"]};
  font-size: 0.78rem;
  color: {BRAND["muted"]};
}}
.pf-legend-items {{
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
}}
.pf-legend-pill {{
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-weight: 600;
}}
.pf-legend-dot {{
  width: 8px;
  height: 8px;
  border-radius: 50%;
  display: inline-block;
}}
"""

_CANVAS_JS = """
export default function(component) {
  const { data, setTriggerValue, parentElement } = component;
  if (!data || !data.nodes) return;

  const viewport = parentElement.getElementById("pf-viewport");
  const svg = parentElement.getElementById("pf-svg");
  const stage = parentElement.getElementById("pf-stage");
  const zoomPct = parentElement.getElementById("pf-zoom-pct");
  const btnIn = parentElement.getElementById("pf-zoom-in");
  const btnOut = parentElement.getElementById("pf-zoom-out");
  const btnFit = parentElement.getElementById("pf-fit");
  const btnIsolate = parentElement.getElementById("pf-isolate");
  const legendEl = parentElement.getElementById("pf-legend");

  const SVG_NS = "http://www.w3.org/2000/svg";
  const W = 1120;
  const H = 390;
  const CARD_W = 224;
  const CARD_H = 104;

  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);

  let scale = 1;
  let tx = 0;
  let ty = 0;
  let panning = false;
  let startX = 0;
  let startY = 0;
  let isolateLineage = false;
  let selectedId = data.selected_node || data.root_cause_node_id;

  function applyTransform() {
    const t = `translate(${tx.toFixed(1)}, ${ty.toFixed(1)}) scale(${scale.toFixed(3)})`;
    stage.setAttribute("transform", t);
    zoomPct.textContent = `${Math.round(scale * 100)}%`;
  }

  function resetView() {
    scale = 1;
    tx = 0;
    ty = 0;
    applyTransform();
  }

  function el(tag, attrs = {}, text = null) {
    const node = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) {
      node.setAttribute(k, String(v));
    }
    if (text !== null) node.textContent = text;
    return node;
  }

  function computeLineageSet(nodeId) {
    const set = new Set([nodeId]);
    const up = data.upstream_map[nodeId] || [];
    const down = data.downstream_map[nodeId] || [];
    up.forEach((id) => set.add(id));
    down.forEach((id) => set.add(id));
    return set;
  }

  function renderGraph() {
    while (stage.firstChild) stage.removeChild(stage.firstChild);
    const lineage = computeLineageSet(selectedId);

    const posMap = {};
    data.nodes.forEach((n) => {
      const px = 40 + n.nx * (W - 80 - CARD_W) + CARD_W / 2;
      const py = 36 + (1 - n.ny) * (H - 72 - CARD_H) + CARD_H / 2;
      posMap[n.node_id] = { cx: px, cy: py };
    });

    // Draw edges
    data.edges.forEach((e) => {
      const p1 = posMap[e.source];
      const p2 = posMap[e.target];
      if (!p1 || !p2) return;
      const sx = p1.cx + CARD_W / 2 + 2;
      const sy = p1.cy;
      const ex = p2.cx - CARD_W / 2 - 8;
      const ey = p2.cy;
      const mx = (sx + ex) / 2;
      const d = (
        `M ${sx.toFixed(1)} ${sy.toFixed(1)} `
        + `C ${mx.toFixed(1)} ${sy.toFixed(1)}, `
        + `${mx.toFixed(1)} ${ey.toFixed(1)}, `
        + `${ex.toFixed(1)} ${ey.toFixed(1)}`
      );

      const inLineage = lineage.has(e.source) && lineage.has(e.target);
      const isAffected = e.affected;
      let stroke = "#7B8FA4";
      let marker = "url(#pfArrowMuted)";
      let sw = 1.8;
      if (isolateLineage && inLineage) {
        stroke = "#19A7A1";
        marker = "url(#pfArrowTeal)";
        sw = 2.6;
      } else if (isAffected) {
        stroke = "#C44755";
        marker = "url(#pfArrowAlert)";
        sw = 2.2;
      }
      const opacity = isolateLineage && !inLineage ? 0.22 : 0.95;

      stage.appendChild(el("path", {
        d,
        fill: "none",
        stroke,
        "stroke-width": sw,
        "marker-end": marker,
        opacity,
      }));
    });

    // Draw nodes
    data.nodes.forEach((n) => {
      const { cx, cy } = posMap[n.node_id];
      const x = cx - CARD_W / 2;
      const y = cy - CARD_H / 2;
      const isSelected = n.node_id === selectedId;
      const isRoot = n.node_id === data.root_cause_node_id;
      const inLineage = lineage.has(n.node_id);

      let nodeOpacity = 1;
      if (isolateLineage && !inLineage) {
        nodeOpacity = 0.28;
      } else if (!n.affected && !isSelected) {
        nodeOpacity = 0.78;
      }

      const g = el("g", { class: "pf-node", opacity: nodeOpacity });

      if (isRoot) {
        g.appendChild(el("rect", {
          x: x - 5,
          y: y - 5,
          width: CARD_W + 10,
          height: CARD_H + 10,
          rx: 13,
          fill: "none",
          stroke: "#C44755",
          "stroke-width": 1.8,
          "stroke-dasharray": "5 3",
        }));
      }

      const strokeCol = isSelected ? "#19A7A1" : (isRoot ? "#C44755" : n.status_border);
      const strokeW = isSelected ? 2.8 : (isRoot ? 2.1 : 1.5);

      g.appendChild(el("rect", {
        class: "pf-card-bg",
        x,
        y,
        width: CARD_W,
        height: CARD_H,
        rx: 10,
        fill: "#FFFFFF",
        stroke: strokeCol,
        "stroke-width": strokeW,
      }));

      g.appendChild(el("rect", {
        x,
        y,
        width: 5,
        height: CARD_H,
        rx: 2.5,
        fill: n.status_accent,
      }));

      const metaLabel = `${n.node_type.toUpperCase()} · ${n.system}`;
      g.appendChild(el("text", {
        x: x + 14,
        y: y + 21,
        "font-size": 10,
        "font-weight": 700,
        fill: "#5A6E85",
      }, metaLabel.length > 27 ? metaLabel.slice(0, 25) + "…" : metaLabel));

      const titleLabel = n.name.length > 21 ? n.name.slice(0, 19) + "…" : n.name;
      g.appendChild(el("text", {
        x: x + 14,
        y: y + 45,
        "font-size": 14,
        "font-weight": 700,
        fill: "#101D32",
      }, titleLabel));

      g.appendChild(el("text", {
        x: x + 14,
        y: y + 64,
        "font-size": 11,
        "font-family": "ui-monospace, SFMono-Regular, Menlo, monospace",
        fill: "#2E4057",
      }, n.node_id));

      // Status pill
      g.appendChild(el("rect", {
        x: x + 14,
        y: y + CARD_H - 27,
        width: 74,
        height: 18,
        rx: 9,
        fill: n.status_bg,
        stroke: n.status_border,
        "stroke-width": 1,
      }));
      g.appendChild(el("text", {
        x: x + 51,
        y: y + CARD_H - 14.5,
        "text-anchor": "middle",
        "font-size": 9.8,
        "font-weight": 700,
        fill: n.status_fg,
      }, n.status_label));

      if (n.signal_count > 0) {
        g.appendChild(el("text", {
          x: x + CARD_W - 12,
          y: y + CARD_H - 14.5,
          "text-anchor": "end",
          "font-size": 10,
          "font-weight": 700,
          fill: "#A62B3A",
        }, `${n.signal_count} signal${n.signal_count > 1 ? "s" : ""}`));
      }

      if (isRoot) {
        g.appendChild(el("rect", {
          x: x + CARD_W - 86,
          y: y - 9,
          width: 78,
          height: 18,
          rx: 9,
          fill: "#C44755",
        }));
        g.appendChild(el("text", {
          x: x + CARD_W - 47,
          y: y + 3,
          "text-anchor": "middle",
          "font-size": 9.2,
          "font-weight": 700,
          fill: "#FFFFFF",
        }, "ROOT CAUSE"));
      }

      g.addEventListener("click", (evt) => {
        evt.stopPropagation();
        selectedId = n.node_id;
        renderGraph();
        setTriggerValue("selected_node", n.node_id);
      });

      stage.appendChild(g);
    });
  }

  // Render footer legend cleanly using safe DOM APIs
  while (legendEl.firstChild) legendEl.removeChild(legendEl.firstChild);
  const itemsWrap = document.createElement("div");
  itemsWrap.className = "pf-legend-items";
  data.legend.forEach((item) => {
    const pill = document.createElement("span");
    pill.className = "pf-legend-pill";
    pill.style.color = item.fg;
    const dot = document.createElement("span");
    dot.className = "pf-legend-dot";
    dot.style.background = item.accent;
    pill.appendChild(dot);
    pill.appendChild(document.createTextNode(item.label));
    itemsWrap.appendChild(pill);
  });
  const note = document.createElement("span");
  note.textContent = `Selected: ${selectedId} · Unaffected nodes appear dimmed`;
  legendEl.appendChild(itemsWrap);
  legendEl.appendChild(note);

  // Pan & Zoom handlers
  const onMouseDown = (evt) => {
    if (evt.target.closest && evt.target.closest(".pf-node")) return;
    panning = true;
    startX = evt.clientX - tx;
    startY = evt.clientY - ty;
    viewport.classList.add("panning");
  };
  const onMouseMove = (evt) => {
    if (!panning) return;
    tx = evt.clientX - startX;
    ty = evt.clientY - startY;
    applyTransform();
  };
  const onMouseUp = () => {
    panning = false;
    viewport.classList.remove("panning");
  };
  const onWheel = (evt) => {
    evt.preventDefault();
    const factor = evt.deltaY < 0 ? 1.1 : 0.91;
    scale = Math.min(2.2, Math.max(0.55, scale * factor));
    applyTransform();
  };

  viewport.addEventListener("mousedown", onMouseDown);
  window.addEventListener("mousemove", onMouseMove);
  window.addEventListener("mouseup", onMouseUp);
  viewport.addEventListener("wheel", onWheel, { passive: false });

  btnIn.onclick = () => {
    scale = Math.min(2.2, scale * 1.15);
    applyTransform();
  };
  btnOut.onclick = () => {
    scale = Math.max(0.55, scale * 0.87);
    applyTransform();
  };
  btnFit.onclick = resetView;
  btnIsolate.onclick = () => {
    isolateLineage = !isolateLineage;
    btnIsolate.classList.toggle("active", isolateLineage);
    renderGraph();
  };

  renderGraph();
  applyTransform();

  return () => {
    viewport.removeEventListener("mousedown", onMouseDown);
    window.removeEventListener("mousemove", onMouseMove);
    window.removeEventListener("mouseup", onMouseUp);
    viewport.removeEventListener("wheel", onWheel);
  };
}
"""

_CANVAS_COMPONENT = st.components.v2.component(
    "pipeforge_interactive_topology",
    html=_CANVAS_HTML,
    css=_CANVAS_CSS,
    js=_CANVAS_JS,
    isolate_styles=True,
)


def _walk_graph(graph, node_id: str, *, reverse: bool) -> list[str]:
    adjacent = graph.predecessors if reverse else graph.successors
    found: set[str] = set()
    stack = list(adjacent(node_id))
    while stack:
        current = stack.pop()
        if current not in found:
            found.add(current)
            stack.extend(adjacent(current))
    return sorted(found)


def render_interactive_pipeline_canvas(
    scenario: PipelineScenario,
    affected_ids: set[str],
    selected_node_id: str,
    *,
    key: str,
    status_overrides: dict[str, EventStatus] | None = None,
) -> str | None:
    """Mount the pan/zoom/clickable topology canvas and return clicked node ID if changed."""
    raw_positions = _topology_positions(scenario)
    xs = [pos[0] for pos in raw_positions.values()]
    ys = [pos[1] for pos in raw_positions.values()]
    min_x, max_x = min(xs, default=0.0), max(xs, default=1.0)
    min_y, max_y = min(ys, default=0.0), max(ys, default=1.0)
    span_x = max(max_x - min_x, 0.01)
    span_y = max(max_y - min_y, 0.01)

    events = {ev.node_id: ev for ev in scenario.execution_events}
    graph = scenario.dependency_graph()
    sig_counts: dict[str, int] = {}
    for sig in scenario.data_quality_signals:
        abnormal = (
            sig.expected_min is not None and sig.observed_value < sig.expected_min
        ) or (
            sig.expected_max is not None and sig.observed_value > sig.expected_max
        )
        if abnormal:
            sig_counts[sig.node_id] = sig_counts.get(sig.node_id, 0) + 1

    nodes_payload: list[dict[str, Any]] = []
    upstream_map: dict[str, list[str]] = {}
    downstream_map: dict[str, list[str]] = {}
    for node in scenario.nodes:
        rx, ry = raw_positions[node.node_id]
        nx_coord = 0.5 if max_x == min_x else (rx - min_x) / span_x
        ny_coord = 0.5 if max_y == min_y else (ry - min_y) / span_y
        ev = events.get(node.node_id)
        if status_overrides and node.node_id in status_overrides:
            status = status_overrides[node.node_id]
        else:
            status = ev.status if ev else EventStatus.RUNNING
        tok = STATUS_TOKENS[status]
        nodes_payload.append(
            {
                "node_id": node.node_id,
                "name": node.name,
                "node_type": node.node_type.value,
                "system": node.system,
                "affected": node.node_id in affected_ids,
                "signal_count": sig_counts.get(node.node_id, 0),
                "nx": nx_coord,
                "ny": ny_coord,
                "status_label": tok["label"],
                "status_fg": tok["fg"],
                "status_bg": tok["bg"],
                "status_border": tok["border"],
                "status_accent": tok["accent"],
            }
        )
        upstream_map[node.node_id] = _walk_graph(graph, node.node_id, reverse=True)
        downstream_map[node.node_id] = _walk_graph(graph, node.node_id, reverse=False)

    edges_payload = [
        {
            "source": edge.source_node_id,
            "target": edge.target_node_id,
            "affected": edge.source_node_id in affected_ids
            and edge.target_node_id in affected_ids,
        }
        for edge in scenario.edges
    ]
    legend_payload = [
        {
            "label": tok["label"],
            "fg": tok["fg"],
            "accent": tok["accent"],
        }
        for tok in STATUS_TOKENS.values()
    ]

    result = _CANVAS_COMPONENT(
        data={
            "nodes": nodes_payload,
            "edges": edges_payload,
            "selected_node": selected_node_id,
            "root_cause_node_id": scenario.fault.target_node_id,
            "upstream_map": upstream_map,
            "downstream_map": downstream_map,
            "legend": legend_payload,
        },
        key=key,
        on_selected_node_change=lambda: None,
    )
    return getattr(result, "selected_node", None)

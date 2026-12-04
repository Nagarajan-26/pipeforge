"""Deterministic, topology-aware incident-board renderer."""

from __future__ import annotations

from collections import defaultdict, deque
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

from pipeforge.design_tokens import BRAND, SEVERITY_TOKENS, STATUS_TOKENS
from pipeforge.models import (
    DependencyPolicy,
    EventStatus,
    PipelineScenario,
    TopologyType,
)


def _node_depths(scenario: PipelineScenario) -> dict[str, int]:
    graph = scenario.dependency_graph()
    indegree = dict(graph.in_degree())
    queue = deque(sorted(node for node, degree in indegree.items() if degree == 0))
    depth = {node_id: 0 for node_id in queue}
    while queue:
        current = queue.popleft()
        for target in sorted(graph.successors(current)):
            depth[target] = max(depth.get(target, 0), depth[current] + 1)
            indegree[target] -= 1
            if indegree[target] == 0:
                queue.append(target)
    return depth


def _layout_linear(scenario: PipelineScenario) -> dict[str, tuple[float, float]]:
    """Even single-row horizontal flow for linear pipelines."""
    depth = _node_depths(scenario)
    ordered = sorted(scenario.nodes, key=lambda n: (depth.get(n.node_id, 0), n.node_id))
    count = len(ordered)
    positions: dict[str, tuple[float, float]] = {}
    for index, node in enumerate(ordered):
        x = 0.5 if count == 1 else 0.13 + 0.74 * index / (count - 1)
        positions[node.node_id] = (x, 0.47)
    return positions


def _layout_branching(scenario: PipelineScenario) -> dict[str, tuple[float, float]]:
    """Dedicated trunk-to-fork layout separating downstream branches cleanly."""
    depth = _node_depths(scenario)
    layers: dict[int, list[str]] = defaultdict(list)
    for node in scenario.nodes:
        layers[depth.get(node.node_id, 0)].append(node.node_id)

    max_depth = max(layers, default=0)
    positions: dict[str, tuple[float, float]] = {}
    for layer, node_ids in layers.items():
        ordered = sorted(node_ids)
        x = 0.13 if max_depth == 0 else 0.13 + 0.74 * layer / max_depth
        count = len(ordered)
        if count == 1:
            positions[ordered[0]] = (x, 0.47)
        elif count == 2:
            positions[ordered[0]] = (x, 0.70)
            positions[ordered[1]] = (x, 0.24)
        else:
            for idx, node_id in enumerate(ordered):
                y = 0.74 - 0.50 * idx / (count - 1)
                positions[node_id] = (x, y)
    return positions


def _layout_convergence(scenario: PipelineScenario) -> dict[str, tuple[float, float]]:
    """Dedicated fan-in layout separating parallel sources before convergence."""
    depth = _node_depths(scenario)
    layers: dict[int, list[str]] = defaultdict(list)
    for node in scenario.nodes:
        layers[depth.get(node.node_id, 0)].append(node.node_id)

    max_depth = max(layers, default=0)
    positions: dict[str, tuple[float, float]] = {}
    for layer, node_ids in layers.items():
        ordered = sorted(node_ids)
        x = 0.13 if max_depth == 0 else 0.13 + 0.74 * layer / max_depth
        count = len(ordered)
        if count == 1:
            positions[ordered[0]] = (x, 0.47)
        elif count == 2:
            positions[ordered[0]] = (x, 0.69)
            positions[ordered[1]] = (x, 0.25)
        else:
            for idx, node_id in enumerate(ordered):
                y = 0.74 - 0.50 * idx / (count - 1)
                positions[node_id] = (x, y)
    return positions


def _layout_generic(scenario: PipelineScenario) -> dict[str, tuple[float, float]]:
    depth = _node_depths(scenario)
    layers: dict[int, list[str]] = defaultdict(list)
    for node in scenario.nodes:
        layers[depth.get(node.node_id, 0)].append(node.node_id)

    max_depth = max(layers, default=0)
    positions: dict[str, tuple[float, float]] = {}
    for layer, node_ids in layers.items():
        ordered = sorted(node_ids)
        count = len(ordered)
        x = 0.13 if max_depth == 0 else 0.13 + 0.74 * layer / max_depth
        for index, node_id in enumerate(ordered):
            y = 0.47 if count == 1 else 0.72 - 0.48 * index / (count - 1)
            positions[node_id] = (x, y)
    return positions


def _topology_positions(scenario: PipelineScenario) -> dict[str, tuple[float, float]]:
    """Select an explicit layout strategy based on scenario topology."""
    if scenario.topology == TopologyType.LINEAR:
        return _layout_linear(scenario)
    if scenario.topology == TopologyType.BRANCHING:
        return _layout_branching(scenario)
    if scenario.topology == TopologyType.MULTI_SOURCE_CONVERGENCE:
        return _layout_convergence(scenario)
    return _layout_generic(scenario)


def _panel(ax: plt.Axes, title: str, subtitle: str) -> None:
    ax.set_facecolor(BRAND["surface"])
    for spine in ax.spines.values():
        spine.set_color(BRAND["line_strong"])
        spine.set_linewidth(1.1)
    ax.text(
        0.0,
        1.065,
        title,
        transform=ax.transAxes,
        fontsize=11.2,
        fontweight="bold",
        color=BRAND["navy"],
        va="bottom",
    )
    ax.text(
        0.0,
        1.018,
        subtitle,
        transform=ax.transAxes,
        fontsize=8.6,
        color=BRAND["muted"],
        va="bottom",
    )
    ax.tick_params(left=False, bottom=False, labelleft=False, labelbottom=False)


def _box_edge_point(
    center: tuple[float, float],
    other: tuple[float, float],
    half_w: float,
    half_h: float,
    margin: float = 0.008,
) -> tuple[float, float]:
    """Return the point slightly outside a node box along the ray toward `other`."""
    dx = other[0] - center[0]
    dy = other[1] - center[1]
    if dx == 0 and dy == 0:
        return center
    tx = (half_w + margin) / abs(dx) if dx != 0 else float("inf")
    ty = (half_h + margin) / abs(dy) if dy != 0 else float("inf")
    t = min(tx, ty, 0.45)
    return (center[0] + dx * t, center[1] + dy * t)


def _draw_topology(
    ax: plt.Axes,
    scenario: PipelineScenario,
    positions: dict[str, tuple[float, float]],
) -> None:
    graph = scenario.dependency_graph()
    events = {event.node_id: event for event in scenario.execution_events}
    nodes = {node.node_id: node for node in scenario.nodes}

    layer_counts: dict[float, int] = defaultdict(int)
    for px, _ in positions.values():
        layer_counts[round(px, 3)] += 1
    num_layers = max(len(layer_counts), 1)
    max_per_layer = max(layer_counts.values(), default=1)

    node_width = min(0.205, max(0.17, 0.72 / num_layers))
    node_height = min(0.27, max(0.18, 0.60 / max_per_layer))
    half_w = node_width / 2 + 0.011
    half_h = node_height / 2 + 0.011

    affected = {scenario.fault.target_node_id}
    stack = [scenario.fault.target_node_id]
    while stack:
        cur = stack.pop()
        for nxt in graph.successors(cur):
            if nxt not in affected:
                affected.add(nxt)
                stack.append(nxt)

    for source, target in graph.edges:
        src_center = positions[source]
        dst_center = positions[target]
        start = _box_edge_point(src_center, dst_center, half_w, half_h)
        end = _box_edge_point(dst_center, src_center, half_w, half_h)
        is_affected_edge = source in affected and target in affected
        edge_color = STATUS_TOKENS[EventStatus.FAILED]["accent"] if is_affected_edge else "#7B8FA4"
        ax.add_patch(
            FancyArrowPatch(
                start,
                end,
                arrowstyle="-|>",
                mutation_scale=17,
                linewidth=2.2 if is_affected_edge else 1.8,
                color=edge_color,
                transform=ax.transAxes,
                zorder=2,
            )
        )

    for node_id, (x, y) in positions.items():
        node = nodes[node_id]
        event = events.get(node_id)
        status = event.status if event else EventStatus.RUNNING
        tok = STATUS_TOKENS[status]
        is_root = node_id == scenario.fault.target_node_id

        left_x = x - node_width / 2
        bot_y = y - node_height / 2

        if is_root:
            ax.add_patch(
                FancyBboxPatch(
                    (left_x - 0.008, bot_y - 0.011),
                    node_width + 0.016,
                    node_height + 0.022,
                    boxstyle="round,pad=0.010,rounding_size=0.028",
                    facecolor="none",
                    edgecolor=tok["accent"],
                    linewidth=1.8,
                    linestyle="--",
                    transform=ax.transAxes,
                    zorder=2,
                )
            )
            ax.text(
                x + node_width * 0.25,
                bot_y + node_height + 0.019,
                "ROOT CAUSE",
                transform=ax.transAxes,
                ha="center",
                va="center",
                fontsize=7.2,
                fontweight="bold",
                color="#FFFFFF",
                bbox={
                    "boxstyle": "round,pad=0.25,rounding_size=0.35",
                    "facecolor": tok["accent"],
                    "edgecolor": "none",
                },
                zorder=5,
            )

        # Crisp white card with soft top tint + thick left semantic accent stripe
        ax.add_patch(
            FancyBboxPatch(
                (left_x, bot_y),
                node_width,
                node_height,
                boxstyle="round,pad=0.008,rounding_size=0.022",
                facecolor=BRAND["surface"],
                edgecolor=tok["accent"] if is_root else tok["border"],
                linewidth=2.1 if is_root else 1.4,
                transform=ax.transAxes,
                zorder=3,
            )
        )
        ax.add_patch(
            Rectangle(
                (left_x - 0.006, bot_y - 0.004),
                0.007,
                node_height + 0.008,
                facecolor=tok["accent"],
                edgecolor="none",
                transform=ax.transAxes,
                zorder=4,
            )
        )

        policy_tag = "ANY" if node.dependency_policy == DependencyPolicy.ANY_AVAILABLE else "ALL"
        sys_short = "WAREHOUSE" if node.system == "DATA_WAREHOUSE" else node.system
        meta_line = f"{node.node_type.value.upper()} · {sys_short} · {policy_tag}"
        ax.text(
            x + 0.003,
            y + node_height * 0.29,
            meta_line,
            transform=ax.transAxes,
            ha="center",
            va="center",
            fontsize=7.0 if len(meta_line) > 26 else 7.4,
            fontweight="bold",
            color=BRAND["muted"],
            zorder=4,
        )

        label = node.name if len(node.name) <= 22 else f"{node.name[:19]}…"
        ax.text(
            x + 0.003,
            y + node_height * 0.05,
            label,
            transform=ax.transAxes,
            ha="center",
            va="center",
            fontsize=10.2,
            fontweight="bold",
            color=BRAND["navy"],
            zorder=4,
        )

        ax.text(
            x + 0.003,
            y - node_height * 0.17,
            node_id,
            transform=ax.transAxes,
            ha="center",
            va="center",
            fontsize=7.1 if len(node_id) > 22 else 7.8,
            color=BRAND["ink_secondary"],
            family="monospace",
            zorder=4,
        )

        ax.text(
            x + 0.003,
            y - node_height * 0.37,
            tok["label"],
            transform=ax.transAxes,
            ha="center",
            va="center",
            fontsize=7.3,
            fontweight="bold",
            color=tok["fg"],
            bbox={
                "boxstyle": "round,pad=0.22,rounding_size=0.4",
                "facecolor": tok["bg"],
                "edgecolor": tok["border"],
                "linewidth": 0.9,
            },
            zorder=4,
        )

    legend_statuses = [
        EventStatus.SUCCESS,
        EventStatus.FAILED,
        EventStatus.PARTIAL,
        EventStatus.BLOCKED,
    ]
    cursor_x = 0.985
    for st_item in reversed(legend_statuses):
        tok = STATUS_TOKENS[st_item]
        ax.text(
            cursor_x,
            0.935,
            f"● {tok['label']}",
            transform=ax.transAxes,
            ha="right",
            va="center",
            fontsize=7.8,
            fontweight="bold",
            color=tok["fg"],
            bbox={
                "boxstyle": "round,pad=0.22,rounding_size=0.35",
                "facecolor": tok["bg"],
                "edgecolor": tok["border"],
                "linewidth": 0.8,
            },
            zorder=5,
        )
        cursor_x -= 0.095

    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)


def _draw_timeline(ax: plt.Axes, scenario: PipelineScenario) -> None:
    events = sorted(
        scenario.execution_events,
        key=lambda item: (item.started_at, item.event_id),
    )
    if not events:
        ax.text(
            0.04,
            0.5,
            "No execution events recorded",
            transform=ax.transAxes,
            color=BRAND["muted"],
            fontsize=9.5,
        )
        return

    base = min(event.started_at for event in events)
    fault_offset = max((scenario.fault.injected_at - base).total_seconds() / 60, 0.0)
    bar_spans = []
    for event in events:
        start = (event.started_at - base).total_seconds() / 60
        finish = event.ended_at or event.started_at
        dur_mins = max((finish - event.started_at).total_seconds() / 60, 0.9)
        label_txt = f"{event.node_id} · {event.status.value.upper()} ({dur_mins:g}m)"
        bar_spans.append((event, start, dur_mins, label_txt))

    maximum = max(start + dur_mins for _, start, dur_mins, _ in bar_spans)
    # Reserve enough right-side canvas width so left-to-right labels never clip either edge.
    x_limit = max(maximum * 1.45 + 10.0, 24.0)
    char_width = x_limit * 0.0155
    needed_right = max(
        start + dur_mins + x_limit * 0.025 + len(label_txt) * char_width + x_limit * 0.04
        for _, start, dur_mins, label_txt in bar_spans
    )
    x_limit = max(x_limit, needed_right)

    ax.axvline(
        fault_offset,
        color=STATUS_TOKENS[EventStatus.FAILED]["accent"],
        linestyle="--",
        linewidth=1.1,
        alpha=0.65,
        zorder=1,
    )

    for row, (event, start, dur_mins, label_txt) in enumerate(bar_spans):
        tok = STATUS_TOKENS[event.status]
        ax.barh(
            row,
            dur_mins,
            left=start,
            height=0.54,
            color=tok["bg"],
            edgecolor=tok["accent"],
            linewidth=1.4,
            zorder=3,
        )
        # Solid semantic cap inside bar left edge
        ax.barh(
            row,
            min(0.45, dur_mins),
            left=start,
            height=0.54,
            color=tok["accent"],
            edgecolor="none",
            zorder=4,
        )
        ax.text(
            start + dur_mins + x_limit * 0.022,
            row,
            label_txt,
            va="center",
            ha="left",
            fontsize=7.3 if len(label_txt) > 32 else 7.9,
            color=BRAND["ink"],
            fontweight="normal",
            zorder=5,
        )

    ax.set_xlim(0, x_limit)
    ax.set_ylim(-0.65, len(events) - 0.35)
    ax.set_yticks(range(len(events)))
    ax.set_yticklabels([f"{index:02d}" for index in range(1, len(events) + 1)])
    ax.tick_params(
        left=True,
        labelleft=True,
        bottom=True,
        labelbottom=True,
        labelsize=8.4,
        colors=BRAND["ink_secondary"],
    )
    ax.set_xlabel("Minutes from first event (dashed = fault injected)", fontsize=8.5,
                  color=BRAND["muted"], labelpad=6)
    ax.grid(axis="x", color=BRAND["surface_subtle"], linewidth=0.9)
    ax.set_axisbelow(True)
    ax.invert_yaxis()


def _draw_signals(ax: plt.Axes, scenario: PipelineScenario) -> None:
    signals = scenario.data_quality_signals
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xticks([])
    ax.set_yticks([])
    if not signals:
        ax.add_patch(
            FancyBboxPatch(
                (0.06, 0.30),
                0.88,
                0.40,
                boxstyle="round,pad=0.01,rounding_size=0.02",
                facecolor=BRAND["surface_subtle"],
                edgecolor=BRAND["line_strong"],
                linestyle="--",
                linewidth=1.1,
            )
        )
        ax.text(
            0.5,
            0.5,
            "No data-health signals recorded\n(Evidence absent on board)",
            transform=ax.transAxes,
            color=BRAND["muted"],
            fontsize=9.2,
            ha="center",
            va="center",
        )
        return

    count = len(signals)
    spacing = min(0.28, 0.88 / count)
    card_height = min(0.23, spacing * 0.84)
    top_center = 0.5 + (count - 1) * spacing / 2

    for row, signal in enumerate(signals):
        center = top_center - row * spacing
        bottom = center - card_height / 2
        tok = SEVERITY_TOKENS[signal.severity]
        abnormal = (
            signal.expected_min is not None and signal.observed_value < signal.expected_min
        ) or (
            signal.expected_max is not None and signal.observed_value > signal.expected_max
        )
        accent_col = (
            STATUS_TOKENS[EventStatus.FAILED]["accent"]
            if abnormal
            else STATUS_TOKENS[EventStatus.SUCCESS]["accent"]
        )

        ax.add_patch(
            FancyBboxPatch(
                (0.025, bottom),
                0.95,
                card_height,
                boxstyle="round,pad=0.008,rounding_size=0.018",
                facecolor=BRAND["surface"],
                edgecolor=tok["border"] if abnormal else BRAND["line"],
                linewidth=1.1,
            )
        )
        ax.add_patch(
            Rectangle(
                (0.021, bottom - 0.004),
                0.012,
                card_height + 0.008,
                facecolor=accent_col,
                edgecolor="none",
            )
        )

        metric = signal.metric.value.replace("_", " ").title()
        title_str = f"{metric} · {signal.node_id}"
        title_size = 7.1 if len(title_str) > 34 else (7.7 if len(title_str) > 27 else 8.4)
        ax.text(
            0.05,
            center + card_height * 0.26,
            title_str,
            fontsize=title_size,
            fontweight="bold",
            color=BRAND["ink"],
            va="center",
        )

        expected = []
        if signal.expected_min is not None:
            expected.append(f"min {signal.expected_min:g}")
        if signal.expected_max is not None:
            expected.append(f"max {signal.expected_max:g}")
        expected_text = "–".join(expected) if expected else "n/a"
        state_word = "BREACHED" if abnormal else "NORMAL"

        ax.text(
            0.05,
            center - card_height * 0.03,
            f"Observed: {signal.observed_value:g} {signal.unit}   |   Expected: {expected_text}",
            fontsize=7.9,
            color=BRAND["ink_secondary"],
            va="center",
        )

        # Compact visual bullet gauge inside the signal card
        bar_y = bottom + card_height * 0.14
        bar_w = 0.89
        ax.add_patch(
            Rectangle(
                (0.05, bar_y),
                bar_w,
                card_height * 0.10,
                facecolor=BRAND["surface_subtle"],
                edgecolor="none",
            )
        )
        if signal.expected_max is not None and signal.expected_max > 0:
            fill_ratio = min(1.0, max(0.06, signal.observed_value / (signal.expected_max * 1.4)))
        elif signal.expected_min is not None and signal.expected_min > 0:
            fill_ratio = min(1.0, max(0.06, signal.observed_value / signal.expected_min))
        else:
            fill_ratio = 0.5
        ax.add_patch(
            Rectangle(
                (0.05, bar_y),
                bar_w * fill_ratio,
                card_height * 0.10,
                facecolor=accent_col,
                edgecolor="none",
            )
        )

        pill_text = f"{signal.severity.value.upper()} · {state_word}"
        ax.text(
            0.958,
            center + card_height * 0.26,
            pill_text,
            fontsize=6.7,
            color=tok["fg"] if abnormal else STATUS_TOKENS[EventStatus.SUCCESS]["fg"],
            fontweight="bold",
            ha="right",
            va="center",
            bbox={
                "boxstyle": "round,pad=0.18,rounding_size=0.35",
                "facecolor": tok["bg"] if abnormal else STATUS_TOKENS[EventStatus.SUCCESS]["bg"],
                "edgecolor": tok["border"]
                if abnormal
                else STATUS_TOKENS[EventStatus.SUCCESS]["border"],
                "linewidth": 0.8,
            },
        )


def _draw_impacts(ax: plt.Axes, scenario: PipelineScenario) -> None:
    impacts = scenario.business_impacts
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xticks([])
    ax.set_yticks([])
    if not impacts:
        ax.add_patch(
            FancyBboxPatch(
                (0.06, 0.30),
                0.88,
                0.40,
                boxstyle="round,pad=0.01,rounding_size=0.02",
                facecolor=BRAND["surface_subtle"],
                edgecolor=BRAND["line_strong"],
                linestyle="--",
                linewidth=1.1,
            )
        )
        ax.text(
            0.5,
            0.5,
            "No downstream business impacts recorded\n(No consumer annotations)",
            transform=ax.transAxes,
            color=BRAND["muted"],
            fontsize=9.2,
            ha="center",
            va="center",
        )
        return

    count = len(impacts)
    spacing = min(0.25, 0.88 / count)
    card_height = min(0.20, spacing * 0.82)
    top_center = 0.5 + (count - 1) * spacing / 2

    for row, impact in enumerate(impacts):
        center = top_center - row * spacing
        bottom = center - card_height / 2
        tok = SEVERITY_TOKENS[impact.severity]
        ax.add_patch(
            FancyBboxPatch(
                (0.025, bottom),
                0.95,
                card_height,
                boxstyle="round,pad=0.008,rounding_size=0.018",
                facecolor=BRAND["surface"],
                edgecolor=tok["border"],
                linewidth=1.0,
            )
        )
        ax.add_patch(
            Rectangle(
                (0.021, bottom - 0.004),
                0.012,
                card_height + 0.008,
                facecolor=tok["accent"],
                edgecolor="none",
            )
        )
        impact_name = impact.impact_type.value.replace("_", " ").title()
        head_str = f"{impact.consumer_node_id} · {impact_name}"
        ax.text(
            0.05,
            center + card_height * 0.21,
            head_str,
            fontsize=7.9 if len(head_str) > 34 else 8.6,
            fontweight="bold",
            color=BRAND["ink"],
            va="center",
        )
        description = impact.description
        if len(description) > 48:
            description = f"{description[:45]}…"
        ax.text(
            0.05,
            center - card_height * 0.21,
            description,
            fontsize=7.9,
            color=BRAND["ink_secondary"],
            va="center",
        )
        ax.text(
            0.955,
            center + card_height * 0.21,
            impact.severity.value.upper(),
            fontsize=7.1,
            color=tok["fg"],
            fontweight="bold",
            ha="right",
            va="center",
            bbox={
                "boxstyle": "round,pad=0.18,rounding_size=0.35",
                "facecolor": tok["bg"],
                "edgecolor": tok["border"],
                "linewidth": 0.8,
            },
        )


def render_incident_board(
    scenario: PipelineScenario,
    output_path: str | Path,
    *,
    dpi: int = 220,
) -> Path:
    """Render a crisp deterministic four-panel board with topology-aware placement."""
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    positions = _topology_positions(scenario)

    fig = plt.figure(figsize=(15, 10), facecolor=BRAND["light_canvas"])

    # Executive Navy Top Header Strip
    fig.patches.append(
        Rectangle(
            (0.0, 0.895),
            1.0,
            0.105,
            transform=fig.transFigure,
            facecolor=BRAND["navy"],
            edgecolor="none",
            zorder=0,
        )
    )
    fig.patches.append(
        Rectangle(
            (0.0, 0.891),
            1.0,
            0.005,
            transform=fig.transFigure,
            facecolor=BRAND["teal"],
            edgecolor="none",
            zorder=1,
        )
    )

    fig.text(
        0.045,
        0.964,
        "PIPESIGHT OPS  ·  DETERMINISTIC VISUAL BENCHMARK",
        fontsize=9.5,
        weight="bold",
        color="#7ADAD4",
    )
    fig.text(
        0.045,
        0.922,
        "Pipeline Incident Intelligence",
        fontsize=21,
        weight="bold",
        color="#FFFFFF",
    )
    fig.text(
        0.955,
        0.960,
        scenario.scenario_id,
        fontsize=11.5,
        weight="bold",
        color="#FFFFFF",
        family="monospace",
        ha="right",
    )
    topology_label = scenario.topology.value.replace("_", " ").title()
    fig.text(
        0.955,
        0.924,
        f"{topology_label} Topology  ·  Seed {scenario.seed}  ·  Incident Telemetry",
        fontsize=9.6,
        color="#CFE0F0",
        ha="right",
    )

    grid = fig.add_gridspec(
        2,
        3,
        left=0.045,
        right=0.955,
        bottom=0.088,
        top=0.822,
        height_ratios=[1.30, 1],
        wspace=0.065,
        hspace=0.25,
    )
    ax_topology = fig.add_subplot(grid[0, :])
    ax_timeline = fig.add_subplot(grid[1, 0])
    ax_signals = fig.add_subplot(grid[1, 1])
    ax_impact = fig.add_subplot(grid[1, 2])

    _panel(
        ax_topology,
        "01  PIPELINE TOPOLOGY",
        "Dependency direction · execution state · policy",
    )
    _panel(
        ax_timeline,
        "02  EXECUTION TIMELINE",
        "Chronological execution events",
    )
    _panel(
        ax_signals,
        "03  DATA HEALTH SIGNALS",
        "Observed values vs expected bounds",
    )
    _panel(
        ax_impact,
        "04  BUSINESS IMPACT",
        "Downstream assets & consumer exposure",
    )
    _draw_topology(ax_topology, scenario, positions)
    _draw_timeline(ax_timeline, scenario)
    _draw_signals(ax_signals, scenario)
    _draw_impacts(ax_impact, scenario)

    fig.text(
        0.045,
        0.025,
        "PIPEFORGE  /  REPRODUCIBLE MULTIMODAL REASONING BOARD",
        fontsize=8.2,
        color=BRAND["muted"],
        weight="bold",
    )
    fig.text(
        0.955,
        0.025,
        "SEMANTIC STATUS & SEVERITY PALETTE",
        fontsize=8.2,
        color=BRAND["muted"],
        ha="right",
    )
    fig.savefig(
        output,
        dpi=dpi,
        facecolor=fig.get_facecolor(),
        metadata={"Software": "PipeForge"},
    )
    plt.close(fig)
    return output

"""Generate a crisp, high-DPI system architecture diagram for PipeForge / PipeSight Ops."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

from pipeforge.design_tokens import BRAND


def _draw_layer_box(
    ax: plt.Axes,
    *,
    x: float,
    y: float,
    w: float,
    h: float,
    header_h: float,
    title: str,
    header_color: str,
    fill_color: str,
    border_color: str,
) -> None:
    ax.add_patch(
        FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.0,rounding_size=0.012",
            facecolor=fill_color,
            edgecolor=border_color,
            linewidth=1.6,
            zorder=2,
        )
    )
    ax.add_patch(
        FancyBboxPatch(
            (x, y + h - header_h),
            w,
            header_h,
            boxstyle="round,pad=0.0,rounding_size=0.010",
            facecolor=header_color,
            edgecolor=border_color,
            linewidth=1.2,
            zorder=3,
        )
    )
    # Square off bottom corners of layer banner for crisp visual seam
    ax.add_patch(
        Rectangle(
            (x + 0.001, y + h - header_h),
            w - 0.002,
            header_h * 0.45,
            facecolor=header_color,
            edgecolor="none",
            zorder=3,
        )
    )
    ax.text(
        x + w / 2,
        y + h - header_h / 2,
        title,
        ha="center",
        va="center",
        fontsize=11.0,
        fontweight="bold",
        color="#FFFFFF",
        zorder=4,
    )


def _draw_node_card(
    ax: plt.Axes,
    *,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    lines: list[str],
    accent: str,
) -> None:
    ax.add_patch(
        FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.0,rounding_size=0.010",
            facecolor="#FFFFFF",
            edgecolor="#B8C7D9",
            linewidth=1.2,
            zorder=4,
        )
    )
    ax.add_patch(
        Rectangle(
            (x, y + 0.008),
            0.005,
            h - 0.016,
            facecolor=accent,
            edgecolor="none",
            zorder=5,
        )
    )
    ax.text(
        x + 0.013,
        y + h - 0.028,
        title,
        ha="left",
        va="top",
        fontsize=10.2,
        fontweight="bold",
        color=BRAND["navy"],
        zorder=5,
    )
    body = "\n".join(lines)
    ax.text(
        x + 0.013,
        y + h - 0.056,
        body,
        ha="left",
        va="top",
        fontsize=8.6,
        color=BRAND["ink_secondary"],
        linespacing=1.38,
        zorder=5,
    )


def _arrow(
    ax: plt.Axes,
    start: tuple[float, float],
    end: tuple[float, float],
    *,
    color: str = "#475569",
    lw: float = 1.6,
) -> None:
    ax.add_patch(
        FancyArrowPatch(
            start,
            end,
            arrowstyle="-|>,head_length=5.5,head_width=3.6",
            color=color,
            linewidth=lw,
            mutation_scale=1.0,
            zorder=6,
        )
    )


def build_architecture_diagram(output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=(16, 9.2), facecolor="#F4F7FB")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Subtle engineering grid background
    for gx in [i * 0.025 for i in range(1, 40)]:
        ax.axvline(gx, color="#E4ECF4", linewidth=0.5, zorder=0)
    for gy in [i * 0.025 for i in range(1, 40)]:
        ax.axhline(gy, color="#E4ECF4", linewidth=0.5, zorder=0)

    # Outer Docker Runtime Container
    _draw_layer_box(
        ax,
        x=0.145,
        y=0.03,
        w=0.835,
        h=0.94,
        header_h=0.052,
        title="DOCKER RUNTIME: python:3.14-slim  ·  PipeForge / PipeSight Ops Architecture",
        header_color=BRAND["navy"],
        fill_color="#EEF4FA",
        border_color="#89A4C2",
    )

    # External left input triggers
    _draw_node_card(
        ax,
        x=0.015,
        y=0.73,
        w=0.112,
        h=0.155,
        title="Scenario Inputs",
        lines=["FaultType x", "TopologyType x", "Deterministic Seed", "(0 - 999999)"],
        accent=BRAND["teal"],
    )
    _draw_node_card(
        ax,
        x=0.015,
        y=0.09,
        w=0.112,
        h=0.155,
        title="CLI & Docker",
        lines=["docker compose", "run --rm verify", "ruff + 124 pytest", "+ studio :8501"],
        accent=BRAND["navy"],
    )

    # Layer 1: Deterministic Factory Core
    _draw_layer_box(
        ax,
        x=0.165,
        y=0.645,
        w=0.795,
        h=0.255,
        header_h=0.044,
        title="1. DETERMINISTIC FACTORY CORE  (src/pipeforge/)",
        header_color="#137C77",
        fill_color="#E4F5F4",
        border_color="#5BBAB3",
    )
    l1_y, l1_h, l1_w = 0.668, 0.172, 0.179
    l1_xs = [0.181, 0.376, 0.571, 0.766]
    _draw_node_card(
        ax,
        x=l1_xs[0],
        y=l1_y,
        w=l1_w,
        h=l1_h,
        title="Models & 4x3 Matrix",
        lines=[
            "Pydantic v2 entities",
            "4 faults x 3 DAG topologies",
            "ALL / ANY dependencies",
            "Zero runtime LLM calls",
        ],
        accent="#0F766E",
    )
    _draw_node_card(
        ax,
        x=l1_xs[1],
        y=l1_y,
        w=l1_w,
        h=l1_h,
        title="4-Panel Board Renderer",
        lines=[
            "3300x2200 PNG (220 DPI)",
            "Fast 130 DPI interactive",
            "Leak-free header banner",
            "Shared design tokens",
        ],
        accent="#0284C7",
    )
    _draw_node_card(
        ax,
        x=l1_xs[2],
        y=l1_y,
        w=l1_w,
        h=l1_h,
        title="BFS Oracle & Questions",
        lines=[
            "ground_truth.json via BFS",
            "Decoupled from generator",
            "5 schema Qs per board",
            "Abstain support built in",
        ],
        accent="#4F46E5",
    )
    _draw_node_card(
        ax,
        x=l1_xs[3],
        y=l1_y,
        w=l1_w,
        h=l1_h,
        title="Twins & 3-Layer Gate",
        lines=[
            "9 Twins: cause / remove / noise",
            "Kahn DAG + chronology audit",
            "Visual & bbox geometry audit",
            "6/6 mutation self-proof",
        ],
        accent="#B45309",
    )
    for idx in range(3):
        _arrow(
            ax,
            (l1_xs[idx] + l1_w, l1_y + l1_h / 2),
            (l1_xs[idx + 1], l1_y + l1_h / 2),
            color="#0F766E",
        )
    _arrow(ax, (0.127, 0.805), (l1_xs[0], l1_y + l1_h * 0.72), color="#0F766E", lw=1.8)

    # Layer 2: Evaluation & Isolation Boundary
    _draw_layer_box(
        ax,
        x=0.165,
        y=0.36,
        w=0.795,
        h=0.235,
        header_h=0.044,
        title="2. EVALUATION & ISOLATION BOUNDARY  (src/pipeforge/evaluation, reporting, tasks)",
        header_color="#3B4994",
        fill_color="#EAEEFA",
        border_color="#8592CE",
    )
    l2_y, l2_h, l2_w = 0.382, 0.155, 0.244
    l2_xs = [0.181, 0.440, 0.700]
    _draw_node_card(
        ax,
        x=l2_xs[0],
        y=l2_y,
        w=l2_w,
        h=l2_h,
        title="Visible Board Isolator",
        lines=[
            "Model receives PNG + Qs only",
            "Strips ground_truth & fault_type",
            "Enforces Draft 2020-12 schema",
        ],
        accent="#3B4994",
    )
    _draw_node_card(
        ax,
        x=l2_xs[1],
        y=l2_y,
        w=l2_w,
        h=l2_h,
        title="Batched Runner & Adapters",
        lines=[
            "Causal (100%) | Surface (95%->0%)",
            "Gemini 3.5 Flash Lite | GPT-4o-mini",
            "Per-board batching: 150 -> 24 calls",
        ],
        accent="#2563EB",
    )
    _draw_node_card(
        ax,
        x=l2_xs[2],
        y=l2_y,
        w=l2_w,
        h=l2_h,
        title="Report & Bundle Exporter",
        lines=[
            "JSON + Markdown leaderboards",
            "Capability & Twin breakdown",
            "7-Artifact ZIP task packages",
        ],
        accent="#0F766E",
    )
    for idx in range(2):
        _arrow(
            ax,
            (l2_xs[idx] + l2_w, l2_y + l2_h / 2),
            (l2_xs[idx + 1], l2_y + l2_h / 2),
            color="#3B4994",
        )

    # Inter-layer arrows L1 -> L2
    _arrow(ax, (0.465, 0.645), (0.303, 0.595), color="#3B4994")
    _arrow(ax, (0.660, 0.645), (0.562, 0.595), color="#3B4994")
    _arrow(ax, (0.855, 0.645), (0.822, 0.595), color="#3B4994")

    # Layer 3: PipeSight Ops Studio & Quality Gate
    _draw_layer_box(
        ax,
        x=0.165,
        y=0.055,
        w=0.795,
        h=0.255,
        header_h=0.044,
        title="3. PIPESIGHT OPS STUDIO & QUALITY GATE  (app/streamlit_app.py)",
        header_color="#1E6B5C",
        fill_color="#E5F4EF",
        border_color="#6EB8A6",
    )
    l3_y, l3_h, l3_w = 0.078, 0.172, 0.179
    l3_xs = [0.181, 0.376, 0.571, 0.766]
    _draw_node_card(
        ax,
        x=l3_xs[0],
        y=l3_y,
        w=l3_w,
        h=l3_h,
        title="8-Tab Studio Workspace",
        lines=[
            "Workbench | Model Task",
            "Evaluator | Incident Twins",
            "Benchmark | Trace",
            "Ask PipeSight | Export",
        ],
        accent="#1E6B5C",
    )
    _draw_node_card(
        ax,
        x=l3_xs[1],
        y=l3_y,
        w=l3_w,
        h=l3_h,
        title="Interactive DAG & Replay",
        lines=[
            "Pan/zoom clickable SVG",
            "Chronological step replay",
            "Lineage focus & signal explorer",
            "Synchronized Evidence panel",
        ],
        accent="#0284C7",
    )
    _draw_node_card(
        ax,
        x=l3_xs[2],
        y=l3_y,
        w=l3_w,
        h=l3_h,
        title="UX, Cache & Ask PipeSight",
        lines=[
            "130 / 220 DPI render switch",
            "Warm 4 Presets + TTL cache",
            "? hover explanation badges",
            "Plain-English & tech Q&A chat",
        ],
        accent="#19A7A1",
    )
    _draw_node_card(
        ax,
        x=l3_xs[3],
        y=l3_y,
        w=l3_w,
        h=l3_h,
        title="Reproducible CI & Proof",
        lines=[
            "ruff check . app scripts",
            "124 offline pytest tests",
            "60.77s Docker verify suite",
            "GitHub Actions CI synced",
        ],
        accent=BRAND["navy"],
    )
    for idx in range(3):
        _arrow(
            ax,
            (l3_xs[idx] + l3_w, l3_y + l3_h / 2),
            (l3_xs[idx + 1], l3_y + l3_h / 2),
            color="#1E6B5C",
        )

    # Inter-layer arrows L2 -> L3 and CLI trigger
    _arrow(ax, (0.303, 0.360), (0.270, 0.310), color="#1E6B5C")
    _arrow(ax, (0.562, 0.360), (0.465, 0.310), color="#1E6B5C")
    _arrow(ax, (0.822, 0.360), (0.660, 0.310), color="#1E6B5C")
    _arrow(ax, (0.127, 0.165), (l3_xs[0], l3_y + l3_h / 2), color=BRAND["navy"], lw=1.8)

    fig.savefig(output_path, dpi=220)
    plt.close(fig)
    return output_path


def main() -> None:
    out = Path(__file__).resolve().parents[1] / "assets" / "architecture-diagram.png"
    build_architecture_diagram(out)
    print(f"Generated architecture diagram: {out}")


if __name__ == "__main__":
    main()

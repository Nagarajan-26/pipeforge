"""PipeSight Ops — Enterprise Visual Reasoning Benchmark Studio."""

from __future__ import annotations

import base64
import io
import json
import random
import tempfile
import zipfile
from html import escape
from pathlib import Path
from typing import Any

import altair as alt
import jsonschema
import pandas as pd
import streamlit as st
from components.pipeline_canvas import render_interactive_pipeline_canvas

from pipeforge import __version__
from pipeforge.design_tokens import (
    BRAND,
    SEVERITY_TOKENS,
    STATUS_TOKENS,
    TYPOGRAPHY,
)
from pipeforge.evaluation import (
    CausalEvidenceAdapter,
    GeminiVisionAdapter,
    OpenAIVisionAdapter,
    SurfaceSymptomAdapter,
    evaluate_benchmark_matrix,
)
from pipeforge.generator.factory import build_scenario
from pipeforge.models import (
    DataQualitySignal,
    EventStatus,
    FaultType,
    PipelineScenario,
    Severity,
    TopologyType,
)
from pipeforge.oracle.ground_truth import derive_ground_truth
from pipeforge.questions.factory import build_questions
from pipeforge.renderer.incident_board import render_incident_board
from pipeforge.reporting import build_benchmark_report, render_markdown_report
from pipeforge.tasks.package import build_task_package
from pipeforge.twins.factory import build_twin_suite
from pipeforge.twins.package import build_twin_suite_package
from pipeforge.twins.validation import validate_twin_suite
from pipeforge.validation import run_validator_mutation_proof, validate_scenario

PRODUCT_NAME = "PipeSight Ops"
ASSET_MARK = Path(__file__).resolve().parents[1] / "assets" / "pipesight-mark.svg"

PRESET_SCENARIOS: list[tuple[str, int, FaultType, TopologyType]] = [
    ("Ingestion · Linear", 42, FaultType.INGESTION_FAILURE, TopologyType.LINEAR),
    ("Schema Drift · Linear", 4201, FaultType.SCHEMA_DRIFT, TopologyType.LINEAR),
    ("Transform · Branching", 73, FaultType.TRANSFORMATION_FAILURE, TopologyType.BRANCHING),
    (
        "Quality · Convergence",
        101,
        FaultType.DATA_QUALITY_ANOMALY,
        TopologyType.MULTI_SOURCE_CONVERGENCE,
    ),
]

WORKSPACE_VIEWS: list[tuple[str, str]] = [
    ("workbench", "Workbench"),
    ("model_task", "Model Task"),
    ("evaluator", "Evaluator"),
    ("twins", "Incident Twins"),
    ("benchmark", "Benchmark"),
    ("trace", "Execution Trace"),
    ("ask", "Ask PipeSight"),
    ("export", "Audit & Export"),
]

st.set_page_config(
    page_title=f"{PRODUCT_NAME} · Visual Benchmark Studio",
    page_icon=str(ASSET_MARK) if ASSET_MARK.exists() else "◆",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _build_css() -> str:
    return f"""
<style>
@import url(
  'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&'
  'family=JetBrains+Mono:wght@500;600&'
  'family=Plus+Jakarta+Sans:wght@600;700;800&display=swap'
);

:root {{
  --ps-navy: {BRAND["navy"]};
  --ps-dark-panel: {BRAND["dark_panel"]};
  --ps-teal: {BRAND["teal"]};
  --ps-teal-deep: {BRAND["teal_deep"]};
  --ps-canvas: {BRAND["light_canvas"]};
  --ps-surface: {BRAND["surface"]};
  --ps-ink: {BRAND["ink"]};
  --ps-muted: {BRAND["muted"]};
  --ps-line: {BRAND["line"]};
}}

html, body, [class*="css"] {{
  font-family: {TYPOGRAPHY["sans"]};
  color: var(--ps-ink);
  font-size: 15px;
  -webkit-font-smoothing: antialiased;
}}

.stApp {{
  background: var(--ps-canvas);
}}

[data-testid="stHeader"] {{
  background: rgba(233, 239, 246, 0.92);
  backdrop-filter: blur(8px);
  border-bottom: 1px solid {BRAND["line"]};
}}

.block-container {{
  max-width: 1580px;
  padding: 4.5rem 2rem 2.5rem !important;
}}

@keyframes psFloatIn {{
  0% {{ opacity: 0; transform: translateY(8px); }}
  100% {{ opacity: 1; transform: translateY(0); }}
}}

@keyframes psLogoPulse {{
  0%, 100% {{
    box-shadow: 0 0 0 1px rgba(25, 167, 161, 0.55), 0 4px 14px rgba(16, 29, 50, 0.35);
    transform: translateY(0);
  }}
  50% {{
    box-shadow: 0 0 0 3px rgba(56, 189, 248, 0.45), 0 6px 20px rgba(25, 167, 161, 0.45);
    transform: translateY(-1px);
  }}
}}

.ps-logo-frame {{
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  border-radius: 12px;
  overflow: hidden;
  animation: psLogoPulse 2.8s ease-in-out infinite;
}}

.ps-logo-img {{
  display: block;
  width: 100%;
  height: 100%;
}}

@keyframes psPulseDot {{
  0%, 100% {{ opacity: 1; transform: scale(1); }}
  50% {{ opacity: 0.45; transform: scale(1.35); }}
}}

/* Full-height Navy enterprise sidebar */
[data-testid="stSidebar"] {{
  background: linear-gradient(180deg, {BRAND["navy"]} 0%, {BRAND["dark_panel"]} 100%);
  border-right: 1px solid #263B57;
  min-width: 300px;
}}

[data-testid="stSidebar"] > div:first-child {{
  min-height: 100vh;
}}

[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{
  gap: 0.6rem;
}}

[data-testid="stSidebar"] label p,
[data-testid="stSidebar"] .stCaptionContainer p {{
  font-size: 0.86rem !important;
  font-weight: 600 !important;
  color: #D9E4F0 !important;
}}

[data-testid="stSidebar"] [data-baseweb="select"] > div,
[data-testid="stSidebar"] input {{
  background: #FFFFFF !important;
  border: 1px solid #B4C5D8 !important;
  border-radius: 8px !important;
  color: {BRAND["navy"]} !important;
  -webkit-text-fill-color: {BRAND["navy"]} !important;
  font-size: 0.9rem !important;
  min-height: 40px;
}}

[data-testid="stSidebar"] [data-baseweb="select"] * {{
  color: {BRAND["navy"]} !important;
  -webkit-text-fill-color: {BRAND["navy"]} !important;
}}

[data-testid="stSidebar"] hr {{
  border-color: #2E4563;
  margin: 0.45rem 0;
}}

[data-testid="stSidebar"] .stButton > button {{
  background: {BRAND["dark_panel"]} !important;
  color: #E9EFF6 !important;
  border: 1px solid #354F71 !important;
  border-radius: 8px !important;
  font-size: 0.85rem !important;
  font-weight: 600 !important;
  min-height: 38px !important;
}}

[data-testid="stSidebar"] .stButton > button:hover {{
  background: #233C5D !important;
  border-color: {BRAND["teal"]} !important;
  color: #FFFFFF !important;
}}

/* Main workspace buttons */
.stButton > button,
.stDownloadButton > button,
.stFormSubmitButton > button {{
  border-radius: 8px !important;
  font-weight: 600 !important;
  font-size: 0.88rem !important;
  min-height: 40px !important;
  transition: border-color 130ms ease, background 130ms ease;
}}

.stButton > button[kind="primary"],
.stDownloadButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primary"] {{
  background: {BRAND["navy"]} !important;
  color: #FFFFFF !important;
  border: 1px solid {BRAND["navy"]} !important;
}}

.stButton > button[kind="primary"]:hover,
.stDownloadButton > button[kind="primary"]:hover,
.stFormSubmitButton > button[kind="primary"]:hover {{
  background: {BRAND["teal_deep"]} !important;
  border-color: {BRAND["teal_deep"]} !important;
}}

.stButton > button[kind="secondary"] {{
  background: {BRAND["surface"]} !important;
  color: {BRAND["ink"]} !important;
  border: 1px solid {BRAND["line_strong"]} !important;
}}

.stButton > button[kind="secondary"]:hover {{
  background: {BRAND["teal_soft"]} !important;
  border-color: {BRAND["teal"]} !important;
  color: {BRAND["teal_deep"]} !important;
}}

div[data-testid="stExpander"],
div[data-testid="stDataFrame"] {{
  background: {BRAND["surface"]};
  border: 1px solid {BRAND["line"]};
  border-radius: 10px;
}}

/* Sidebar Brand */
.ps-brand {{
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 6px 2px 14px;
  border-bottom: 1px solid #2B4260;
  margin-bottom: 4px;
}}

.ps-brand-name {{
  font-family: {TYPOGRAPHY["display"]};
  font-weight: 800;
  font-size: 1.2rem;
  color: #FFFFFF;
  letter-spacing: -0.025em;
  line-height: 1.15;
}}

.ps-brand-sub {{
  font-size: 0.78rem;
  font-weight: 600;
  color: #82DBD6;
  margin-top: 3px;
}}

.ps-rail-label {{
  font-size: 0.74rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.09em;
  color: #8DE0DC;
  margin: 6px 0 2px;
}}

.ps-rail-spec {{
  background: rgba(16, 29, 50, 0.55);
  border: 1px solid #2F496B;
  border-radius: 9px;
  padding: 11px 13px;
  font-size: 0.82rem;
  color: #C7D6E6;
  line-height: 1.5;
}}

.ps-rail-spec code {{
  font-family: {TYPOGRAPHY["mono"]};
  font-size: 0.78rem;
  color: #FFFFFF;
  background: #233B5B;
  padding: 1px 6px;
  border-radius: 4px;
}}

/* Navy Enterprise Command Header */
.ps-cmd-bar {{
  background: linear-gradient(118deg, {BRAND["navy"]} 0%, {BRAND["dark_panel"]} 70%, #134E5E 100%);
  border: 1px solid #2B4666;
  border-radius: 14px;
  padding: 18px 22px;
  box-shadow: 0 8px 22px rgba(16, 29, 50, 0.12);
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 14px;
  margin-bottom: 14px;
  color: #FFFFFF;
}}

.ps-cmd-left {{
  display: flex;
  align-items: center;
  gap: 14px;
}}

.ps-cmd-crumb {{
  font-size: 0.76rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.09em;
  color: #7ADAD4;
  margin-bottom: 3px;
}}

.ps-cmd-title-row {{
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}}

.ps-cmd-title {{
  font-family: {TYPOGRAPHY["display"]};
  font-weight: 800;
  font-size: 1.62rem;
  letter-spacing: -0.025em;
  color: #FFFFFF;
  margin: 0;
  line-height: 1.15;
}}

.ps-mono-id {{
  font-family: {TYPOGRAPHY["mono"]};
  font-size: 0.82rem;
  font-weight: 600;
  color: #E9EFF6;
  background: rgba(255, 255, 255, 0.12);
  border: 1px solid rgba(255, 255, 255, 0.24);
  border-radius: 6px;
  padding: 3px 9px;
}}

.ps-mono-id-dark {{
  font-family: {TYPOGRAPHY["mono"]};
  font-size: 0.83rem;
  font-weight: 600;
  color: {BRAND["navy"]};
  background: {BRAND["surface_subtle"]};
  border: 1px solid {BRAND["line_strong"]};
  border-radius: 6px;
  padding: 3px 8px;
}}

.ps-cmd-sub {{
  font-size: 0.92rem;
  color: #C9D7E6;
  margin-top: 4px;
}}

.ps-cmd-badges {{
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}}

/* Semantic Badges */
.ps-badge {{
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 0.76rem;
  font-weight: 700;
  letter-spacing: 0.02em;
  border: 1px solid transparent;
  white-space: nowrap;
}}

.ps-badge-dot {{
  width: 7px;
  height: 7px;
  border-radius: 50%;
  display: inline-block;
  animation: psPulseDot 1.8s ease-in-out infinite;
}}

/* Executive KPI Grid */
.ps-kpi-grid {{
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
  gap: 12px;
  margin-bottom: 14px;
}}

.ps-kpi-card {{
  background: {BRAND["surface"]};
  border: 1px solid {BRAND["line"]};
  border-top: 3px solid var(--kpi-accent, {BRAND["teal"]});
  border-radius: 11px;
  padding: 14px 16px;
  box-shadow: 0 2px 8px rgba(16, 29, 50, 0.05);
  animation: psFloatIn 0.38s ease backwards;
  transition: transform 170ms ease, box-shadow 170ms ease, border-color 170ms ease;
}}

.ps-kpi-card:hover {{
  transform: translateY(-4px);
  box-shadow: 0 10px 24px rgba(16, 29, 50, 0.11);
  border-color: {BRAND["teal"]};
  z-index: 20;
  position: relative;
}}

.ps-kpi-label {{
  font-size: 0.75rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: {BRAND["muted"]};
  margin-bottom: 5px;
}}

.ps-kpi-value {{
  font-family: {TYPOGRAPHY["display"]};
  font-size: 1.35rem;
  font-weight: 800;
  color: {BRAND["navy"]};
  letter-spacing: -0.02em;
  line-height: 1.2;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}}

.ps-kpi-sub {{
  font-size: 0.81rem;
  color: {BRAND["muted"]};
  margin-top: 4px;
}}

/* Cards & Tables */
.ps-card {{
  background: {BRAND["surface"]};
  border: 1px solid {BRAND["line"]};
  border-radius: 11px;
  padding: 16px 18px;
  box-shadow: 0 2px 8px rgba(16, 29, 50, 0.05);
  margin-bottom: 12px;
  animation: psFloatIn 0.35s ease backwards;
  transition: transform 160ms ease, box-shadow 160ms ease;
}}

.ps-card:hover {{
  transform: translateY(-2px);
  box-shadow: 0 8px 20px rgba(16, 29, 50, 0.09);
  z-index: 20;
  position: relative;
}}

.ps-card-head {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 12px;
  padding-bottom: 10px;
  border-bottom: 1px solid {BRAND["surface_subtle"]};
}}

.ps-card-title {{
  font-family: {TYPOGRAPHY["display"]};
  font-size: 1.04rem;
  font-weight: 700;
  color: {BRAND["navy"]};
}}

.ps-card-sub {{
  font-size: 0.84rem;
  color: {BRAND["muted"]};
}}

.ps-kv-table {{
  width: 100%;
  border-collapse: collapse;
}}

.ps-kv-table tr {{
  border-bottom: 1px solid {BRAND["surface_subtle"]};
}}

.ps-kv-table tr:last-child {{
  border-bottom: 0;
}}

.ps-kv-table td {{
  padding: 8px 4px;
  font-size: 0.9rem;
}}

.ps-kv-key {{
  color: {BRAND["muted"]};
  font-weight: 600;
  width: 42%;
}}

.ps-kv-val {{
  color: {BRAND["navy"]};
  font-weight: 600;
  text-align: right;
}}

.ps-kv-val code {{
  font-family: {TYPOGRAPHY["mono"]};
  font-size: 0.83rem;
  background: {BRAND["surface_subtle"]};
  padding: 2px 6px;
  border-radius: 4px;
}}

/* Workspace Boundary Banners */
.ps-boundary {{
  border-radius: 10px;
  padding: 12px 16px;
  margin-bottom: 12px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 10px;
  font-size: 0.88rem;
}}

.ps-boundary-model {{
  background: {BRAND["teal_soft"]};
  border: 1px solid {BRAND["teal_border"]};
  color: {BRAND["navy"]};
}}

.ps-boundary-eval {{
  background: #FEF7E5;
  border: 1px solid #EAC885;
  color: {BRAND["navy"]};
}}

/* Signal Threshold Card */
.ps-signal-card {{
  border: 1px solid {BRAND["line"]};
  border-left: 4px solid var(--sig-accent, #C44755);
  border-radius: 10px;
  padding: 11px 14px;
  background: {BRAND["surface"]};
  margin-bottom: 9px;
}}

.ps-signal-top {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 5px;
}}

.ps-signal-name {{
  font-weight: 700;
  font-size: 0.93rem;
  color: {BRAND["navy"]};
}}

.ps-signal-meta {{
  font-size: 0.84rem;
  color: {BRAND["muted"]};
  margin-bottom: 8px;
}}

.ps-range-track {{
  height: 7px;
  background: {BRAND["surface_subtle"]};
  border-radius: 999px;
  overflow: hidden;
}}

.ps-range-fill {{
  height: 100%;
  border-radius: 999px;
}}

/* Question Card */
.ps-q-card {{
  background: {BRAND["surface"]};
  border: 1px solid {BRAND["line"]};
  border-left: 4px solid {BRAND["teal"]};
  border-radius: 11px;
  padding: 16px 18px;
  margin-bottom: 12px;
}}

.ps-q-meta {{
  font-family: {TYPOGRAPHY["mono"]};
  font-size: 0.8rem;
  font-weight: 600;
  color: {BRAND["teal_deep"]};
  margin-bottom: 6px;
}}

.ps-q-text {{
  font-size: 1.05rem;
  font-weight: 600;
  color: {BRAND["navy"]};
  line-height: 1.5;
  margin-bottom: 10px;
}}

/* Lineage Chips & Check Rows */
.ps-chip {{
  display: inline-block;
  font-family: {TYPOGRAPHY["mono"]};
  font-size: 0.8rem;
  font-weight: 600;
  padding: 3px 9px;
  margin: 2px 4px 2px 0;
  border-radius: 6px;
  background: {BRAND["surface_subtle"]};
  border: 1px solid {BRAND["line_strong"]};
  color: {BRAND["navy"]};
}}

.ps-check-row {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 9px 11px;
  border: 1px solid {BRAND["line"]};
  border-radius: 8px;
  margin-bottom: 7px;
  background: {BRAND["surface_subtle"]};
}}

.ps-check-name {{
  font-weight: 700;
  font-size: 0.88rem;
  color: {BRAND["navy"]};
}}

.ps-check-detail {{
  font-size: 0.81rem;
  color: {BRAND["muted"]};
  margin-top: 2px;
}}

.ps-footer {{
  margin-top: 22px;
  padding-top: 12px;
  border-top: 1px solid {BRAND["line"]};
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 10px;
  font-size: 0.81rem;
  color: {BRAND["muted"]};
}}

/* Hover Self-Explanation Markers */
.ps-tip {{
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 17px;
  height: 17px;
  border-radius: 999px;
  background: {BRAND["teal_soft"]};
  border: 1px solid {BRAND["teal_border"]};
  color: {BRAND["teal_deep"]};
  font-family: {TYPOGRAPHY["sans"]};
  font-size: 0.69rem;
  font-weight: 800;
  line-height: 1;
  margin-left: 6px;
  vertical-align: middle;
  cursor: help;
  position: relative;
  text-transform: none;
  letter-spacing: normal;
}}

.ps-tip:hover,
.ps-tip:focus-visible {{
  background: {BRAND["teal"]};
  color: #FFFFFF;
  border-color: {BRAND["teal_deep"]};
  outline: none;
}}

.ps-tip[data-tip]:hover::after,
.ps-tip[data-tip]:focus-visible::after {{
  content: attr(data-tip);
  position: absolute;
  top: calc(100% + 7px);
  left: 0;
  width: 245px;
  padding: 9px 11px;
  border-radius: 8px;
  background: {BRAND["navy"]};
  color: #F4F8FB;
  font-family: {TYPOGRAPHY["sans"]};
  font-size: 0.76rem;
  font-weight: 500;
  line-height: 1.42;
  white-space: normal;
  text-align: left;
  box-shadow: 0 10px 26px rgba(10, 20, 36, 0.28);
  border: 1px solid {BRAND["teal"]};
  z-index: 9999;
  pointer-events: none;
}}

.ps-tip-right[data-tip]:hover::after,
.ps-tip-right[data-tip]:focus-visible::after {{
  left: auto;
  right: 0;
}}

.ps-ask-hero {{
  background: linear-gradient(135deg, {BRAND["navy"]} 0%, {BRAND["dark_panel"]} 100%);
  color: #FFFFFF;
  border-radius: 12px;
  padding: 16px 20px;
  border-bottom: 3px solid {BRAND["teal"]};
  margin-bottom: 14px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 14px;
}}

@media print {{
  [data-testid="stSidebar"],
  [data-testid="stHeader"],
  .stButton,
  .stDownloadButton {{
    display: none !important;
  }}
  .block-container {{
    max-width: 100% !important;
    padding: 0.4rem !important;
  }}
  .ps-card, .ps-kpi-card, .ps-cmd-bar {{
    break-inside: avoid;
    box-shadow: none !important;
  }}
}}
</style>
"""


st.markdown(_build_css(), unsafe_allow_html=True)


def _label(value: str) -> str:
    return value.replace("_", " ").title()


def _tip_html(text: str, *, align_right: bool = False) -> str:
    """Return an inline self-explanation marker (`?`) with dark popover & native title."""
    cls = "ps-tip ps-tip-right" if align_right else "ps-tip"
    safe = escape(text, quote=True)
    return f'<span class="{cls}" tabindex="0" title="{safe}" data-tip="{safe}">?</span>'


def _dynamic_logo_svg(size: int = 44, uid: str = "main") -> str:
    """Dynamic Navy/Teal telemetry logo encoded as base64 SVG <img> for Streamlit 1.67."""
    bg_id = f"psBg_{uid}"
    lens_id = f"psLens_{uid}"
    svg = (
        f'<svg width="{size}" height="{size}" viewBox="0 0 64 64" '
        'xmlns="http://www.w3.org/2000/svg">'
        "<defs>"
        f'<linearGradient id="{bg_id}" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0%" stop-color="{BRAND["navy"]}"/>'
        f'<stop offset="100%" stop-color="{BRAND["dark_panel"]}"/>'
        "</linearGradient>"
        f'<linearGradient id="{lens_id}" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#38BDF8"/>'
        f'<stop offset="52%" stop-color="{BRAND["teal"]}"/>'
        '<stop offset="100%" stop-color="#16836B"/>'
        "</linearGradient>"
        "</defs>"
        f'<rect x="2" y="2" width="60" height="60" rx="14" fill="url(#{bg_id})" '
        f'stroke="{BRAND["teal"]}" stroke-width="2" stroke-opacity="0.9"/>'
        f'<circle cx="32" cy="32" r="25.5" fill="none" stroke="{BRAND["teal"]}" '
        'stroke-width="1.35" stroke-dasharray="14 8 4 8" opacity="0.58">'
        '<animateTransform attributeName="transform" type="rotate" '
        'from="0 32 32" to="360 32 32" dur="10s" repeatCount="indefinite"/>'
        "</circle>"
        '<path d="M13 21 L23 32" fill="none" stroke="#38BDF8" '
        'stroke-width="2.2" stroke-linecap="round" opacity="0.78"/>'
        f'<path d="M13 43 L23 32" fill="none" stroke="{BRAND["teal"]}" '
        'stroke-width="2.2" stroke-linecap="round" opacity="0.78"/>'
        '<path d="M41 32 L51 32" fill="none" stroke="#4ADE80" '
        'stroke-width="2.4" stroke-linecap="round" opacity="0.85"/>'
        '<circle cx="13" cy="21" r="3.4" fill="#38BDF8" stroke="#0F172A" stroke-width="1"/>'
        f'<circle cx="13" cy="43" r="3.4" fill="{BRAND["teal"]}" '
        'stroke="#0F172A" stroke-width="1"/>'
        '<circle cx="51" cy="32" r="3.6" fill="#4ADE80" stroke="#0F172A" stroke-width="1"/>'
        '<circle r="2.3" fill="#E0F7FA">'
        '<animateMotion dur="2.0s" path="M13 21 L23 32" repeatCount="indefinite"/>'
        "</circle>"
        '<circle r="2.3" fill="#A7F3D0">'
        '<animateMotion dur="2.0s" begin="0.5s" path="M13 43 L23 32" repeatCount="indefinite"/>'
        "</circle>"
        '<circle r="2.4" fill="#FFFFFF">'
        '<animateMotion dur="1.6s" begin="0.2s" path="M41 32 L51 32" repeatCount="indefinite"/>'
        "</circle>"
        f'<path d="M32 13 L46 32 L32 51 L18 32 Z" fill="url(#{lens_id})" '
        'stroke="#E9EFF6" stroke-width="1.3"/>'
        '<path d="M32 21 L39 32 L32 43 L25 32 Z" fill="#F8FBFE"/>'
        f'<circle cx="32" cy="32" r="4.2" fill="{BRAND["navy"]}">'
        '<animate attributeName="r" values="3.3;5.0;3.3" dur="1.8s" repeatCount="indefinite"/>'
        '<animate attributeName="opacity" values="1;0.65;1" dur="1.8s" repeatCount="indefinite"/>'
        "</circle>"
        '<circle cx="33.3" cy="30.7" r="1.2" fill="#38BDF8"/>'
        "</svg>"
    )
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return (
        f'<span class="ps-logo-frame" style="width:{size}px;height:{size}px;">'
        f'<img class="ps-logo-img" src="data:image/svg+xml;base64,{b64}" '
        f'width="{size}" height="{size}" alt="PipeSight Ops dynamic telemetry mark"/>'
        "</span>"
    )


_subtle_logo_svg = _dynamic_logo_svg


def _badge_html(text: str, fg: str, bg: str, border: str, *, dot: bool = True) -> str:
    dot_html = (
        f'<span class="ps-badge-dot" style="background:{fg};"></span>' if dot else ""
    )
    return (
        f'<span class="ps-badge" style="color:{fg};background:{bg};'
        f'border-color:{border};">{dot_html}{escape(text)}</span>'
    )


def _status_badge(status: EventStatus) -> str:
    tok = STATUS_TOKENS[status]
    return _badge_html(tok["label"], tok["fg"], tok["bg"], tok["border"])


def _severity_badge(severity: Severity) -> str:
    tok = SEVERITY_TOKENS[severity]
    return _badge_html(severity.value.upper(), tok["fg"], tok["bg"], tok["border"], dot=False)


def _is_abnormal(signal: DataQualitySignal) -> bool:
    return (
        signal.expected_min is not None and signal.observed_value < signal.expected_min
    ) or (
        signal.expected_max is not None and signal.observed_value > signal.expected_max
    )


def _walk(graph, node_id: str, *, reverse: bool) -> set[str]:
    adjacent = graph.predecessors if reverse else graph.successors
    found: set[str] = set()
    stack = list(adjacent(node_id))
    while stack:
        current = stack.pop()
        if current not in found:
            found.add(current)
            stack.extend(adjacent(current))
    return found


def _relations(scenario: PipelineScenario, selected_id: str) -> tuple[list[str], list[str]]:
    graph = scenario.dependency_graph()
    return (
        sorted(_walk(graph, selected_id, reverse=True)),
        sorted(_walk(graph, selected_id, reverse=False)),
    )


@st.cache_data(show_spinner=False, ttl=3600, max_entries=64)
def _load_scenario_bundle(
    seed: int,
    fault_value: str,
    topology_value: str,
    board_dpi: int = 130,
) -> dict[str, Any]:
    scenario = build_scenario(
        seed=seed,
        fault_type=FaultType(fault_value),
        topology=TopologyType(topology_value),
    )
    report = validate_scenario(scenario)
    truth = derive_ground_truth(scenario)
    questions = build_questions(scenario)
    package_dir = (
        Path(tempfile.gettempdir())
        / "pipesight_ops_studio"
        / f"{scenario.scenario_id.lower()}_d{board_dpi}"
    )
    package_meta = build_task_package(scenario, package_dir, dpi=board_dpi)

    artifact_files: dict[str, bytes] = {}
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for file_path in sorted(package_dir.iterdir()):
            if file_path.is_file():
                raw = file_path.read_bytes()
                artifact_files[file_path.name] = raw
                archive.writestr(file_path.name, raw)

    return {
        "scenario": scenario,
        "report": report,
        "truth": truth,
        "questions": questions,
        "package_meta": package_meta,
        "artifact_files": artifact_files,
        "zip_bytes": zip_buffer.getvalue(),
        "board_dpi": board_dpi,
    }


@st.cache_data(show_spinner=False, ttl=3600, max_entries=32)
def _load_twin_case_boards(
    seed: int,
    topology_value: str,
    case_index: int,
    board_dpi: int = 130,
) -> dict[str, bytes]:
    topology = TopologyType(topology_value)
    cases = build_twin_suite(seed=seed, topology=topology)
    case = cases[case_index]
    twin_dir = (
        Path(tempfile.gettempdir())
        / "pipesight_ops_twins_single"
        / f"{case.twin_id.lower()}_d{board_dpi}"
    )
    twin_dir.mkdir(parents=True, exist_ok=True)
    base_path = twin_dir / "baseline.png"
    var_path = twin_dir / "variant.png"
    render_incident_board(case.baseline_scenario, base_path, dpi=board_dpi)
    render_incident_board(case.variant_scenario, var_path, dpi=board_dpi)
    return {
        "baseline": base_path.read_bytes(),
        "variant": var_path.read_bytes(),
    }


@st.cache_data(show_spinner=False, ttl=3600, max_entries=16)
def _load_twin_zip(seed: int, topology_value: str) -> bytes:
    topology = TopologyType(topology_value)
    twin_dir = (
        Path(tempfile.gettempdir())
        / "pipesight_ops_twins"
        / f"{topology.value}_{seed:06d}"
    )
    build_twin_suite_package(twin_dir, seed=seed, topology=topology)
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for file_path in sorted(twin_dir.rglob("*")):
            if file_path.is_file():
                archive.write(file_path, arcname=str(file_path.relative_to(twin_dir)))
    return zip_buffer.getvalue()


def _signal_card_html(signal: DataQualitySignal) -> str:
    abnormal = _is_abnormal(signal)
    tok = SEVERITY_TOKENS[signal.severity]
    status_pill = _badge_html(
        f"{signal.severity.value.upper()} · {'BREACHED' if abnormal else 'NORMAL'}",
        tok["fg"],
        tok["bg"],
        tok["border"],
        dot=False,
    )
    bounds_parts = []
    if signal.expected_min is not None:
        bounds_parts.append(f"min {signal.expected_min:g}")
    if signal.expected_max is not None:
        bounds_parts.append(f"max {signal.expected_max:g}")
    bounds_text = " – ".join(bounds_parts) if bounds_parts else "unspecified"

    if signal.expected_max is not None and signal.expected_max > 0:
        ratio = min(1.0, max(0.08, signal.observed_value / (signal.expected_max * 1.4)))
    elif signal.expected_min is not None and signal.expected_min > 0:
        ratio = min(1.0, max(0.08, signal.observed_value / signal.expected_min))
    else:
        ratio = 0.5
    fill_color = (
        STATUS_TOKENS[EventStatus.FAILED]["accent"]
        if abnormal
        else STATUS_TOKENS[EventStatus.SUCCESS]["accent"]
    )

    return (
        f'<div class="ps-signal-card" style="--sig-accent:{fill_color};">'
        f'<div class="ps-signal-top">'
        f'<span class="ps-signal-name">{escape(_label(signal.metric.value))} '
        f'<span style="color:{BRAND["muted"]};font-weight:500;">'
        f'· {escape(signal.node_id)}</span></span>'
        f'{status_pill}</div>'
        f'<div class="ps-signal-meta">'
        f'Observed <b>{signal.observed_value:g} {escape(signal.unit)}</b>'
        f' &nbsp;|&nbsp; Expected: {escape(bounds_text)}'
        f' &nbsp;|&nbsp; <code>{escape(signal.signal_id)}</code></div>'
        f'<div class="ps-range-track">'
        f'<div class="ps-range-fill" style="width:{ratio * 100:.1f}%;'
        f'background:{fill_color};"></div></div></div>'
    )


def _question_json_schema(question: dict, scenario: PipelineScenario) -> dict[str, Any]:
    answer_type = question["answer_type"]
    node_ids = [node.node_id for node in scenario.nodes]
    if answer_type == "node_id_list":
        answer_schema: dict[str, Any] = {
            "type": "array",
            "items": {"type": "string", "enum": node_ids},
            "uniqueItems": True,
        }
    elif answer_type == "node_id":
        answer_schema = {"type": "string", "enum": node_ids}
    elif answer_type == "status":
        answer_schema = {
            "type": "string",
            "enum": [status.value for status in EventStatus],
        }
    else:
        answer_schema = {
            "type": "string",
            "enum": [fault.value for fault in FaultType],
        }

    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
        "additionalProperties": False,
        "required": ["question_id", "abstain", "answer"],
        "properties": {
            "question_id": {"type": "string", "const": question["question_id"]},
            "abstain": {"type": "boolean"},
            "answer": {
                "anyOf": [
                    answer_schema,
                    {"type": "null"},
                ]
            },
            "rationale": {"type": "string"},
        },
    }


def _expected_answer(question_id: str, truth: dict, scenario: PipelineScenario) -> Any:
    if question_id == "Q_ROOT_CAUSE":
        return truth["root_cause_node_id"]
    if question_id == "Q_FAILURE_MECHANISM":
        return truth["fault_type"]
    if question_id == "Q_AFFECTED_NODES":
        return sorted(truth["affected_node_ids"])
    if question_id == "Q_EXECUTION_STATUS":
        event = next(
            item
            for item in scenario.execution_events
            if item.node_id == truth["root_cause_node_id"]
        )
        return event.status.value
    if question_id == "Q_IMPACTED_CONSUMERS":
        return sorted(truth["impacted_consumers"])
    return None


def _apply_preset(seed: int, fault: FaultType, topology: TopologyType, label: str) -> None:
    st.session_state.scenario_seed = seed
    st.session_state.scenario_fault = fault
    st.session_state.scenario_topology = topology
    st.session_state.model_submissions = {}
    st.session_state.pop("selected_node", None)
    st.toast(f"Loaded scenario: {label} (Seed {seed})")


def _randomize_seed() -> None:
    new_seed = random.randint(100, 99999)
    st.session_state.scenario_seed = new_seed
    st.session_state.model_submissions = {}
    st.session_state.pop("selected_node", None)
    st.toast(f"Generated deterministic scenario for Seed {new_seed}")


def _clear_workbench_cache() -> None:
    st.cache_data.clear()
    st.toast("Cleared cached boards and twin packages.")


def _warm_preset_cache(board_dpi: int) -> None:
    for _, p_seed, p_fault, p_topo in PRESET_SCENARIOS:
        _load_scenario_bundle(p_seed, p_fault.value, p_topo.value, board_dpi)
    st.toast(f"Warmed {len(PRESET_SCENARIOS)} preset scenario bundles at {board_dpi} DPI.")


def _set_workspace_view(view_id: str) -> None:
    st.session_state["active_workspace_view"] = view_id


def _render_sidebar() -> tuple[int, str, str, int]:
    with st.sidebar:
        st.html(
            f'<div class="ps-brand">{_dynamic_logo_svg(44, uid="side")}'
            f'<div><div class="ps-brand-name">{PRODUCT_NAME}</div>'
            f'<div class="ps-brand-sub">Visual Benchmark Studio · v{__version__}</div>'
            f'</div></div>',
            unsafe_allow_javascript=True,
        )

        if "scenario_seed" not in st.session_state:
            st.session_state.scenario_seed = 42
        if "scenario_fault" not in st.session_state:
            st.session_state.scenario_fault = FaultType.INGESTION_FAILURE
        if "scenario_topology" not in st.session_state:
            st.session_state.scenario_topology = TopologyType.LINEAR
        if "board_dpi" not in st.session_state:
            st.session_state.board_dpi = 130

        st.html('<div class="ps-rail-label">Scenario Builder</div>')
        fault = st.selectbox(
            "Incident fault category",
            list(FaultType),
            format_func=lambda item: _label(item.value),
            key="scenario_fault",
            help="Select the root-cause failure mechanism injected into the synthetic pipeline.",
        )
        topology = st.selectbox(
            "Pipeline topology",
            list(TopologyType),
            format_func=lambda item: _label(item.value),
            key="scenario_topology",
            help="Linear chain, 2-way branching fan-out, or multi-source join convergence.",
        )
        seed = st.number_input(
            "Deterministic seed",
            min_value=0,
            max_value=999999,
            step=1,
            key="scenario_seed",
            help="Identical fault + topology + seed always yields bit-for-bit identical evidence.",
        )
        st.button(
            "Randomize Seed",
            width="stretch",
            on_click=_randomize_seed,
            help="Generate a new reproducible random scenario seed.",
        )

        st.html('<div class="ps-rail-label">Quick Matrix Presets</div>')
        for idx, (label, p_seed, p_fault, p_topo) in enumerate(PRESET_SCENARIOS):
            st.button(
                label,
                key=f"preset_{idx}",
                width="stretch",
                on_click=_apply_preset,
                args=(p_seed, p_fault, p_topo, label),
            )

        st.divider()
        st.html('<div class="ps-rail-label">Cache &amp; Render Speed</div>')
        board_dpi = st.radio(
            "Board Render Mode",
            [130, 220],
            format_func=lambda d: (
                "Fast Interactive (130 DPI)" if d == 130 else "Hi-Res Export (220 DPI)"
            ),
            key="board_dpi",
            help=(
                "130 DPI renders ~3x faster in interactive tabs; 220 DPI renders full "
                "3300x2200 benchmark resolution. Results are cached for 60 min (up to 64 boards)."
            ),
        )
        st.button(
            "Warm All 4 Presets",
            width="stretch",
            key="warm_presets_btn",
            on_click=_warm_preset_cache,
            args=(int(board_dpi),),
            help="Pre-render and cache all 4 Quick Presets for instant zero-lag switching.",
        )

        u_col1, u_col2 = st.columns(2, gap="small")
        u_col1.button(
            "Clear Cache",
            width="stretch",
            on_click=_clear_workbench_cache,
            help="Evict cached PNG boards and twin ZIP bundles from memory.",
        )
        if u_col2.button(
            "Print Page",
            width="stretch",
            help="Open browser print / Save as PDF dialog for the current workspace.",
        ):
            st.html("<script>window.print();</script>", unsafe_allow_javascript=True)

        st.html(
            '<div class="ps-rail-spec">'
            '<b>Deterministic Benchmark Factory</b><br>'
            f'Active Seed: <code>{int(seed)}</code> · Cache: <code>{int(board_dpi)} DPI</code><br>'
            'Synthetic data only · No live pipeline access.<br>'
            'Model-facing &amp; evaluator views are isolated.'
            '</div>'
        )

    return int(seed), fault.value, topology.value, int(board_dpi)


def _render_command_header(bundle: dict[str, Any]) -> None:
    scenario: PipelineScenario = bundle["scenario"]
    report = bundle["report"]
    visual_ok = bundle["package_meta"]["validation"]["visual_answerability"]["passed"]

    ok_tok = STATUS_TOKENS[EventStatus.SUCCESS]
    fail_tok = STATUS_TOKENS[EventStatus.FAILED]

    val_badge = _badge_html(
        f"VALIDATION {report.passed_checks}/{report.total_checks}",
        ok_tok["fg"] if report.passed else fail_tok["fg"],
        ok_tok["bg"] if report.passed else fail_tok["bg"],
        ok_tok["border"] if report.passed else fail_tok["border"],
    )
    vis_badge = _badge_html(
        "VISUAL CONTRACT PASS" if visual_ok else "VISUAL CONTRACT FAIL",
        BRAND["teal_deep"] if visual_ok else fail_tok["fg"],
        BRAND["teal_soft"] if visual_ok else fail_tok["bg"],
        BRAND["teal_border"] if visual_ok else fail_tok["border"],
    )
    root_badge = _badge_html(
        f"TARGET: {scenario.fault.target_node_id}",
        fail_tok["fg"],
        fail_tok["bg"],
        fail_tok["border"],
    )

    st.html(
        f'<div class="ps-cmd-bar">'
        f'<div class="ps-cmd-left">{_dynamic_logo_svg(52, uid="hero")}'
        f'<div>'
        f'<div class="ps-cmd-crumb">PipeSight Ops &nbsp;/&nbsp; '
        f'We don\'t just test what AI sees. We test how AI reasons.</div>'
        f'<div class="ps-cmd-title-row">'
        f'<h1 class="ps-cmd-title">{escape(_label(scenario.fault.fault_type.value))}</h1>'
        f'<span class="ps-mono-id">{escape(scenario.scenario_id)}</span>'
        f'</div>'
        f'<div class="ps-cmd-sub">'
        f'{escape(_label(scenario.topology.value))} Topology &nbsp;·&nbsp; '
        f'Seed {scenario.seed} &nbsp;·&nbsp; {escape(scenario.fault.description)}'
        f'</div></div></div>'
        f'<div class="ps-cmd-badges">{root_badge}{vis_badge}{val_badge}</div>'
        f'</div>',
        unsafe_allow_javascript=True,
    )


def _render_kpi_strip(bundle: dict[str, Any]) -> None:
    scenario: PipelineScenario = bundle["scenario"]
    truth = bundle["truth"]
    report = bundle["report"]
    visual_checks = bundle["package_meta"]["validation"]["visual_answerability"]["checks"]
    total_audit = report.total_checks + len(visual_checks)
    passed_audit = report.passed_checks + sum(1 for item in visual_checks if item["passed"])

    root_event = next(
        (ev for ev in scenario.execution_events if ev.node_id == scenario.fault.target_node_id),
        None,
    )
    root_status = root_event.status if root_event else EventStatus.FAILED
    abnormal_count = sum(1 for sig in scenario.data_quality_signals if _is_abnormal(sig))
    affected_count = len(truth["affected_node_ids"])
    total_nodes = len(scenario.nodes)
    pct_affected = round((affected_count / max(total_nodes, 1)) * 100)

    cards = [
        (
            "Blast Radius",
            f"{affected_count} / {total_nodes} nodes",
            f"{pct_affected}% of pipeline impacted",
            STATUS_TOKENS[EventStatus.BLOCKED]["accent"],
            "How many downstream datasets and dashboards were blocked or degraded by this fault.",
            False,
        ),
        (
            "Root Cause Node",
            scenario.fault.target_node_id,
            f"Final status: {root_status.value.upper()}",
            STATUS_TOKENS[root_status]["accent"],
            "The exact pipeline stage where the synthetic failure originated before spreading.",
            False,
        ),
        (
            "Data Health",
            f"{len(scenario.data_quality_signals)} signals",
            f"{abnormal_count} threshold breach{'es' if abnormal_count != 1 else ''}",
            STATUS_TOKENS[EventStatus.FAILED]["accent"]
            if abnormal_count
            else STATUS_TOKENS[EventStatus.SUCCESS]["accent"],
            "Row-count, null-rate, freshness, or schema-version telemetry against SLA bounds.",
            False,
        ),
        (
            "Consumer Exposure",
            f"{len(truth['impacted_consumers'])} impacted",
            f"{len(scenario.business_impacts)} SLA alert(s)",
            BRAND["teal"],
            "Business dashboards or downstream reports receiving stale, incomplete, or bad data.",
            False,
        ),
        (
            "Audit Gate",
            f"{passed_audit} / {total_audit} pass",
            "Scenario + Visual Contract",
            STATUS_TOKENS[EventStatus.SUCCESS]["accent"]
            if passed_audit == total_audit
            else STATUS_TOKENS[EventStatus.FAILED]["accent"],
            "Causal + visual-answerability gate proving the board image contains the answer.",
            True,
        ),
    ]

    html_cards = "".join(
        f'<div class="ps-kpi-card" style="--kpi-accent:{accent};">'
        f'<div class="ps-kpi-label">{escape(label)}{_tip_html(tip, align_right=align_r)}</div>'
        f'<div class="ps-kpi-value">{escape(value)}</div>'
        f'<div class="ps-kpi-sub">{escape(sub)}</div></div>'
        for label, value, sub, accent, tip, align_r in cards
    )
    st.html(f'<div class="ps-kpi-grid">{html_cards}</div>', unsafe_allow_javascript=True)


def _focus_node(node_id: str) -> None:
    st.session_state["selected_node"] = node_id


def _step_replay(key: str, options: list[str], delta: int | None) -> None:
    if delta is None:
        st.session_state[key] = options[-1]
        return
    current = st.session_state.get(key, options[-1])
    idx = options.index(current) if current in options else len(options) - 1
    next_idx = max(0, min(len(options) - 1, idx + delta))
    st.session_state[key] = options[next_idx]


def _render_incident_workbench(bundle: dict[str, Any]) -> None:
    scenario: PipelineScenario = bundle["scenario"]
    truth = bundle["truth"]
    report = bundle["report"]
    nodes = {node.node_id: node for node in scenario.nodes}
    events = {event.node_id: event for event in scenario.execution_events}
    ordered_events = sorted(
        scenario.execution_events,
        key=lambda ev: (ev.started_at, ev.event_id),
    )
    affected_ids = set(truth["affected_node_ids"])

    if (
        "selected_node" not in st.session_state
        or st.session_state["selected_node"] not in nodes
    ):
        st.session_state["selected_node"] = scenario.fault.target_node_id

    view_live, view_board = st.tabs([
        "Interactive Pipeline Canvas & Synchronized Explorer",
        "Full-Resolution Benchmark Board (PNG Artifact)",
    ])

    with view_board:
        active_dpi = int(bundle.get("board_dpi", 130))
        px_w, px_h = 15 * active_dpi, 10 * active_dpi
        st.image(
            bundle["artifact_files"]["incident_board.png"],
            width="stretch",
            caption=(
                f"{scenario.scenario_id} · Deterministic 4-panel model-facing artifact "
                f"({px_w}×{px_h} px, {active_dpi} DPI)"
            ),
        )

    with view_live:
        step_options = [
            f"Step {idx:02d} · {ev.node_id}" for idx, ev in enumerate(ordered_events, start=1)
        ] + ["Final State (All Events)"]
        replay_key = f"replay_{scenario.scenario_id}"
        if replay_key not in st.session_state or st.session_state[replay_key] not in step_options:
            st.session_state[replay_key] = step_options[-1]

        replay_col, btn_prev, btn_next, btn_final = st.columns(
            [2.8, 0.55, 0.55, 0.6], vertical_alignment="bottom"
        )
        with replay_col:
            replay_stage = st.select_slider(
                "Dynamic Execution Replay (step through chronological propagation)",
                options=step_options,
                key=replay_key,
                help=(
                    "Scrub or step chronologically through pipeline execution events to watch "
                    "how the root fault cascades downstream."
                ),
            )
        btn_prev.button(
            "◀ Prev",
            width="stretch",
            key=f"prev_{scenario.scenario_id}",
            on_click=_step_replay,
            args=(replay_key, step_options, -1),
        )
        btn_next.button(
            "Next ▶",
            width="stretch",
            key=f"next_{scenario.scenario_id}",
            on_click=_step_replay,
            args=(replay_key, step_options, 1),
        )
        btn_final.button(
            "Final",
            width="stretch",
            key=f"final_{scenario.scenario_id}",
            on_click=_step_replay,
            args=(replay_key, step_options, None),
        )
        status_overrides: dict[str, EventStatus] | None = None
        if replay_stage != "Final State (All Events)":
            cutoff_idx = step_options.index(replay_stage) + 1
            status_overrides = {}
            for idx, ev in enumerate(ordered_events, start=1):
                status_overrides[ev.node_id] = (
                    ev.status if idx <= cutoff_idx else EventStatus.RUNNING
                )

        clicked_node = render_interactive_pipeline_canvas(
            scenario,
            affected_ids,
            st.session_state["selected_node"],
            key=f"canvas_{scenario.scenario_id}",
            status_overrides=status_overrides,
        )
        if (
            clicked_node
            and clicked_node in nodes
            and clicked_node != st.session_state["selected_node"]
        ):
            st.session_state["selected_node"] = clicked_node

        st.html('<div style="height:10px;"></div>')

        left, right = st.columns([1.25, 1], gap="large")
        with left:
            sel_col, btn_col = st.columns([2.2, 1], vertical_alignment="bottom")
            selected_id = sel_col.selectbox(
                "Synchronized Evidence Explorer — Focus Node",
                list(nodes),
                format_func=lambda nid: (
                    f"{nodes[nid].name} ({nid}) · "
                    f"{events[nid].status.value.upper() if nid in events else 'N/A'}"
                    f"{'  ★ Root Cause' if nid == scenario.fault.target_node_id else ''}"
                ),
                key="selected_node",
            )
            btn_col.button(
                "Focus Root Cause",
                width="stretch",
                on_click=_focus_node,
                args=(scenario.fault.target_node_id,),
                help="Jump inspector focus directly to the failing root-cause node.",
            )

            node = nodes[selected_id]
            event = events.get(selected_id)
            upstream, downstream = _relations(scenario, selected_id)
            signals = [s for s in scenario.data_quality_signals if s.node_id == selected_id]
            impacts = [i for i in scenario.business_impacts if i.consumer_node_id == selected_id]

            status_badge = _status_badge(event.status) if event else ""
            fail_tok = STATUS_TOKENS[EventStatus.FAILED]
            root_pill = (
                _badge_html(
                    "ROOT CAUSE TARGET",
                    fail_tok["fg"],
                    fail_tok["bg"],
                    fail_tok["border"],
                )
                if selected_id == scenario.fault.target_node_id
                else ""
            )
            up_chips = (
                "".join(f'<span class="ps-chip">{escape(nid)}</span>' for nid in upstream)
                if upstream
                else (
                    f'<span style="color:{BRAND["muted"]};font-size:0.86rem;">'
                    "None (Entry source)</span>"
                )
            )
            down_chips = (
                "".join(f'<span class="ps-chip">{escape(nid)}</span>' for nid in downstream)
                if downstream
                else (
                    f'<span style="color:{BRAND["muted"]};font-size:0.86rem;">'
                    "None (Terminal consumer)</span>"
                )
            )
            duration_str = "N/A"
            if event and event.ended_at:
                mins = (event.ended_at - event.started_at).total_seconds() / 60
                duration_str = f"{mins:g} min"

            st.html(
                f'<div class="ps-card">'
                f'<div class="ps-card-head">'
                f'<div><span class="ps-card-title">{escape(node.name)}</span> '
                f'<span class="ps-mono-id-dark">{escape(node.node_id)}</span></div>'
                f'<div style="display:flex;gap:6px;flex-wrap:wrap;">'
                f'{root_pill}{status_badge}</div>'
                f'</div>'
                f'<div style="display:grid;grid-template-columns:'
                f'repeat(auto-fit,minmax(115px,1fr));gap:10px;margin-bottom:12px;'
                f'font-size:0.88rem;">'
                f'<div><span style="color:{BRAND["muted"]};font-size:0.78rem;">Type</span><br>'
                f'<b>{escape(_label(node.node_type.value))}</b></div>'
                f'<div><span style="color:{BRAND["muted"]};font-size:0.78rem;">System</span><br>'
                f'<b>{escape(node.system)}</b></div>'
                f'<div><span style="color:{BRAND["muted"]};font-size:0.78rem;">Policy</span><br>'
                f'<b>{escape(_label(node.dependency_policy.value))}</b></div>'
                f'<div><span style="color:{BRAND["muted"]};font-size:0.78rem;">Duration</span>'
                f'<br><b>{escape(duration_str)}</b></div>'
                f'</div>'
                f'<div style="margin-bottom:8px;">'
                f'<div style="font-size:0.75rem;font-weight:700;color:{BRAND["muted"]};'
                f'text-transform:uppercase;margin-bottom:4px;">'
                f'Upstream Dependencies ({len(upstream)})</div>{up_chips}</div>'
                f'<div style="margin-bottom:10px;">'
                f'<div style="font-size:0.75rem;font-weight:700;color:{BRAND["muted"]};'
                f'text-transform:uppercase;margin-bottom:4px;">'
                f'Downstream Dependents ({len(downstream)})</div>{down_chips}</div>'
                f'<div style="background:{BRAND["surface_subtle"]};'
                f'border:1px solid {BRAND["line"]};border-radius:8px;padding:9px 12px;'
                f'font-size:0.88rem;">'
                f'<span style="color:{BRAND["muted"]};font-weight:600;">Execution outcome:</span> '
                f'{escape(event.message) if event else "No execution event recorded."}'
                f'</div></div>'
            )

            st.markdown(f"**Data-Health Signals on `{selected_id}`** ({len(signals)})")
            if signals:
                st.html(
                    "".join(_signal_card_html(sig) for sig in signals),
                    unsafe_allow_javascript=True,
                )
            else:
                st.info("No data-quality signals are attached directly to this node.")

            if impacts:
                st.markdown(f"**Business Impact Exposure** ({len(impacts)})")
                impact_html = []
                for imp in impacts:
                    sev_badge = _severity_badge(imp.severity)
                    impact_html.append(
                        f'<div class="ps-check-row">'
                        f'<div><div class="ps-check-name">{escape(imp.affected_asset)} · '
                        f'{escape(_label(imp.impact_type.value))}</div>'
                        f'<div class="ps-check-detail">{escape(imp.description)}</div></div>'
                        f'{sev_badge}</div>'
                    )
                st.html("".join(impact_html))

        with right:
            rows = [
                ("Fault ID", f"<code>{escape(scenario.fault.fault_id)}</code>"),
                ("Fault Mechanism", escape(_label(scenario.fault.fault_type.value))),
                ("Topology", escape(_label(scenario.topology.value))),
                ("Root-Cause Target", f"<code>{escape(scenario.fault.target_node_id)}</code>"),
                ("Affected Nodes", f"{len(truth['affected_node_ids'])} of {len(scenario.nodes)}"),
                (
                    "Impacted Consumers",
                    ", ".join(f"<code>{escape(c)}</code>" for c in truth["impacted_consumers"])
                    or "None",
                ),
                ("Validation Checks", f"{report.passed_checks} / {report.total_checks} passed"),
            ]
            table_rows = "".join(
                f'<tr><td class="ps-kv-key">{k}</td><td class="ps-kv-val">{v}</td></tr>'
                for k, v in rows
            )
            brief_tip = _tip_html(
                "Ground-truth metadata generated deterministically alongside the incident graph.",
                align_right=True,
            )
            gate_tip = _tip_html(
                "Automated invariants verifying causal consistency, bounds, and oracle accuracy.",
                align_right=True,
            )
            st.html(
                f'<div class="ps-card">'
                f'<div class="ps-card-head">'
                f'<span class="ps-card-title">Incident Brief{brief_tip}</span>'
                f'<span class="ps-card-sub">Scenario summary</span>'
                f'</div>'
                f'<table class="ps-kv-table">{table_rows}</table>'
                f'</div>'
            )
            checks_html = []
            for check in report.checks:
                tok = STATUS_TOKENS[EventStatus.SUCCESS if check.passed else EventStatus.FAILED]
                badge = _badge_html(
                    "PASS" if check.passed else "FAIL",
                    tok["fg"],
                    tok["bg"],
                    tok["border"],
                    dot=False,
                )
                checks_html.append(
                    f'<div class="ps-check-row"><div><div class="ps-check-name">'
                    f'{escape(_label(check.name))}</div>'
                    f'<div class="ps-check-detail">{escape(check.details)}</div></div>'
                    f'{badge}</div>'
                )
            st.html(
                f'<div class="ps-card">'
                f'<div class="ps-card-head">'
                f'<span class="ps-card-title">Validation Gate{gate_tip}</span>'
                f'<span class="ps-card-sub">{report.passed_checks}/{report.total_checks} checks'
                f'</span></div>{"".join(checks_html)}</div>'
            )


def _render_model_facing_task(bundle: dict[str, Any]) -> None:
    scenario: PipelineScenario = bundle["scenario"]
    questions: list[dict] = bundle["questions"]

    if "model_submissions" not in st.session_state:
        st.session_state.model_submissions = {}
    submissions: dict[str, dict[str, Any]] = st.session_state.model_submissions

    st.html(
        '<div class="ps-boundary ps-boundary-model">'
        '<div><b>MODEL-FACING WORKSPACE</b> · Displays only the rendered incident board, '
        'question prompt, permitted evidence panel reference, and response JSON schema. '
        '<b>No reference answers or oracle keys are present here.</b></div>'
        f'<span class="ps-mono-id-dark">{len(submissions)}/{len(questions)} submitted</span>'
        '</div>'
    )

    left, right = st.columns([1.15, 1.35], gap="large")
    with left:
        q_labels = []
        for idx, q in enumerate(questions, start=1):
            key = f"{scenario.scenario_id}:{q['question_id']}"
            status_tag = "Submitted" if key in submissions else "Pending"
            q_labels.append(f"{idx:02d} · {_label(q['capability'])}  [{status_tag}]")

        chosen_label = st.radio(
            "Select Benchmark Question",
            q_labels,
            key=f"model_q_select_{scenario.scenario_id}",
        )
        question = questions[q_labels.index(chosen_label)]
        schema = _question_json_schema(question, scenario)

        st.html(
            f'<div class="ps-q-card">'
            f'<div class="ps-q-meta">{escape(question["question_id"])} &nbsp;·&nbsp; '
            f'Permitted panel: {escape(_label(question["evidence_panel"]))}</div>'
            f'<div class="ps-q-text">{escape(question["question"])}</div>'
            f'</div>'
        )

        with st.form(f"model_form_{scenario.scenario_id}_{question['question_id']}"):
            abstain = st.checkbox(
                "Abstain (insufficient visual evidence on the board)",
                key=f"abstain_{scenario.scenario_id}_{question['question_id']}",
            )
            node_ids = [n.node_id for n in scenario.nodes]
            node_names = {n.node_id: n.name for n in scenario.nodes}
            ans_type = question["answer_type"]
            w_key = f"model_ans_{scenario.scenario_id}_{question['question_id']}"
            if ans_type == "node_id":
                raw_answer: Any = st.selectbox(
                    "Node identifier",
                    node_ids,
                    format_func=lambda nid: f"{node_names[nid]} ({nid})",
                    key=w_key,
                )
            elif ans_type == "node_id_list":
                raw_answer = st.multiselect(
                    "Node identifiers",
                    node_ids,
                    format_func=lambda nid: f"{node_names[nid]} ({nid})",
                    key=w_key,
                )
            elif ans_type == "status":
                raw_answer = st.selectbox(
                    "Execution status",
                    [status.value for status in EventStatus],
                    format_func=_label,
                    key=w_key,
                )
            else:
                raw_answer = st.selectbox(
                    "Fault mechanism",
                    [fault.value for fault in FaultType],
                    format_func=_label,
                    key=w_key,
                )
            rationale = st.text_input(
                "Evidence-grounded rationale (optional)",
                key=f"rat_{scenario.scenario_id}_{question['question_id']}",
            )
            submit = st.form_submit_button(
                "Validate Schema & Submit Response",
                type="primary",
                width="stretch",
            )

        if submit:
            payload = {
                "question_id": question["question_id"],
                "abstain": bool(abstain),
                "answer": None if abstain else (
                    sorted(raw_answer) if ans_type == "node_id_list" else raw_answer
                ),
                "rationale": rationale.strip(),
            }
            try:
                jsonschema.validate(instance=payload, schema=schema)
                submissions[f"{scenario.scenario_id}:{question['question_id']}"] = payload
                st.toast("Response validated against JSON Schema and recorded.")
                st.rerun()
            except jsonschema.ValidationError as exc:
                st.error(f"Schema validation failed: {exc.message}")

        sub_key = f"{scenario.scenario_id}:{question['question_id']}"
        if sub_key in submissions:
            st.success(
                "Response schema-validated and recorded. Switch to **Evaluator Workspace** "
                "to score against the independent oracle."
            )
            st.json(submissions[sub_key])

    with right:
        st.markdown("**Permitted Visual Evidence (`incident_board.png`)**")
        st.image(bundle["artifact_files"]["incident_board.png"], width="stretch")
        with st.expander("Expected Response JSON Schema (Draft 2020-12)", expanded=False):
            st.code(json.dumps(schema, indent=2), language="json")


def _reset_submissions() -> None:
    st.session_state.model_submissions = {}
    st.toast("Cleared submitted model responses.")


def _render_evaluator_workspace(bundle: dict[str, Any]) -> None:
    scenario: PipelineScenario = bundle["scenario"]
    truth = bundle["truth"]
    questions: list[dict] = bundle["questions"]
    report = bundle["report"]
    visual_audit = bundle["package_meta"]["validation"]["visual_answerability"]
    submissions: dict[str, dict[str, Any]] = st.session_state.get("model_submissions", {})

    st.html(
        '<div class="ps-boundary ps-boundary-eval">'
        '<div><b>EVALUATOR-ONLY WORKSPACE</b> · Contains independent oracle ground truth, '
        'evidence-grounding checks, and validation reports. '
        'Keep isolated from evaluated models.</div>'
        '</div>'
    )

    eval_rows: list[dict[str, Any]] = []
    matched = 0
    tested = 0
    for q in questions:
        qid = q["question_id"]
        expected = _expected_answer(qid, truth, scenario)
        sub = submissions.get(f"{scenario.scenario_id}:{qid}")
        if sub is None:
            verdict = "NOT SUBMITTED"
            submitted_disp = "—"
        else:
            tested += 1
            if sub.get("abstain"):
                verdict = "ABSTAINED"
                submitted_disp = "ABSTAIN"
            else:
                ans = sub.get("answer")
                is_match = (
                    sorted(ans) == sorted(expected)
                    if q["answer_type"] == "node_id_list" and isinstance(ans, list)
                    else str(ans).lower() == str(expected).lower()
                )
                if is_match:
                    matched += 1
                verdict = "MATCHED" if is_match else "MISMATCH"
                submitted_disp = json.dumps(ans)
        eval_rows.append(
            {
                "Question ID": qid,
                "Capability": _label(q["capability"]),
                "Evidence Panel": _label(q["evidence_panel"]),
                "Submitted Answer": submitted_disp,
                "Independent Oracle": json.dumps(expected),
                "Verdict": verdict,
            }
        )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Questions Tested", f"{tested} / {len(questions)}")
    m2.metric("Oracle Matches", f"{matched} / {tested}" if tested else "0 / 0")
    m3.metric(
        "Scenario Validation",
        f"{report.passed_checks}/{report.total_checks} PASS" if report.passed else "FAIL",
    )
    m4.metric(
        "Visual Contract",
        "PASS" if visual_audit["passed"] else "FAIL",
    )

    st.markdown("**Independent Scoring & Evidence-Grounding Matrix**")
    st.dataframe(eval_rows, width="stretch", hide_index=True)

    act_col1, act_col2 = st.columns([1, 3])
    act_col1.button("Clear Model Submissions", width="stretch", on_click=_reset_submissions)
    with act_col2:
        st.caption(
            "Submit answers in the **Model-Facing Task** tab to score them independently here."
        )

    with st.expander("Question-to-Evidence Panel Spotlight", expanded=False):
        q_pick = st.selectbox(
            "Inspect visual evidence grounding for question",
            questions,
            format_func=lambda item: f"{item['question_id']} · {_label(item['capability'])}",
            key=f"spotlight_{scenario.scenario_id}",
        )
        refs_chips = "".join(
            f'<span class="ps-chip">{escape(ref)}</span>'
            for ref in q_pick.get("evidence_refs", [])
        ) or f'<span style="color:{BRAND["muted"]};">None</span>'
        st.html(
            f'<div class="ps-card">'
            f'<div class="ps-card-head">'
            f'<span class="ps-card-title">{escape(q_pick["question_id"])}</span>'
            f'<span class="ps-mono-id-dark">Panel: {escape(_label(q_pick["evidence_panel"]))}'
            f'</span></div>'
            f'<div style="margin-bottom:8px;font-size:0.9rem;">'
            f'<b>Answerability contract:</b> {escape(_label(q_pick["answerability"]))}</div>'
            f'<div style="font-size:0.86rem;"><b>Grounded evidence references:</b><br>'
            f'{refs_chips}</div></div>'
        )

    st.divider()
    col_val, col_vis = st.columns(2, gap="large")
    with col_val:
        st.markdown("**Scenario Validation Engine (Independent Kahn Traversal)**")
        val_markup = []
        for check in report.checks:
            tok = STATUS_TOKENS[EventStatus.SUCCESS if check.passed else EventStatus.FAILED]
            badge = _badge_html(
                "PASS" if check.passed else "FAIL",
                tok["fg"],
                tok["bg"],
                tok["border"],
                dot=False,
            )
            val_markup.append(
                f'<div class="ps-check-row"><div><div class="ps-check-name">'
                f'{escape(_label(check.name))}</div>'
                f'<div class="ps-check-detail">{escape(check.details)}</div></div>'
                f'{badge}</div>'
            )
        st.html("".join(val_markup))

    with col_vis:
        st.markdown("**Visual Answerability Contract**")
        vis_markup = []
        for check in visual_audit["checks"]:
            tok = STATUS_TOKENS[EventStatus.SUCCESS if check["passed"] else EventStatus.FAILED]
            badge = _badge_html(
                "PASS" if check["passed"] else "FAIL",
                tok["fg"],
                tok["bg"],
                tok["border"],
                dot=False,
            )
            vis_markup.append(
                f'<div class="ps-check-row"><div><div class="ps-check-name">'
                f'{escape(_label(check["name"]))}</div>'
                f'<div class="ps-check-detail">{escape(check["details"])}</div></div>'
                f'{badge}</div>'
            )
        st.html("".join(vis_markup))
        st.caption(visual_audit["verification_boundary"])

    with st.expander(
        "Validator Mutation Self-Proof (6 Controlled Defect Injections)",
        expanded=False,
    ):
        if st.button("Run Validator Mutation Proof", key="run_mut_proof_btn"):
            st.session_state["mutation_proof_report"] = run_validator_mutation_proof(
                seed=scenario.seed
            )
        mut_rep = st.session_state.get("mutation_proof_report")
        if mut_rep:
            st.success(
                f"Detected {mut_rep['caught_count']} / {mut_rep['total_mutations']} "
                "injected defects independently."
            )
            st.dataframe(
                [
                    {
                        "Mutation ID": c["mutation_id"],
                        "Layer": c["layer"],
                        "Injected Defect": c["defect_injected"],
                        "Detected": "CAUGHT" if c["detected"] else "MISSED",
                        "Validator Output": c["validator_output"],
                    }
                    for c in mut_rep["cases"]
                ],
                width="stretch",
                hide_index=True,
            )
        else:
            st.caption(
                "Click **Run Validator Mutation Proof** to intentionally corrupt topology, "
                "execution state, chronology, signals, visual evidence, and box geometry and "
                "verify 100% rejection."
            )


def _render_twin_lab(seed: int, topology_value: str, board_dpi: int = 130) -> None:
    topology = TopologyType(topology_value)
    cases = build_twin_suite(seed=seed, topology=topology)
    suite_report = validate_twin_suite(cases)

    twin_tip = _tip_html(
        "Twins test whether a model truly uses visual evidence instead of memorizing "
        "pipeline patterns. Look for matching layouts where one critical clue changes.",
    )
    hdr_l, hdr_r = st.columns([3, 1.25], vertical_alignment="center")
    with hdr_l:
        st.html(
            '<div class="ps-card-title" style="font-size:1.12rem;">'
            f'Incident Twin Challenge (Counterfactual Robustness){twin_tip}</div>'
            '<div class="ps-card-sub">Controlled pairs holding topology constant while mutating '
            'one evidence dimension: Cause Change, Evidence Removal, and Distractor.</div>'
        )
    with hdr_r:
        if st.button("Prepare Twin Suite ZIP", width="stretch", key="prep_twin_zip"):
            st.session_state["ready_twin_zip"] = (seed, topology_value)
        if st.session_state.get("ready_twin_zip") == (seed, topology_value):
            st.download_button(
                "Download Twin Suite ZIP",
                _load_twin_zip(seed, topology_value),
                file_name=f"twin_suite_{topology_value}_{seed}.zip",
                mime="application/zip",
                type="primary",
                width="stretch",
            )

    case_labels = [f"{_label(case.kind)}  ·  {case.twin_id}" for case in cases]
    selected_idx = st.selectbox(
        "Select controlled twin pair",
        range(len(cases)),
        format_func=lambda idx: case_labels[idx],
        key=f"twin_case_{topology_value}_{seed}",
        help="Compare Baseline vs Variant boards across 3 counterfactual twin mutations.",
    )
    case = cases[selected_idx]
    case_report = next(
        item for item in suite_report["case_reports"] if item["twin_id"] == case.twin_id
    )
    paired_boards = _load_twin_case_boards(seed, topology_value, selected_idx, board_dpi)

    ok_tok = STATUS_TOKENS[EventStatus.SUCCESS]
    fail_tok = STATUS_TOKENS[EventStatus.FAILED]
    behavior_badge = _badge_html(
        f"Expected: {_label(case.expected_behavior)}",
        BRAND["teal_deep"],
        BRAND["teal_soft"],
        BRAND["teal_border"],
        dot=False,
    )
    suite_badge = _badge_html(
        f"Suite Validation: {case_report['passed_checks']}/{case_report['total_checks']} PASS"
        if case_report["passed"]
        else "Suite Validation: FAIL",
        ok_tok["fg"] if case_report["passed"] else fail_tok["fg"],
        ok_tok["bg"] if case_report["passed"] else fail_tok["bg"],
        ok_tok["border"] if case_report["passed"] else fail_tok["border"],
    )

    st.html(
        f'<div class="ps-card">'
        f'<div class="ps-card-head">'
        f'<div><span class="ps-card-title">{escape(_label(case.kind))} Twin</span> '
        f'<span class="ps-mono-id-dark">{escape(case.twin_id)}</span></div>'
        f'<div style="display:flex;gap:8px;flex-wrap:wrap;">{behavior_badge}{suite_badge}</div>'
        f'</div>'
        f'<div style="font-size:0.91rem;color:{BRAND["ink_secondary"]};">'
        f'{escape(case.rationale)}</div>'
        f'</div>'
    )

    base_s = case.baseline_scenario
    var_s = case.variant_scenario
    base_abn = [
        f"{s.metric.value}@{s.node_id}"
        for s in base_s.data_quality_signals
        if _is_abnormal(s)
    ]
    var_abn = [
        f"{s.metric.value}@{s.node_id}"
        for s in var_s.data_quality_signals
        if _is_abnormal(s)
    ]
    diff_rows = [
        {
            "Dimension": "Topology",
            "Baseline": _label(base_s.topology.value),
            "Variant": _label(var_s.topology.value),
            "Changed": "No" if base_s.topology == var_s.topology else "Yes",
        },
        {
            "Dimension": "Root-Cause Node",
            "Baseline": base_s.fault.target_node_id,
            "Variant": var_s.fault.target_node_id,
            "Changed": (
                "No"
                if base_s.fault.target_node_id == var_s.fault.target_node_id
                else "Yes"
            ),
        },
        {
            "Dimension": "Fault Mechanism",
            "Baseline": _label(base_s.fault.fault_type.value),
            "Variant": _label(var_s.fault.fault_type.value),
            "Changed": (
                "No"
                if base_s.fault.fault_type == var_s.fault.fault_type
                else "Yes"
            ),
        },
        {
            "Dimension": "Abnormal Signals",
            "Baseline": ", ".join(base_abn) or "None",
            "Variant": ", ".join(var_abn) or "None (Removed)",
            "Changed": "Yes" if base_abn != var_abn else "No",
        },
        {
            "Dimension": "Total Signals / Impacts",
            "Baseline": (
                f"{len(base_s.data_quality_signals)} signals / "
                f"{len(base_s.business_impacts)} impacts"
            ),
            "Variant": (
                f"{len(var_s.data_quality_signals)} signals / "
                f"{len(var_s.business_impacts)} impacts"
            ),
            "Changed": (
                "Yes"
                if (
                    len(base_s.data_quality_signals) != len(var_s.data_quality_signals)
                    or len(base_s.business_impacts) != len(var_s.business_impacts)
                )
                else "No"
            ),
        },
    ]
    st.markdown("**Counterfactual Diff Matrix (Held Constant vs. Mutated)**")
    st.dataframe(diff_rows, width="stretch", hide_index=True)

    base_col, var_col = st.columns(2, gap="large")
    with base_col:
        st.markdown(f"**Baseline Board** (`{case.baseline_scenario.scenario_id}`)")
        st.image(paired_boards["baseline"], width="stretch")
        st.caption(
            f"Signals: {len(case.baseline_scenario.data_quality_signals)} · "
            f"Impacts: {len(case.baseline_scenario.business_impacts)} · "
            f"Fault: {_label(case.baseline_scenario.fault.fault_type.value)}"
        )
    with var_col:
        st.markdown(f"**Variant Board** (`{case.variant_scenario.scenario_id}`)")
        st.image(paired_boards["variant"], width="stretch")
        st.caption(
            f"Signals: {len(case.variant_scenario.data_quality_signals)} · "
            f"Impacts: {len(case.variant_scenario.business_impacts)} · "
            f"Fault: {_label(case.variant_scenario.fault.fault_type.value)}"
        )

    with st.expander("Twin Contract Verification Checks", expanded=False):
        checks_markup = []
        for chk in case_report["checks"]:
            tok = ok_tok if chk["passed"] else fail_tok
            badge = _badge_html(
                "PASS" if chk["passed"] else "FAIL",
                tok["fg"],
                tok["bg"],
                tok["border"],
                dot=False,
            )
            checks_markup.append(
                f'<div class="ps-check-row"><div><div class="ps-check-name">'
                f'{escape(_label(chk["name"]))}</div>'
                f'<div class="ps-check-detail">{escape(chk["detail"])}</div></div>'
                f'{badge}</div>'
            )
        st.html("".join(checks_markup))


def _render_execution_trace(bundle: dict[str, Any]) -> None:
    scenario: PipelineScenario = bundle["scenario"]
    events = sorted(
        scenario.execution_events,
        key=lambda ev: (ev.started_at, ev.event_id),
    )

    st.html(
        '<div class="ps-card-title" style="font-size:1.12rem;">'
        'Chronological Execution Trace</div>'
        '<div class="ps-card-sub">Interactive Gantt timeline and structured execution log '
        'across the pipeline DAG.</div>'
    )

    if not events:
        st.info("No execution events recorded for this scenario.")
        return

    t0 = min(ev.started_at for ev in events)
    rows = []
    for seq, ev in enumerate(events, start=1):
        start_min = (ev.started_at - t0).total_seconds() / 60
        end_dt = ev.ended_at or ev.started_at
        end_min = max((end_dt - t0).total_seconds() / 60, start_min + 0.5)
        rows.append(
            {
                "Seq": f"{seq:02d}",
                "Node": ev.node_id,
                "Label": f"{seq:02d} · {ev.node_id}",
                "Status": ev.status.value.upper(),
                "Start (min)": round(start_min, 2),
                "End (min)": round(end_min, 2),
                "Duration (min)": round(end_min - start_min, 2),
                "Root Cause": "Yes" if ev.node_id == scenario.fault.target_node_id else "No",
                "Event ID": ev.event_id,
                "Message": ev.message,
            }
        )
    df = pd.DataFrame(rows)

    color_scale = alt.Scale(
        domain=["SUCCESS", "PARTIAL", "FAILED", "BLOCKED", "RUNNING"],
        range=[
            STATUS_TOKENS[EventStatus.SUCCESS]["accent"],
            STATUS_TOKENS[EventStatus.PARTIAL]["accent"],
            STATUS_TOKENS[EventStatus.FAILED]["accent"],
            STATUS_TOKENS[EventStatus.BLOCKED]["accent"],
            STATUS_TOKENS[EventStatus.RUNNING]["accent"],
        ],
    )
    chart = (
        alt.Chart(df)
        .mark_bar(cornerRadius=4, height=24)
        .encode(
            x=alt.X(
                "Start (min):Q",
                title="Elapsed Minutes from First Event",
                axis=alt.Axis(labelPadding=8, titlePadding=10),
            ),
            x2="End (min):Q",
            y=alt.Y(
                "Label:N",
                sort=list(df["Label"]),
                title=None,
                axis=alt.Axis(labelLimit=320, labelPadding=10),
            ),
            color=alt.Color("Status:N", scale=color_scale, legend=alt.Legend(orient="top")),
            tooltip=[
                "Event ID",
                "Node",
                "Status",
                "Duration (min)",
                "Root Cause",
                "Message",
            ],
        )
        .properties(
            height=max(240, 50 * len(df)),
            padding={"left": 14, "right": 32, "top": 12, "bottom": 16},
        )
        .configure_view(strokeWidth=0)
        .configure_axis(
            labelFontSize=12.5,
            titleFontSize=12.5,
            labelColor=BRAND["ink_secondary"],
            titleColor=BRAND["muted"],
            gridColor=BRAND["line"],
            domainColor=BRAND["line_strong"],
        )
    )
    st.altair_chart(chart, width="stretch")

    status_filter = st.radio(
        "Filter execution status",
        ["All", "FAILED", "PARTIAL", "BLOCKED", "SUCCESS"],
        horizontal=True,
        key="trace_status_filter",
    )
    filtered = df if status_filter == "All" else df[df["Status"] == status_filter]
    st.dataframe(
        filtered[
            ["Seq", "Node", "Status", "Duration (min)", "Root Cause", "Event ID", "Message"]
        ],
        width="stretch",
        hide_index=True,
    )


def _render_audit_and_export(bundle: dict[str, Any]) -> None:
    scenario: PipelineScenario = bundle["scenario"]
    truth = bundle["truth"]
    artifact_files: dict[str, bytes] = bundle["artifact_files"]

    hdr_l, hdr_r = st.columns([3, 1.2], vertical_alignment="center")
    with hdr_l:
        st.html(
            '<div class="ps-card-title" style="font-size:1.12rem;">'
            'Reproducible 7-Artifact Benchmark Package</div>'
            '<div class="ps-card-sub">Inspect every generated artifact and download the '
            'deterministic benchmark archive.</div>'
        )
    with hdr_r:
        st.download_button(
            "Download Task Package ZIP",
            bundle["zip_bytes"],
            file_name=f"{scenario.scenario_id.lower()}_task.zip",
            mime="application/zip",
            type="primary",
            width="stretch",
        )

    manifest_rows = [
        {"Artifact": name, "Size (KB)": round(len(raw) / 1024, 2)}
        for name, raw in sorted(artifact_files.items())
    ]
    left_m, right_m = st.columns([1, 2], gap="large")
    with left_m:
        st.dataframe(manifest_rows, width="stretch", hide_index=True)
        with st.expander("Evaluator-Only · Reference Ground Truth", expanded=False):
            st.warning("Never expose this ground-truth payload to the model under evaluation.")
            st.json(truth)
    with right_m:
        json_names = [name for name in sorted(artifact_files) if name.endswith(".json")]
        preview_file = st.selectbox("Inspect JSON artifact", json_names, key="export_json_pick")
        st.code(artifact_files[preview_file].decode("utf-8"), language="json")


@st.cache_data(show_spinner=False, ttl=3600, max_entries=16)
def _run_cached_baseline_matrix(seed: int) -> dict[str, dict[str, Any]]:
    reports: dict[str, dict[str, Any]] = {}
    for adapter in (CausalEvidenceAdapter(), SurfaceSymptomAdapter()):
        res = evaluate_benchmark_matrix(
            adapter,
            seed=seed,
            render_images=False,
        )
        reports[adapter.adapter_id] = build_benchmark_report(res)
    return reports


def _render_benchmark_runner(seed: int) -> None:
    bench_tip = _tip_html(
        "Runs automated evaluation across 60 standard questions + 9 Incident Twin tasks. "
        "Compares a reasoning model (100%) vs a surface-guessing baseline (~33%).",
    )
    st.html(
        '<div class="ps-card-title" style="font-size:1.15rem;">'
        f'Automated Benchmark Runner &amp; Twin Robustness Comparison{bench_tip}</div>'
        '<div class="ps-card-sub">Evaluate adapters across all 12 fault/topology scenarios '
        '(60 baseline questions) and all 9 Incident Twin Challenges (Cause Change, '
        'Evidence Removal, Distractor).</div>'
    )

    with st.expander("Optional Live VLM Adapter (Gemini / OpenAI via API Key)", expanded=False):
        provider = st.radio(
            "VLM Provider",
            ["Gemini Vision", "OpenAI Vision"],
            horizontal=True,
            key="live_vlm_provider",
        )
        default_model = "gemini-3.5-flash-lite" if provider == "Gemini Vision" else "gpt-4o-mini"
        api_key = st.text_input(
            f"{provider} API Key (used only in memory for this session)",
            type="password",
            key="live_vlm_api_key_input",
        )
        model_name = st.text_input(
            "Vision Model",
            value=default_model,
            key=f"live_vlm_model_{provider}",
        )
        run_live = st.button("Run Live VLM Matrix", key="run_live_vlm_btn")
        if run_live:
            if not api_key.strip():
                st.warning(f"Provide a {provider} API key to run the live Vision adapter.")
            else:
                vlm = (
                    GeminiVisionAdapter(model=model_name, api_key=api_key.strip())
                    if provider == "Gemini Vision"
                    else OpenAIVisionAdapter(model=model_name, api_key=api_key.strip())
                )
                with st.spinner(f"Evaluating {model_name} across 12 scenarios + 9 twins..."):
                    try:
                        live_res = evaluate_benchmark_matrix(
                            vlm,
                            seed=seed,
                            reuse_existing_boards=True,
                        )
                        st.session_state["live_vlm_report"] = build_benchmark_report(live_res)
                    except Exception as exc:
                        st.error(f"Live VLM evaluation failed: {exc}")

    if st.button(
        "Run Full 12-Scenario + 9-Twin Benchmark Suite",
        type="primary",
        key="run_baseline_matrix_btn",
    ):
        st.session_state["matrix_run_seed"] = seed

    active_seed = st.session_state.get("matrix_run_seed")
    if active_seed is None:
        st.info(
            "Click **Run Full 12-Scenario + 9-Twin Benchmark Suite** above to compare the "
            "Surface-Symptom Baseline against the Causal Evidence Baseline across the entire "
            "benchmark matrix."
        )
        return

    with st.spinner(f"Evaluating 12 scenarios and 9 twins at seed {active_seed}..."):
        reports = _run_cached_baseline_matrix(int(active_seed))

    if "live_vlm_report" in st.session_state:
        live_rep = st.session_state["live_vlm_report"]
        reports[live_rep["adapter_id"]] = live_rep

    summary_rows = []
    chart_rows = []
    for rep in reports.values():
        s = rep["summary"]
        tw = rep["by_twin_kind"]
        summary_rows.append(
            {
                "Adapter": rep["adapter_name"],
                "Base Accuracy": f"{s['base_accuracy']:.1%}",
                "Schema Validity": f"{s['schema_validity_rate']:.1%}",
                "Twin Robustness": f"{s['twin_robustness_rate']:.1%}",
                "Cause Change": f"{tw.get('cause_change', {}).get('pass_rate', 0):.1%}",
                "Evidence Removal": f"{tw.get('evidence_removal', {}).get('pass_rate', 0):.1%}",
                "Distractor": f"{tw.get('distractor', {}).get('pass_rate', 0):.1%}",
            }
        )
        metrics = [
            ("Base Accuracy", s["base_accuracy"] * 100),
            ("Cause Change", tw.get("cause_change", {}).get("pass_rate", 0) * 100),
            ("Evidence Removal", tw.get("evidence_removal", {}).get("pass_rate", 0) * 100),
            ("Distractor", tw.get("distractor", {}).get("pass_rate", 0) * 100),
        ]
        for metric_name, pct in metrics:
            chart_rows.append(
                {
                    "Adapter": rep["adapter_name"],
                    "Metric": metric_name,
                    "Score (%)": round(pct, 1),
                }
            )

    st.markdown(f"**Benchmark Comparison Scorecard (Seed {active_seed})**")
    st.dataframe(summary_rows, width="stretch", hide_index=True)

    chart_df = pd.DataFrame(chart_rows)
    bar_chart = (
        alt.Chart(chart_df)
        .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            x=alt.X(
                "Metric:N",
                title=None,
                axis=alt.Axis(labelAngle=0, labelPadding=8),
            ),
            xOffset="Adapter:N",
            y=alt.Y("Score (%):Q", scale=alt.Scale(domain=[0, 100])),
            color=alt.Color(
                "Adapter:N",
                scale=alt.Scale(range=[BRAND["teal"], "#C44755", BRAND["navy"]]),
                legend=alt.Legend(orient="top"),
            ),
            tooltip=["Adapter", "Metric", "Score (%)"],
        )
        .properties(
            height=300,
            padding={"left": 12, "right": 20, "top": 12, "bottom": 12},
        )
        .configure_view(strokeWidth=0)
    )
    st.altair_chart(bar_chart, width="stretch")

    selected_rep_id = st.selectbox(
        "Inspect detailed capability report & export",
        list(reports),
        format_func=lambda rid: reports[rid]["adapter_name"],
        key="bench_report_inspect",
    )
    rep = reports[selected_rep_id]
    cap_col, topo_col = st.columns(2, gap="large")
    with cap_col:
        st.markdown("**By Reasoning Capability**")
        st.dataframe(
            [
                {
                    "Capability": _label(cap),
                    "Passed": st_d["passed"],
                    "Total": st_d["total"],
                    "Accuracy": f"{st_d['accuracy']:.1%}",
                }
                for cap, st_d in rep["by_capability"].items()
            ],
            width="stretch",
            hide_index=True,
        )
    with topo_col:
        st.markdown("**By Pipeline Topology**")
        st.dataframe(
            [
                {
                    "Topology": _label(topo),
                    "Passed": st_d["passed"],
                    "Total": st_d["total"],
                    "Accuracy": f"{st_d['accuracy']:.1%}",
                }
                for topo, st_d in rep["by_topology"].items()
            ],
            width="stretch",
            hide_index=True,
        )

    dl1, dl2 = st.columns(2)
    dl1.download_button(
        "Download Report JSON",
        json.dumps(rep, indent=2),
        file_name=f"{rep['adapter_id']}_seed{active_seed}_report.json",
        mime="application/json",
        width="stretch",
    )
    dl2.download_button(
        "Download Report Markdown",
        render_markdown_report(rep),
        file_name=f"{rep['adapter_id']}_seed{active_seed}_report.md",
        mime="text/markdown",
        width="stretch",
    )


ASK_FAQ_PROMPTS: list[tuple[str, str]] = [
    ("Explain this failure simply", "What broke in plain English and why did it happen?"),
    ("Business impact & teams", "Which dashboards or business users are affected right now?"),
    ("What is an Incident Twin?", "What is an Incident Twin Challenge and why does it matter?"),
    ("Why AI guesses wrong", "Why does baseline AI score ~33% while causal reasoning hits 100%?"),
    ("Trust & validators", "How do I know this benchmark board and answer are valid?"),
    ("How cache & determinism work", "How does seed determinism + caching work here?"),
]


def _answer_ask_pipesight(prompt: str, bundle: dict[str, Any], audience: str) -> str:
    """Answer user or visitor questions grounded strictly in active scenario telemetry."""
    scenario: PipelineScenario = bundle["scenario"]
    truth = bundle["truth"]
    report = bundle["report"]
    visual_audit = bundle["package_meta"]["validation"]["visual_answerability"]
    q = prompt.strip().lower()

    fault_label = _label(scenario.fault.fault_type.value)
    topo_label = _label(scenario.topology.value)
    target_id = scenario.fault.target_node_id
    affected = truth["affected_node_ids"]
    consumers = truth["impacted_consumers"]
    node_names = {n.node_id: n.name for n in scenario.nodes}
    target_name = node_names.get(target_id, target_id)
    simple_mode = audience.startswith("Plain-English")

    analogies = {
        FaultType.INGESTION_FAILURE: (
            "Think of the morning delivery truck failing to arrive at the warehouse dock — "
            "nothing downstream can be stocked."
        ),
        FaultType.SCHEMA_DRIFT: (
            "Think of a supplier changing the column layout on an invoice overnight without "
            "telling accounting software, so the join step rejects it."
        ),
        FaultType.TRANSFORMATION_FAILURE: (
            "Think of an assembly station jamming mid-shift after raw materials arrived."
        ),
        FaultType.DATA_QUALITY_ANOMALY: (
            "Think of defective items slipping past shipping: the conveyor kept moving, "
            "so bad numbers quietly reached the store shelf."
        ),
    }

    if any(w in q for w in ("twin", "counterfactual", "distractor", "removal", "cause change")):
        if simple_mode:
            return (
                "**Incident Twin Challenges** test whether an AI *really reads the diagram* "
                "instead of memorizing patterns.\n\n"
                "We show the AI two near-identical boards:\n"
                "1. **Cause Change:** Same pipeline shape, but a *different* stage broke.\n"
                "2. **Evidence Removal:** We hide the health numbers so an honest AI must say "
                "`I don't have enough evidence (Abstain)` instead of guessing.\n"
                "3. **Distractor:** We add a harmless warning badge elsewhere that shouldn't "
                "fool a careful reader."
            )
        return (
            "**Incident Twin Suite (`src/pipeforge/twins/`):**\n"
            "- Holds `topology` and `seed` constant while mutating a single dimension:\n"
            "  1. `cause_change`: Shifts injected fault node; expects updated root cause.\n"
            "  2. `evidence_removal`: Strips health telemetry; expects honest `ABSTAIN`.\n"
            "  3. `distractor`: Adds non-causal noise; tests immunity to red herrings.\n"
            f"- Open **Incident Twins** for live side-by-side diffs on "
            f"`{topo_label}` (Seed `{scenario.seed}`)."
        )

    if any(w in q for w in ("business", "dashboard", "consumer", "team", "impact", "who")):
        if consumers:
            c_list = ", ".join(f"`{node_names.get(c, c)}` (`{c}`)" for c in consumers)
            impact_types = {
                imp.impact_type.value.replace("_", " ") for imp in scenario.business_impacts
            }
            impacts = ", ".join(sorted(impact_types))
            return (
                f"**Impacted Business Views ({len(consumers)}):** {c_list}\n\n"
                f"**What analysts experience:** `{impacts}` — fed downstream of "
                f"`{target_name}` (`{target_id}`), which triggered `{fault_label}`.\n\n"
                f"**Blast radius:** `{len(affected)}` of `{len(scenario.nodes)}` stages "
                "were blocked or degraded."
            )
        return (
            f"In `{scenario.scenario_id}`, zero downstream business dashboards were flagged as "
            f"impacted, even though `{target_name}` experienced `{fault_label}`."
        )

    if any(w in q for w in ("33%", "guess", "surface", "score", "ai", "model", "benchmark")):
        return (
            "**Why naive AI scores ~33% while causal reasoning scores 100%:**\n\n"
            "- Most benchmarks let AI guess from surface clues (like picking the first "
            "red icon or echoing node names).\n"
            "- On **PipeSight Ops**, our `SurfaceSymptomAdapter` baseline intentionally mimics a "
            "shortcut-guessing model: it fails multi-hop propagation, distractors, and abstention "
            "tasks, scoring ~**33.3% overall (0% on Twins)**.\n"
            "- Open the **Benchmark** tab and click **Run Full 12-Scenario + 9-Twin Benchmark "
            "Suite** to inspect exact scores per capability and run your own Gemini/OpenAI key."
        )

    if any(w in q for w in ("valid", "trust", "oracle", "proof", "audit", "contract", "check")):
        vis_ok = visual_audit["passed"]
        return (
            f"**Independent Verification on `{scenario.scenario_id}`:**\n\n"
            f"- **Validation Gate:** `{report.passed_checks}/{report.total_checks}` structural "
            "& causal checks passed (events respect topology order, thresholds breached cleanly).\n"
            f"- **Visual Answerability Contract:** `{'PASS' if vis_ok else 'FAIL'}` — proves "
            "every benchmark question's evidence text & bounds are literally drawn cleanly inside "
            "`incident_board.png`.\n"
            "- **Oracle Independence:** Answers come separately from `oracle/ground_truth.py`, "
            "and the **Model Task** view hides all answers to prevent data leakage."
        )

    if any(w in q for w in ("cache", "seed", "determin", "speed", "dpi", "slow", "fast")):
        active_dpi = int(bundle.get("board_dpi", 130))
        return (
            f"**Determinism & Caching (Active: Seed `{scenario.seed}`, `{active_dpi} DPI`):**\n\n"
            "- **100% Reproducible:** Same `(Fault, Topology, Seed)` always builds the exact same "
            "graph, timestamps, signals, twins, and PNG board with zero LLM randomness.\n"
            "- **Speed Cache Controls (Sidebar):** Use **Fast Interactive (130 DPI)** for instant "
            "navigation (~3x faster renders), click **Warm All 4 Presets** to pre-load demos in "
            "one click, or switch to **Hi-Res Export (220 DPI)** when saving submission PNGs."
        )

    if any(w in q for w in ("explain", "what", "broke", "happen", "mean", "why", "simple")):
        breaches = [s for s in scenario.data_quality_signals if _is_abnormal(s)]
        breach_txt = (
            f"{len(breaches)} abnormal data-health threshold breach(es) "
            f"(e.g. `{breaches[0].metric.value.replace('_', ' ')}` = "
            f"`{breaches[0].observed_value:g} {breaches[0].unit}`)"
            if breaches
            else "no data-health signal breaches recorded on the board"
        )
        consumer_txt = (
            ", ".join(node_names.get(c, c) for c in consumers) if consumers else "no BI dashboards"
        )
        if simple_mode:
            return (
                f"**Plain-English Incident Walkthrough (`{scenario.scenario_id}`):**\n\n"
                f"{analogies.get(scenario.fault.fault_type, '')}\n\n"
                f"1. **Where it started:** `{target_name}` (`{target_id}`) suffered a "
                f"**{fault_label}**.\n"
                f"2. **Clue visible on the board:** We detected {breach_txt}.\n"
                f"3. **Ripple effect:** Downstream across this **{topo_label}** pipeline, "
                f"**{len(affected)} of {len(scenario.nodes)} stages** were hit, impacting "
                f"**{consumer_txt}**."
            )
        return (
            f"**Scenario Diagnosis (`{scenario.scenario_id}`):**\n\n"
            f"- **Mechanism & Topology:** `{fault_label}` injected at `{target_id}` inside a "
            f"`{topo_label}` DAG (Seed `{scenario.seed}`).\n"
            f"- **Telemetry:** {breach_txt}.\n"
            f"- **Cascade:** Propagates cleanly via topological order to `{affected}`, impacting "
            f"`{consumers}` ({len(scenario.business_impacts)} SLA alerts)."
        )

    return (
        f"Right now you're viewing **`{scenario.scenario_id}`** — a **{fault_label}** incident "
        f"on a **{topo_label}** pipeline (Seed `{scenario.seed}`).\n\n"
        f"- **Root Cause:** `{target_name}` (`{target_id}`)\n"
        f"- **Impacted Consumers:** `{', '.join(consumers) or 'None'}`\n"
        f"- **Audit Gate:** `{report.passed_checks}/{report.total_checks}` checks passed\n\n"
        "Try asking *" + "What broke in plain English?" + "*, *" + "What is an Incident Twin?"
        + "*, or *" + "Why does baseline AI score ~33%?" + "* using the quick pills above!"
    )


def _render_ask_pipesight(bundle: dict[str, Any]) -> None:
    scenario: PipelineScenario = bundle["scenario"]
    ask_tip = _tip_html(
        "Interactive Q&A guide designed for judges, executives, and non-technical visitors. "
        "Grounded live in the currently selected scenario's telemetry and validator output.",
    )
    st.html(
        '<div class="ps-ask-hero">'
        '<div>'
        f'<div class="ps-cmd-crumb">ASK PIPESIGHT · INTERACTIVE SCENARIO GUIDE{ask_tip}</div>'
        '<div style="font-size:1.18rem;font-weight:800;margin-top:4px;">'
        'Understand What Broke, Why It Matters, and How AI Is Graded</div>'
        '<div style="font-size:0.86rem;color:#C9D7E6;margin-top:3px;">'
        f'Currently grounded on <code>{escape(scenario.scenario_id)}</code> · '
        f'{escape(_label(scenario.fault.fault_type.value))} · Seed {scenario.seed}</div>'
        '</div>'
        '<span class="ps-mono-id">NON-TECHNICAL FRIENDLY</span>'
        '</div>'
    )

    c_aud, c_clr = st.columns([3, 1], vertical_alignment="center")
    audience = c_aud.radio(
        "Explanation Style",
        ["Plain-English (Non-Technical)", "Technical & Benchmark Detail"],
        horizontal=True,
        key="ask_audience_mode",
        help="Switch between intuitive business analogies and engineering/benchmark specifics.",
    )
    chat_key = f"ask_history_{scenario.scenario_id}"
    if chat_key not in st.session_state:
        st.session_state[chat_key] = [
            {
                "role": "assistant",
                "content": (
                    f"Welcome to **Ask PipeSight**! I'm inspecting **{scenario.scenario_id}** "
                    f"(`{_label(scenario.fault.fault_type.value)}`). Pick any question below or "
                    "type your own doubt — no engineering jargon required."
                ),
            }
        ]
    if c_clr.button("Reset Chat", key=f"ask_reset_{scenario.scenario_id}", width="stretch"):
        st.session_state.pop(chat_key, None)
        st.rerun()

    st.markdown("**Quick Questions (One Click)**")
    p_cols = st.columns(3, gap="small")
    for idx, (short_lbl, full_q) in enumerate(ASK_FAQ_PROMPTS):
        if p_cols[idx % 3].button(
            short_lbl,
            key=f"ask_faq_{idx}_{scenario.scenario_id}",
            width="stretch",
        ):
            st.session_state[chat_key].append({"role": "user", "content": full_q})
            st.session_state[chat_key].append(
                {
                    "role": "assistant",
                    "content": _answer_ask_pipesight(full_q, bundle, audience),
                }
            )
            st.rerun()

    for msg in st.session_state[chat_key]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_prompt = st.chat_input(
        "Ask a question (e.g., 'What broke in plain English?' or 'What is an Incident Twin?')",
        key=f"ask_input_{scenario.scenario_id}",
    )
    if user_prompt:
        st.session_state[chat_key].append({"role": "user", "content": user_prompt})
        st.session_state[chat_key].append(
            {
                "role": "assistant",
                "content": _answer_ask_pipesight(user_prompt, bundle, audience),
            }
        )
        st.rerun()


def main() -> None:
    seed, fault_value, topology_value, board_dpi = _render_sidebar()
    bundle = _load_scenario_bundle(seed, fault_value, topology_value, board_dpi)

    _render_command_header(bundle)
    _render_kpi_strip(bundle)

    if "active_workspace_view" not in st.session_state:
        st.session_state["active_workspace_view"] = "workbench"
    active_view = st.session_state["active_workspace_view"]

    nav_cols = st.columns(len(WORKSPACE_VIEWS), gap="small")
    for col, (view_id, view_label) in zip(nav_cols, WORKSPACE_VIEWS, strict=True):
        col.button(
            view_label,
            key=f"nav_{view_id}",
            type="primary" if active_view == view_id else "secondary",
            width="stretch",
            on_click=_set_workspace_view,
            args=(view_id,),
        )

    st.html('<div style="height:6px;"></div>')

    if active_view == "model_task":
        _render_model_facing_task(bundle)
    elif active_view == "evaluator":
        _render_evaluator_workspace(bundle)
    elif active_view == "twins":
        _render_twin_lab(seed, topology_value, board_dpi)
    elif active_view == "benchmark":
        _render_benchmark_runner(seed)
    elif active_view == "trace":
        _render_execution_trace(bundle)
    elif active_view == "ask":
        _render_ask_pipesight(bundle)
    elif active_view == "export":
        _render_audit_and_export(bundle)
    else:
        _render_incident_workbench(bundle)

    st.html(
        '<div class="ps-footer">'
        '<span><b>PipeSight Ops</b> · PipeForge Visual Benchmark Studio</span>'
        '<span>Deterministic · Independent Oracle · Reproducible</span>'
        '</div>'
    )


if __name__ == "__main__":
    main()

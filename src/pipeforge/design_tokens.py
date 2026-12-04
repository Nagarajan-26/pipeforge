"""Centralized design tokens for PipeForge and PipeSight Ops.

Aligns Streamlit UI, deterministic Matplotlib incident boards, and the
interactive pipeline canvas to one cohesive visual language.
"""

from __future__ import annotations

from pipeforge.models import EventStatus, Severity

BRAND = {
    "navy": "#101D32",
    "dark_panel": "#192B43",
    "teal": "#19A7A1",
    "teal_deep": "#0E7A77",
    "teal_soft": "#E7F6F5",
    "teal_border": "#9CE0DD",
    "light_canvas": "#E9EFF6",
    "surface": "#FFFFFF",
    "surface_subtle": "#F4F7FB",
    "ink": "#101D32",
    "ink_secondary": "#2E4057",
    "muted": "#5A6E85",
    "line": "#CFDCE9",
    "line_strong": "#B4C5D8",
}

TYPOGRAPHY = {
    "sans": "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
    "display": "'Plus Jakarta Sans', 'Inter', sans-serif",
    "mono": "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace",
}

RADII = {
    "sm": "6px",
    "md": "10px",
    "lg": "12px",
    "pill": "999px",
}

SHADOWS = {
    "xs": "0 1px 3px rgba(16, 29, 50, 0.05)",
    "sm": "0 4px 12px rgba(16, 29, 50, 0.07)",
}

STATUS_TOKENS: dict[EventStatus, dict[str, str]] = {
    EventStatus.SUCCESS: {
        "accent": "#16836B",
        "fg": "#0F6350",
        "bg": "#E7F6F0",
        "border": "#98D8C2",
        "label": "SUCCESS",
    },
    EventStatus.FAILED: {
        "accent": "#C44755",
        "fg": "#A62B3A",
        "bg": "#FCEBED",
        "border": "#F0B0B8",
        "label": "FAILED",
    },
    EventStatus.PARTIAL: {
        "accent": "#D97706",
        "fg": "#9A5309",
        "bg": "#FFF4E0",
        "border": "#F4C77B",
        "label": "PARTIAL",
    },
    EventStatus.BLOCKED: {
        "accent": "#B7791F",
        "fg": "#8A5A10",
        "bg": "#FEF7E5",
        "border": "#EAC885",
        "label": "BLOCKED",
    },
    EventStatus.RUNNING: {
        "accent": "#2B6CB0",
        "fg": "#1D5696",
        "bg": "#E9F2FC",
        "border": "#A8C9EE",
        "label": "RUNNING",
    },
}

SEVERITY_TOKENS: dict[Severity, dict[str, str]] = {
    Severity.INFO: {
        "accent": "#2B6CB0",
        "fg": "#1D5696",
        "bg": "#E9F2FC",
        "border": "#A8C9EE",
    },
    Severity.LOW: {
        "accent": "#16836B",
        "fg": "#0F6350",
        "bg": "#E7F6F0",
        "border": "#98D8C2",
    },
    Severity.MEDIUM: {
        "accent": "#B7791F",
        "fg": "#8A5A10",
        "bg": "#FEF7E5",
        "border": "#EAC885",
    },
    Severity.HIGH: {
        "accent": "#C2410C",
        "fg": "#9A3412",
        "bg": "#FFF3EA",
        "border": "#F6BE96",
    },
    Severity.CRITICAL: {
        "accent": "#C44755",
        "fg": "#A62B3A",
        "bg": "#FCEBED",
        "border": "#F0B0B8",
    },
}

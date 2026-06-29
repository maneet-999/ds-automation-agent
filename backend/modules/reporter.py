"""
Reporter module.
Generates a structured PDF report from the completed SessionState.
Uses ReportLab Platypus for layout.
"""
import os
from datetime import datetime
from typing import List

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from core.config import settings

# ── Colour palette ────────────────────────────────────────────────────────────
PRIMARY = colors.HexColor("#1a1a2e")
ACCENT  = colors.HexColor("#4361ee")
LIGHT   = colors.HexColor("#f0f4ff")
MUTED   = colors.HexColor("#6b7280")
SUCCESS = colors.HexColor("#10b981")
WARN    = colors.HexColor("#f59e0b")
DANGER  = colors.HexColor("#ef4444")

PAGE_W, PAGE_H = A4
MARGIN = 2 * cm


def generate(state) -> str:
    """Build the PDF, save to session folder, return file path."""
    out_dir = os.path.join(settings.storage_dir, state.session_id)
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "report.pdf")

    doc = SimpleDocTemplate(
        out_path,
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=MARGIN,
        bottomMargin=MARGIN,
    )

    styles = _build_styles()
    story = []

    _add_header(story, styles, state)
    _add_dataset_summary(story, styles, state)
    _add_profiling_highlights(story, styles, state)
    _add_cleaning_log(story, styles, state)
    _add_ml_section(story, styles, state)
    _add_insights(story, styles, state)
    _add_next_steps(story, styles, state)
    _add_footer(story, styles)

    doc.build(story)
    return out_path


# ── Section builders ──────────────────────────────────────────────────────────

def _add_header(story, styles, state):
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph("Data Science Automation Report", styles["title"]))
    story.append(Paragraph(
        f"Session: <font color='#{MUTED.hexval()[2:]}'>{state.session_id}</font>",
        styles["muted"],
    ))
    story.append(Paragraph(
        f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}",
        styles["muted"],
    ))
    if state.goal:
        story.append(Spacer(1, 0.4 * cm))
        story.append(Paragraph(f"<b>Objective:</b> {state.goal}", styles["body"]))
    story.append(_hr())
    story.append(Spacer(1, 0.3 * cm))


def _add_dataset_summary(story, styles, state):
    story.append(Paragraph("1. Dataset Summary", styles["h1"]))
    s = state.dataset_summary or {}
    profile = state.profile or {}
    rows = [
        ["Metric", "Value"],
        ["Rows", f"{s.get('n_rows', '—'):,}"],
        ["Columns", str(s.get('n_cols', '—'))],
        ["File size", f"{s.get('file_size_mb', '—')} MB"],
        ["Memory usage", f"{profile.get('memory_mb', '—')} MB"],
        ["Duplicate rows", str(profile.get('n_duplicates', '—'))],
    ]
    story.append(_table(rows))
    story.append(Spacer(1, 0.4 * cm))


def _add_profiling_highlights(story, styles, state):
    story.append(Paragraph("2. Data Quality Findings", styles["h1"]))
    profile = state.profile or {}
    columns = profile.get("columns", [])

    # Missing values table
    missing_cols = [(c["name"], c["missing_count"], c["missing_pct"])
                    for c in columns if c.get("missing_count", 0) > 0]
    if missing_cols:
        story.append(Paragraph("Missing Values", styles["h2"]))
        rows = [["Column", "Missing Count", "Missing %"]] + [
            [name, str(cnt), f"{pct}%"] for name, cnt, pct in missing_cols
        ]
        story.append(_table(rows))
        story.append(Spacer(1, 0.3 * cm))

    # Outliers table
    outlier_cols = [(c["name"], c.get("outlier_count", 0))
                    for c in columns
                    if c.get("inferred_type") == "numerical" and c.get("outlier_count", 0) > 0]
    if outlier_cols:
        story.append(Paragraph("Outliers Detected (IQR method)", styles["h2"]))
        rows = [["Column", "Outlier Count"]] + [[n, str(o)] for n, o in outlier_cols]
        story.append(_table(rows))
        story.append(Spacer(1, 0.3 * cm))

    # High correlation
    corr_pairs = profile.get("high_correlation_pairs", [])
    if corr_pairs:
        story.append(Paragraph("High Correlation Pairs (≥ 0.85)", styles["h2"]))
        rows = [["Column A", "Column B", "Correlation"]] + [
            [p["col_a"], p["col_b"], str(p["correlation"])] for p in corr_pairs
        ]
        story.append(_table(rows))
        story.append(Spacer(1, 0.3 * cm))

    # Potential target
    target = profile.get("potential_target")
    if target:
        story.append(Paragraph(
            f"<b>Detected target column:</b> {target} — {profile.get('target_reasoning', '')}",
            styles["body"],
        ))
    story.append(Spacer(1, 0.4 * cm))


def _add_cleaning_log(story, styles, state):
    story.append(Paragraph("3. Cleaning Actions Performed", styles["h1"]))
    plan = state.cleaning_plan or {}
    if plan.get("overall_strategy"):
        story.append(Paragraph(plan["overall_strategy"], styles["body"]))
        story.append(Spacer(1, 0.2 * cm))

    log = state.audit_log or []
    if not log:
        story.append(Paragraph("No cleaning actions were executed.", styles["body"]))
        story.append(Spacer(1, 0.4 * cm))
        return

    rows = [["#", "Action", "Column", "Status", "Rows Δ", "Reason"]]
    for i, entry in enumerate(log, 1):
        delta = entry.get("rows_after", 0) - entry.get("rows_before", 0)
        delta_str = str(delta) if delta == 0 else f"{delta:+d}"
        rows.append([
            str(i),
            entry.get("action", ""),
            entry.get("column") or "dataset",
            entry.get("status", ""),
            delta_str,
            Paragraph(entry.get("reason", ""), _small_style()),
        ])
    story.append(_table(rows, col_widths=[0.5 * cm, 3.5 * cm, 3 * cm, 1.5 * cm, 1.5 * cm, None]))
    story.append(Spacer(1, 0.4 * cm))


def _add_ml_section(story, styles, state):
    story.append(Paragraph("4. ML Task & Model Recommendations", styles["h1"]))
    ml = state.ml_result or {}
    if not ml:
        story.append(Paragraph("ML analysis not available.", styles["body"]))
        story.append(Spacer(1, 0.4 * cm))
        return

    story.append(Paragraph(
        f"<b>Task type:</b> {ml.get('task_type', '—').upper()}", styles["body"]
    ))
    if ml.get("target_column"):
        story.append(Paragraph(
            f"<b>Target column:</b> {ml['target_column']}", styles["body"]
        ))
    story.append(Paragraph(ml.get("reasoning", ""), styles["body"]))
    story.append(Spacer(1, 0.3 * cm))

    # Model table
    models = ml.get("recommended_models", [])
    if models:
        story.append(Paragraph("Recommended Models", styles["h2"]))
        rows = [["Priority", "Model", "Why it fits", "Key Limitation"]]
        for m in sorted(models, key=lambda x: x.get("priority", 99)):
            rows.append([
                f"#{m.get('priority', '?')}",
                m.get("name", ""),
                Paragraph(m.get("why_it_fits", ""), _small_style()),
                Paragraph(", ".join(m.get("limitations", [])), _small_style()),
            ])
        story.append(_table(rows, col_widths=[1.5 * cm, 4 * cm, None, 4 * cm]))
        story.append(Spacer(1, 0.3 * cm))

    if ml.get("preprocessing_notes"):
        story.append(Paragraph(
            f"<b>Preprocessing note:</b> {ml['preprocessing_notes']}", styles["body"]
        ))
    story.append(Spacer(1, 0.4 * cm))


def _add_insights(story, styles, state):
    if not state.insights:
        return
    story.append(Paragraph("5. Key Insights", styles["h1"]))
    story.append(Paragraph(state.insights, styles["body"]))
    story.append(Spacer(1, 0.4 * cm))


def _add_next_steps(story, styles, state):
    story.append(Paragraph("6. Next Steps", styles["h1"]))
    ml = state.ml_result or {}
    task = ml.get("task_type", "analysis")
    features = ml.get("suggested_features", [])
    models = [m.get("name") for m in ml.get("recommended_models", [])]

    steps = [
        f"Use the cleaned dataset at <i>cleaned.csv</i> as your modelling input.",
        f"Encode categorical features and scale numerical ones as noted in the preprocessing section.",
        f"Start with <b>{models[0]}</b> as your baseline model." if models else "Select a baseline model.",
        f"Suggested features: {', '.join(features[:8])}{'...' if len(features) > 8 else ''}." if features else "",
        "Run cross-validation and compare models on a held-out test set.",
        "Re-examine feature importance and iterate on feature engineering.",
    ]
    for step in steps:
        if step:
            story.append(Paragraph(f"• {step}", styles["body"]))
    story.append(Spacer(1, 0.4 * cm))


def _add_footer(story, styles):
    story.append(_hr())
    story.append(Paragraph(
        "Generated by DS Automation Agent · Powered by GPT-4o · pandas · ReportLab",
        styles["muted"],
    ))


# ── Style helpers ─────────────────────────────────────────────────────────────

def _build_styles() -> dict:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "title", parent=base["Normal"],
            fontSize=22, textColor=PRIMARY, spaceAfter=4, leading=28, fontName="Helvetica-Bold"
        ),
        "h1": ParagraphStyle(
            "h1", parent=base["Normal"],
            fontSize=13, textColor=PRIMARY, spaceAfter=6, spaceBefore=10, fontName="Helvetica-Bold"
        ),
        "h2": ParagraphStyle(
            "h2", parent=base["Normal"],
            fontSize=11, textColor=ACCENT, spaceAfter=4, spaceBefore=6, fontName="Helvetica-Bold"
        ),
        "body": ParagraphStyle(
            "body", parent=base["Normal"],
            fontSize=9, leading=13, spaceAfter=4, textColor=PRIMARY
        ),
        "muted": ParagraphStyle(
            "muted", parent=base["Normal"],
            fontSize=8, textColor=MUTED, spaceAfter=2
        ),
    }


def _small_style():
    from reportlab.lib.styles import getSampleStyleSheet
    base = getSampleStyleSheet()
    return ParagraphStyle("small", parent=base["Normal"], fontSize=8, leading=11)


def _hr():
    return HRFlowable(width="100%", thickness=0.5, color=ACCENT, spaceAfter=8, spaceBefore=4)


def _table(rows: List[list], col_widths=None) -> Table:
    tbl = Table(rows, colWidths=col_widths, repeatRows=1)
    style = TableStyle([
        # Header
        ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
        ("TEXTCOLOR",  (0, 0), (-1, 0), colors.white),
        ("FONTNAME",   (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",   (0, 0), (-1, 0), 9),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
        # Body
        ("FONTSIZE",   (0, 1), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("GRID",       (0, 0), (-1, -1), 0.3, colors.HexColor("#d1d5db")),
        ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 1), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ])
    tbl.setStyle(style)
    return tbl

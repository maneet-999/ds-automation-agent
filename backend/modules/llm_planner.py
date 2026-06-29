"""
LLM Planner — uses Groq (free tier).
Key change: profile-aware pre-filtering.
Before sending to the LLM, we inject explicit skip conditions so it never
schedules actions that would be no-ops (fill on a column with 0 nulls, etc).
Post-parse, a second guard removes any action the LLM hallucinated against
a column that doesn't need it.
"""
import json
from typing import Optional, Tuple

from groq import Groq

from core.config import settings
from schemas.cleaning import ActionType, CleaningAction, CleaningPlan
from schemas.ml import MLResult, ModelRecommendation
from schemas.profile import ProfileResult

client = Groq(api_key=settings.groq_api_key)

_ACTION_TYPES = [a.value for a in ActionType]

_SYSTEM = (
    "You are an expert data scientist. "
    "Return ONLY valid JSON — no markdown, no code fences, no explanation."
)

# Fill actions that are no-ops when null count == 0
_FILL_ACTIONS = {
    ActionType.FILL_MISSING_MEAN,
    ActionType.FILL_MISSING_MEDIAN,
    ActionType.FILL_MISSING_MODE,
    ActionType.FILL_MISSING_CONSTANT,
    ActionType.DROP_MISSING_ROWS,
}

# Outlier actions that are no-ops when outlier_count == 0
_OUTLIER_ACTIONS = {
    ActionType.CAP_OUTLIERS_IQR,
    ActionType.DROP_OUTLIER_ROWS,
}


# ── Public API ────────────────────────────────────────────────────────────────

def generate_cleaning_plan(profile: ProfileResult, goal: Optional[str]) -> CleaningPlan:
    # Build column lookup for post-parse guard
    col_meta = {c.name: c for c in profile.columns}
    prompt = _build_cleaning_prompt(profile, goal)
    raw    = _call(prompt, max_tokens=2500)
    plan   = _parse_cleaning_plan(raw, profile)
    plan   = _filter_noop_actions(plan, col_meta)
    return plan


def generate_ml_result(profile: ProfileResult, goal: Optional[str]) -> Tuple[MLResult, str]:
    raw = _call(_build_ml_prompt(profile, goal), max_tokens=2500)
    return _parse_ml_result(raw)


# ── No-op guard ───────────────────────────────────────────────────────────────

def _filter_noop_actions(plan: CleaningPlan, col_meta: dict) -> CleaningPlan:
    """
    Drop actions that are guaranteed to change nothing based on profile stats.
    This prevents the cleaner from running fills on columns with 0 nulls, etc.
    """
    valid = []
    skipped = []

    for action in plan.actions:
        col  = action.column
        atype = action.action

        # Dataset-wide ops always run
        if col is None:
            valid.append(action)
            continue

        meta = col_meta.get(col)
        if meta is None:
            valid.append(action)
            continue

        # Fill on zero-null column → skip
        if atype in _FILL_ACTIONS and (meta.missing_count or 0) == 0:
            skipped.append(f"{atype.value} on {col} (0 nulls)")
            continue

        # Outlier treatment on column with no outliers → skip
        if atype in _OUTLIER_ACTIONS and (meta.outlier_count or 0) == 0:
            skipped.append(f"{atype.value} on {col} (0 outliers)")
            continue

        # Drop constant column → only schedule if actually constant
        if atype == ActionType.DROP_COLUMN and col in []:
            pass  # handled by constant_cols check in prompt

        valid.append(action)

    if skipped:
        note = f" Pre-filtered no-ops: {'; '.join(skipped)}."
        plan = CleaningPlan(
            actions=valid,
            overall_strategy=plan.overall_strategy + note,
            expected_outcome=plan.expected_outcome,
        )
    else:
        plan = CleaningPlan(
            actions=valid,
            overall_strategy=plan.overall_strategy,
            expected_outcome=plan.expected_outcome,
        )

    return plan


# ── Prompt builders ───────────────────────────────────────────────────────────

def _build_cleaning_prompt(profile: ProfileResult, goal: Optional[str]) -> str:
    target   = profile.potential_target or "unknown"
    goal_str = goal or "General data analysis and pattern discovery"

    # Build explicit per-column instructions based on actual profile data
    col_instructions = []
    for c in profile.columns:
        parts = []
        null_count = c.missing_count or 0
        out_count  = c.outlier_count or 0

        if null_count == 0:
            parts.append("DO NOT schedule any fill_missing_* action (0 nulls)")
        else:
            pct = c.missing_pct or 0
            if pct > 50:
                parts.append(f"drop_missing_rows recommended ({null_count} nulls, {pct:.1f}%)")
            elif c.inferred_type == "numerical":
                skew = abs(c.skewness or 0)
                method = "median" if skew > 1 else "mean"
                parts.append(f"fill_missing_{method} ({null_count} nulls)")
            else:
                parts.append(f"fill_missing_mode ({null_count} nulls)")

        if c.inferred_type == "numerical":
            if out_count == 0:
                parts.append("DO NOT schedule cap_outliers_iqr (0 outliers)")
            else:
                parts.append(f"cap_outliers_iqr ({out_count} outliers)")

        if c.name in (profile.constant_cols or []):
            parts.append("drop_column (constant)")
        if c.name in (profile.duplicate_cols or []):
            parts.append("drop_column (duplicate)")

        col_instructions.append(f"  {c.name}: " + " | ".join(parts))

    col_block = "\n".join(col_instructions)

    return f"""User goal: {goal_str}
Target column (DO NOT drop or modify): {target}

Dataset:
- Rows: {profile.n_rows} | Columns: {profile.n_cols}
- Duplicate rows: {profile.n_duplicates}

Per-column instructions (follow EXACTLY):
{col_block}

Available column names: {[c.name for c in profile.columns]}
Allowed action types: {_ACTION_TYPES}

Global rules:
- Never touch the target column "{target}".
- Always schedule drop_duplicates if duplicate rows = {profile.n_duplicates} > 0.
- Set "column" to null for drop_duplicates.
- Only schedule actions explicitly permitted above.

Return this exact JSON:
{{
  "actions": [
    {{"action": "<type>", "column": "<name or null>", "params": {{}}, "reason": "<one sentence>"}}
  ],
  "overall_strategy": "<2-3 sentence summary>",
  "expected_outcome": "<one sentence>"
}}"""


def _build_ml_prompt(profile: ProfileResult, goal: Optional[str]) -> str:
    target   = profile.potential_target or "unknown"
    goal_str = goal or "General data analysis and pattern discovery"

    return f"""User goal: {goal_str}
Dataset: {profile.n_rows} rows x {profile.n_cols} columns
Target column: {target}

Columns:
{_condensed_column_summary(profile)}

Return this exact JSON (exactly 3 models, priority 1 = best):
{{
  "task_type": "<regression|classification|clustering|time_series|anomaly_detection|other>",
  "target_column": "<column name or null>",
  "reasoning": "<2-3 sentences>",
  "recommended_models": [
    {{
      "name": "<model name>",
      "why_it_fits": "<one sentence>",
      "advantages": ["<point>", "<point>"],
      "limitations": ["<point>"],
      "priority": 1
    }}
  ],
  "suggested_features": ["<col>"],
  "preprocessing_notes": "<brief note>",
  "insights": "<3-5 sentences for a non-technical stakeholder>"
}}"""


# ── Groq call ─────────────────────────────────────────────────────────────────

def _call(prompt: str, max_tokens: int) -> dict:
    response = client.chat.completions.create(
        model=settings.groq_model,
        temperature=0,
        max_tokens=max_tokens,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": _SYSTEM},
            {"role": "user",   "content": prompt},
        ],
    )
    return json.loads(response.choices[0].message.content)


# ── Parsers ───────────────────────────────────────────────────────────────────

def _parse_cleaning_plan(raw: dict, profile: ProfileResult) -> CleaningPlan:
    valid   = {c.name for c in profile.columns}
    actions = []

    for item in raw.get("actions", []):
        col    = item.get("column")
        action = item.get("action", "")

        if action not in _ACTION_TYPES:
            continue

        if col is not None and col not in valid:
            col = next((c for c in valid if c.lower() == col.lower()), None)
            if col is None:
                continue

        actions.append(CleaningAction(
            action=ActionType(action),
            column=col,
            params=item.get("params", {}),
            reason=item.get("reason", ""),
        ))

    return CleaningPlan(
        actions=actions,
        overall_strategy=raw.get("overall_strategy", ""),
        expected_outcome=raw.get("expected_outcome", ""),
    )


def _parse_ml_result(raw: dict) -> Tuple[MLResult, str]:
    models = [
        ModelRecommendation(
            name=m["name"],
            why_it_fits=m.get("why_it_fits", ""),
            advantages=m.get("advantages", []),
            limitations=m.get("limitations", []),
            priority=m.get("priority", i + 1),
        )
        for i, m in enumerate(raw.get("recommended_models", []))
    ]
    ml = MLResult(
        task_type=raw.get("task_type", "other"),
        target_column=raw.get("target_column"),
        reasoning=raw.get("reasoning", ""),
        recommended_models=models,
        suggested_features=raw.get("suggested_features", []),
        preprocessing_notes=raw.get("preprocessing_notes", ""),
    )
    return ml, raw.get("insights", "")


# ── Helper ────────────────────────────────────────────────────────────────────

def _condensed_column_summary(profile: ProfileResult) -> str:
    lines = []
    for c in profile.columns:
        if c.inferred_type == "numerical":
            lines.append(
                f"  {c.name} [num] missing={c.missing_pct}% "
                f"mean={c.mean} std={c.std} skew={c.skewness} outliers={c.outlier_count}"
            )
        elif c.inferred_type == "categorical":
            lines.append(
                f"  {c.name} [cat] missing={c.missing_pct}% "
                f"cardinality={c.cardinality} high_card={c.is_high_cardinality}"
            )
        else:
            lines.append(f"  {c.name} [{c.inferred_type}] missing={c.missing_pct}%")
    return "\n".join(lines)

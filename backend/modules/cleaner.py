"""
Cleaner module — deterministic pandas executor.
Every audit entry now includes value-level counts:
  - values_changed : how many cells / rows were actually affected
  - null_before    : nulls in column before (for fill ops)
  - null_after     : nulls in column after  (for fill ops)
  - outliers_before: outlier count before capping
  - outliers_after : outlier count after  capping  (always 0 after IQR cap)
  - rows_removed   : rows dropped (dedup / row-drop ops)

The frontend should use `values_changed == 0` to flag genuine no-ops.
"""
from typing import List, Tuple
import pandas as pd
import numpy as np

from schemas.cleaning import ActionType, CleaningAction, CleaningPlan


def execute(df: pd.DataFrame, plan: CleaningPlan) -> Tuple[pd.DataFrame, List[dict]]:
    df = df.copy()
    audit: List[dict] = []
    for action in plan.actions:
        df, entry = _apply(df, action)
        audit.append(entry)
    return df, audit


# ── Dispatcher ────────────────────────────────────────────────────────────────

def _apply(df: pd.DataFrame, action: CleaningAction) -> Tuple[pd.DataFrame, dict]:
    rows_before = len(df)
    cols_before = len(df.columns)

    # Base entry — will be augmented per action
    entry = {
        "action":          action.action.value,
        "column":          action.column,
        "params":          action.params,
        "reason":          action.reason,
        "status":          "ok",
        "rows_before":     rows_before,
        "rows_after":      rows_before,
        "cols_before":     cols_before,
        "cols_after":      cols_before,
        "values_changed":  0,       # ← KEY: how many cells/rows actually changed
        "null_before":     None,
        "null_after":      None,
        "outliers_before": None,
        "outliers_after":  None,
        "rows_removed":    0,
        "detail":          "",
    }

    try:
        df, entry = _dispatch(df, action, entry)
    except Exception as exc:
        entry["status"] = "skipped"
        entry["detail"] = str(exc)

    entry["rows_after"]  = len(df)
    entry["cols_after"]  = len(df.columns)
    entry["rows_removed"] = entry["rows_before"] - entry["rows_after"]
    return df, entry


def _dispatch(df: pd.DataFrame, a: CleaningAction, entry: dict):
    t = a.action

    if t == ActionType.DROP_COLUMN:
        return _drop_column(df, a.column, entry)

    if t == ActionType.FILL_MISSING_MEAN:
        return _fill_mean(df, a.column, entry)

    if t == ActionType.FILL_MISSING_MEDIAN:
        return _fill_median(df, a.column, entry)

    if t == ActionType.FILL_MISSING_MODE:
        return _fill_mode(df, a.column, entry)

    if t == ActionType.FILL_MISSING_CONSTANT:
        return _fill_constant(df, a.column, a.params.get("value", 0), entry)

    if t == ActionType.DROP_MISSING_ROWS:
        return _drop_missing_rows(df, a.column, entry)

    if t == ActionType.CONVERT_TO_NUMERIC:
        return _convert_numeric(df, a.column, entry)

    if t == ActionType.CONVERT_TO_DATETIME:
        return _convert_datetime(df, a.column, entry)

    if t == ActionType.CONVERT_TO_CATEGORY:
        return _convert_category(df, a.column, entry)

    if t == ActionType.DROP_DUPLICATES:
        return _drop_duplicates(df, entry)

    if t == ActionType.NORMALIZE_CATEGORY:
        return _normalize_category(df, a.column, entry)

    if t == ActionType.CAP_OUTLIERS_IQR:
        return _cap_outliers_iqr(df, a.column, entry)

    if t == ActionType.DROP_OUTLIER_ROWS:
        return _drop_outlier_rows(df, a.column, entry)

    if t == ActionType.RENAME_COLUMN:
        return _rename_column(df, a.column, a.params.get("new_name"), entry)

    raise ValueError(f"Unknown action: {t}")


# ── Helpers ───────────────────────────────────────────────────────────────────

def _require(df, col):
    if col not in df.columns:
        raise KeyError(f"Column '{col}' not found in DataFrame.")


def _iqr_bounds(s: pd.Series):
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    iqr = q3 - q1
    return q1 - 1.5 * iqr, q3 + 1.5 * iqr


def _outlier_count(s: pd.Series) -> int:
    lo, hi = _iqr_bounds(s)
    return int(((s < lo) | (s > hi)).sum())


# ── Action implementations ────────────────────────────────────────────────────

def _drop_column(df, col, e):
    _require(df, col)
    df = df.drop(columns=[col])
    e["values_changed"] = e["rows_before"]   # every row lost this column
    return df, e


def _fill_mean(df, col, e):
    _require(df, col)
    s = pd.to_numeric(df[col], errors="coerce")
    nulls_before = int(s.isna().sum())
    e["null_before"] = nulls_before
    if nulls_before == 0:
        e["detail"] = "No missing values — fill skipped."
        e["values_changed"] = 0
        return df, e
    fill_val = s.mean()
    s = s.fillna(fill_val)
    df[col] = s
    e["null_after"]     = 0
    e["values_changed"] = nulls_before
    return df, e


def _fill_median(df, col, e):
    _require(df, col)
    s = pd.to_numeric(df[col], errors="coerce")
    nulls_before = int(s.isna().sum())
    e["null_before"] = nulls_before
    if nulls_before == 0:
        e["detail"] = "No missing values — fill skipped."
        e["values_changed"] = 0
        return df, e
    fill_val = s.median()
    s = s.fillna(fill_val)
    df[col] = s
    e["null_after"]     = 0
    e["values_changed"] = nulls_before
    return df, e


def _fill_mode(df, col, e):
    _require(df, col)
    nulls_before = int(df[col].isna().sum())
    e["null_before"] = nulls_before
    if nulls_before == 0:
        e["detail"] = "No missing values — fill skipped."
        e["values_changed"] = 0
        return df, e
    mode = df[col].mode()
    if len(mode) > 0:
        df[col] = df[col].fillna(mode[0])
    e["null_after"]     = int(df[col].isna().sum())
    e["values_changed"] = nulls_before - e["null_after"]
    return df, e


def _fill_constant(df, col, value, e):
    _require(df, col)
    nulls_before = int(df[col].isna().sum())
    e["null_before"] = nulls_before
    if nulls_before == 0:
        e["detail"] = "No missing values — fill skipped."
        e["values_changed"] = 0
        return df, e
    df[col] = df[col].fillna(value)
    e["null_after"]     = int(df[col].isna().sum())
    e["values_changed"] = nulls_before - e["null_after"]
    return df, e


def _drop_missing_rows(df, col, e):
    _require(df, col)
    nulls_before = int(df[col].isna().sum())
    e["null_before"] = nulls_before
    if nulls_before == 0:
        e["detail"] = "No missing rows — drop skipped."
        e["values_changed"] = 0
        return df, e
    df = df.dropna(subset=[col]).reset_index(drop=True)
    e["null_after"]     = 0
    e["values_changed"] = nulls_before
    return df, e


def _convert_numeric(df, col, e):
    _require(df, col)
    before = df[col].copy()
    df[col] = pd.to_numeric(df[col], errors="coerce")
    changed = int((df[col] != before).sum())
    e["values_changed"] = changed
    return df, e


def _convert_datetime(df, col, e):
    _require(df, col)
    before_nulls = int(df[col].isna().sum())
    df[col] = pd.to_datetime(df[col], infer_datetime_format=True, errors="coerce")
    after_nulls = int(df[col].isna().sum())
    e["values_changed"] = max(0, (len(df) - before_nulls) - (len(df) - after_nulls) + (len(df) - before_nulls))
    e["values_changed"] = len(df) - before_nulls   # rows successfully converted
    return df, e


def _convert_category(df, col, e):
    _require(df, col)
    df[col] = df[col].astype("category")
    e["values_changed"] = len(df[col].dropna())
    return df, e


def _drop_duplicates(df, e):
    before = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    removed = before - len(df)
    e["values_changed"] = removed
    e["detail"] = f"{removed} duplicate rows removed." if removed else "No duplicates found."
    return df, e


def _normalize_category(df, col, e):
    _require(df, col)
    before = df[col].astype(str).copy()
    df[col] = df[col].astype(str).str.strip().str.lower()
    changed = int((df[col] != before).sum())
    e["values_changed"] = changed
    return df, e


def _cap_outliers_iqr(df, col, e):
    _require(df, col)
    s = pd.to_numeric(df[col], errors="coerce")
    lo, hi = _iqr_bounds(s.dropna())
    outliers_before = int(((s < lo) | (s > hi)).sum())
    e["outliers_before"] = outliers_before

    if outliers_before == 0:
        e["detail"] = "No outliers detected — cap skipped."
        e["values_changed"] = 0
        e["outliers_after"] = 0
        return df, e

    df[col] = s.clip(lower=lo, upper=hi)
    e["outliers_after"]  = 0
    e["values_changed"]  = outliers_before
    e["detail"] = f"Capped {outliers_before} values to [{lo:.4f}, {hi:.4f}]."
    return df, e


def _drop_outlier_rows(df, col, e):
    _require(df, col)
    s = pd.to_numeric(df[col], errors="coerce")
    lo, hi = _iqr_bounds(s.dropna())
    outliers_before = int(((s < lo) | (s > hi)).sum())
    e["outliers_before"] = outliers_before

    if outliers_before == 0:
        e["detail"] = "No outliers — row drop skipped."
        e["values_changed"] = 0
        e["outliers_after"] = 0
        return df, e

    mask = (s >= lo) & (s <= hi)
    df = df[mask].reset_index(drop=True)
    e["outliers_after"]  = 0
    e["values_changed"]  = outliers_before
    e["detail"] = f"Dropped {outliers_before} outlier rows."
    return df, e


def _rename_column(df, col, new_name, e):
    _require(df, col)
    if not new_name:
        raise ValueError("new_name param required for rename_column.")
    df = df.rename(columns={col: new_name})
    e["values_changed"] = len(df)
    return df, e

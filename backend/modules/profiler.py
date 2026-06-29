"""
Profiler module.
Performs a full statistical scan of a DataFrame and returns a ProfileResult.
All operations are deterministic — no LLM involved.
"""
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy import stats as scipy_stats

from schemas.profile import ColumnProfile, ProfileResult

HIGH_CARDINALITY_THRESHOLD = 0.5   # unique / total > 50% → high cardinality
CORRELATION_THRESHOLD = 0.85       # flag pairs above this
TOP_N_VALUES = 10                  # top N category values to store
OUTLIER_MIN_ROWS = 20              # skip outlier detection on very small columns


def profile(df: pd.DataFrame) -> ProfileResult:
    col_profiles = [_profile_column(df[col]) for col in df.columns]
    dup_cols = _find_duplicate_columns(df)
    constant_cols = [cp.name for cp in col_profiles if cp.unique_count <= 1]
    corr_pairs = _find_high_correlations(df)
    target, target_reason = _detect_target(df, col_profiles)

    return ProfileResult(
        n_rows=len(df),
        n_cols=len(df.columns),
        memory_mb=round(df.memory_usage(deep=True).sum() / (1024 ** 2), 3),
        n_duplicates=int(df.duplicated().sum()),
        duplicate_cols=dup_cols,
        constant_cols=constant_cols,
        columns=col_profiles,
        high_correlation_pairs=corr_pairs,
        potential_target=target,
        target_reasoning=target_reason,
    )


# ── Column profiling ──────────────────────────────────────────────────────────

def _profile_column(series: pd.Series) -> ColumnProfile:
    name = str(series.name)
    dtype = str(series.dtype)
    itype = _infer_type(series)
    missing = int(series.isna().sum())
    missing_pct = round(missing / max(len(series), 1) * 100, 2)
    unique = int(series.nunique(dropna=True))

    base = dict(
        name=name,
        dtype=dtype,
        inferred_type=itype,
        missing_count=missing,
        missing_pct=missing_pct,
        unique_count=unique,
    )

    if itype == "numerical":
        return ColumnProfile(**base, **_numerical_stats(series))
    if itype == "categorical":
        return ColumnProfile(**base, **_categorical_stats(series, unique))
    return ColumnProfile(**base)


def _infer_type(series: pd.Series) -> str:
    name = series.name.lower() if isinstance(series.name, str) else ""
    n_total = len(series.dropna())
    n_unique = series.nunique(dropna=True)

    # Boolean check
    clean = series.dropna()
    if pd.api.types.is_bool_dtype(series):
        return "boolean"
    if set(clean.unique()).issubset({0, 1, True, False, "0", "1", "yes", "no", "true", "false"}):
        if n_unique <= 2:
            return "boolean"

    # Datetime
    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime"
    if series.dtype == object:
        sample = clean.head(200)
        try:
            pd.to_datetime(sample, infer_datetime_format=True)
            return "datetime"
        except Exception:
            pass

    # Numeric
    if pd.api.types.is_numeric_dtype(series):
        id_keywords = ["id", "uuid", "key", "ref", "index", "code", "no", "num", "number"]
        if any(kw == name or name.startswith(kw + "_") or name.endswith("_" + kw)
               for kw in id_keywords):
            if n_unique / max(n_total, 1) > 0.9:
                return "id_like"
        return "numerical"

    # Categorical / object
    if series.dtype == object or pd.api.types.is_categorical_dtype(series):
        return "categorical"

    return "unknown"


def _numerical_stats(series: pd.Series) -> dict:
    clean = series.dropna()
    if len(clean) < 2:
        return {}

    q25 = float(clean.quantile(0.25))
    q75 = float(clean.quantile(0.75))
    iqr = q75 - q25
    lower = q25 - 1.5 * iqr
    upper = q75 + 1.5 * iqr
    outlier_count = int(((clean < lower) | (clean > upper)).sum()) if len(clean) >= OUTLIER_MIN_ROWS else 0

    try:
        skew = float(scipy_stats.skew(clean))
    except Exception:
        skew = None

    return dict(
        mean=round(float(clean.mean()), 6),
        median=round(float(clean.median()), 6),
        std=round(float(clean.std()), 6),
        min_val=round(float(clean.min()), 6),
        max_val=round(float(clean.max()), 6),
        q25=round(q25, 6),
        q75=round(q75, 6),
        skewness=round(skew, 4) if skew is not None else None,
        outlier_count=outlier_count,
        outlier_lower=round(lower, 6),
        outlier_upper=round(upper, 6),
    )


def _categorical_stats(series: pd.Series, n_unique: int) -> dict:
    n_total = len(series.dropna())
    top = series.value_counts().head(TOP_N_VALUES).to_dict()
    top = {str(k): int(v) for k, v in top.items()}
    high_card = (n_unique / max(n_total, 1)) > HIGH_CARDINALITY_THRESHOLD
    return dict(
        cardinality=n_unique,
        top_values=top,
        is_high_cardinality=high_card,
    )


# ── Dataset-level checks ──────────────────────────────────────────────────────

def _find_duplicate_columns(df: pd.DataFrame) -> List[str]:
    seen: Dict[str, str] = {}
    dupes = []
    for col in df.columns:
        key = df[col].astype(str).to_numpy(dtype=str).tobytes()
        if key in seen:
            dupes.append(col)
        else:
            seen[key] = col
    return dupes


def _find_high_correlations(df: pd.DataFrame) -> List[dict]:
    num_cols = df.select_dtypes(include="number").columns.tolist()
    if len(num_cols) < 2:
        return []
    corr = df[num_cols].corr().abs()
    pairs = []
    for i in range(len(num_cols)):
        for j in range(i + 1, len(num_cols)):
            val = corr.iloc[i, j]
            if not np.isnan(val) and val >= CORRELATION_THRESHOLD:
                pairs.append({
                    "col_a": num_cols[i],
                    "col_b": num_cols[j],
                    "correlation": round(float(val), 4),
                })
    return pairs


# ── Target detection ──────────────────────────────────────────────────────────

TARGET_KEYWORDS = [
    "target", "label", "output", "churn", "attrition", "price", "salary",
    "revenue", "sales", "default", "fraud", "survived", "outcome",
    "result", "class", "category", "status", "diagnosis", "rating", "score",
]


def _detect_target(df: pd.DataFrame, profiles: List[ColumnProfile]) -> Tuple[Optional[str], Optional[str]]:
    col_names = [p.name.lower() for p in profiles]

    # Exact / substring keyword match
    for kw in TARGET_KEYWORDS:
        for i, name in enumerate(col_names):
            if kw == name or name.endswith("_" + kw) or name.startswith(kw + "_"):
                return profiles[i].name, f"Column name '{profiles[i].name}' matches target keyword '{kw}'."

    # Last column heuristic (common in ML datasets)
    last = profiles[-1]
    if last.inferred_type in ("numerical", "categorical", "boolean") and last.missing_pct < 20:
        return last.name, "Last column heuristic — commonly the target in tabular ML datasets."

    return None, None

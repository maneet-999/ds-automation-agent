from pydantic import BaseModel
from typing import Dict, List, Optional, Any


class ColumnProfile(BaseModel):
    name: str
    dtype: str
    inferred_type: str          # numerical | categorical | datetime | boolean | id_like | unknown
    missing_count: int
    missing_pct: float
    unique_count: int

    # numerical only
    mean: Optional[float] = None
    median: Optional[float] = None
    std: Optional[float] = None
    min_val: Optional[float] = None
    max_val: Optional[float] = None
    q25: Optional[float] = None
    q75: Optional[float] = None
    skewness: Optional[float] = None
    outlier_count: Optional[int] = None
    outlier_lower: Optional[float] = None
    outlier_upper: Optional[float] = None

    # categorical only
    cardinality: Optional[int] = None
    top_values: Optional[Dict[str, int]] = None
    is_high_cardinality: Optional[bool] = None


class ProfileResult(BaseModel):
    n_rows: int
    n_cols: int
    memory_mb: float
    n_duplicates: int
    duplicate_cols: List[str]
    constant_cols: List[str]
    columns: List[ColumnProfile]
    high_correlation_pairs: List[Dict[str, Any]]   # [{col_a, col_b, correlation}]
    potential_target: Optional[str] = None
    target_reasoning: Optional[str] = None

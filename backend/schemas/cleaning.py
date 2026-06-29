from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from enum import Enum


class ActionType(str, Enum):
    DROP_COLUMN          = "drop_column"
    FILL_MISSING_MEAN    = "fill_missing_mean"
    FILL_MISSING_MEDIAN  = "fill_missing_median"
    FILL_MISSING_MODE    = "fill_missing_mode"
    FILL_MISSING_CONSTANT = "fill_missing_constant"
    DROP_MISSING_ROWS    = "drop_missing_rows"
    CONVERT_TO_NUMERIC   = "convert_to_numeric"
    CONVERT_TO_DATETIME  = "convert_to_datetime"
    CONVERT_TO_CATEGORY  = "convert_to_category"
    DROP_DUPLICATES      = "drop_duplicates"
    NORMALIZE_CATEGORY   = "normalize_category"
    CAP_OUTLIERS_IQR     = "cap_outliers_iqr"
    DROP_OUTLIER_ROWS    = "drop_outlier_rows"
    RENAME_COLUMN        = "rename_column"


class CleaningAction(BaseModel):
    action: ActionType
    column: Optional[str] = None   # None for dataset-wide ops (e.g. drop_duplicates)
    params: Dict[str, Any] = {}    # e.g. {"value": 0} or {"new_name": "age_years"}
    reason: str


class CleaningPlan(BaseModel):
    actions: List[CleaningAction]
    overall_strategy: str
    expected_outcome: str

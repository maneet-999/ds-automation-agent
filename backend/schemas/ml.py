from pydantic import BaseModel
from typing import List, Optional


class ModelRecommendation(BaseModel):
    name: str
    why_it_fits: str
    advantages: List[str]
    limitations: List[str]
    priority: int   # 1 = best fit


class MLResult(BaseModel):
    task_type: str          # regression | classification | clustering | time_series | anomaly_detection | other
    target_column: Optional[str]
    reasoning: str
    recommended_models: List[ModelRecommendation]
    suggested_features: List[str]
    preprocessing_notes: str

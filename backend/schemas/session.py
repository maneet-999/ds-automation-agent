from __future__ import annotations
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class PipelineStep(str, Enum):
    IDLE = "idle"
    INGESTION = "ingestion"
    PROFILING = "profiling"
    PLANNING = "planning"
    CLEANING = "cleaning"
    ML_RECOMMENDATION = "ml_recommendation"
    REPORTING = "reporting"
    COMPLETE = "complete"
    FAILED = "failed"


class SessionState(BaseModel):
    session_id: str
    file_path: str
    goal: Optional[str] = None
    status: PipelineStep = PipelineStep.IDLE
    current_step_label: str = "Waiting"
    error: Optional[str] = None

    dataset_summary: Optional[dict] = None
    profile: Optional[dict] = None
    cleaning_plan: Optional[dict] = None
    audit_log: List[dict] = Field(default_factory=list)
    cleaned_file_path: Optional[str] = None
    ml_result: Optional[dict] = None
    insights: Optional[str] = None
    report_path: Optional[str] = None

    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None

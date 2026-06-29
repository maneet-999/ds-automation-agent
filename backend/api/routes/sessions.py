"""
API routes.
POST /upload  → create session, trigger pipeline in background
GET  /sessions/{session_id}/status  → poll pipeline progress
GET  /sessions/{session_id}/report  → download PDF when complete
GET  /sessions/{session_id}/results → full JSON results for Streamlit
"""
import os
import uuid

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse

from core import pipeline, session_store as store
from core.config import settings
from schemas.session import PipelineStep

router = APIRouter()


# ── Upload + trigger ──────────────────────────────────────────────────────────

@router.post("/upload", status_code=202)
async def upload(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    goal: str = Form(default=""),
):
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted.")

    session_id = str(uuid.uuid4())
    session_dir = os.path.join(settings.storage_dir, session_id)
    os.makedirs(session_dir, exist_ok=True)

    file_path = os.path.join(session_dir, "raw.csv")
    content = await file.read()
    with open(file_path, "wb") as f:
        f.write(content)

    goal_clean = goal.strip() or None
    store.create_session(session_id, file_path, goal_clean)

    background_tasks.add_task(pipeline.run, session_id)

    return {"session_id": session_id, "status": "processing"}


# ── Status polling ────────────────────────────────────────────────────────────

@router.get("/sessions/{session_id}/status")
def get_status(session_id: str):
    state = _get_or_404(session_id)
    return {
        "session_id": session_id,
        "status": state.status,
        "current_step": state.current_step_label,
        "error": state.error,
        "created_at": state.created_at,
        "completed_at": state.completed_at,
    }


# ── PDF download ──────────────────────────────────────────────────────────────

@router.get("/sessions/{session_id}/report")
def download_report(session_id: str):
    state = _get_or_404(session_id)

    if state.status == PipelineStep.FAILED:
        raise HTTPException(status_code=500, detail=f"Pipeline failed: {state.error}")

    if state.status != PipelineStep.COMPLETE:
        raise HTTPException(
            status_code=202,
            detail=f"Report not ready yet. Current step: {state.current_step_label}",
        )

    if not state.report_path or not os.path.exists(state.report_path):
        raise HTTPException(status_code=404, detail="Report file not found.")

    return FileResponse(
        state.report_path,
        media_type="application/pdf",
        filename=f"ds_report_{session_id[:8]}.pdf",
    )


# ── Full JSON results (for Streamlit dashboard) ───────────────────────────────

@router.get("/sessions/{session_id}/results")
def get_results(session_id: str):
    state = _get_or_404(session_id)

    if state.status not in (PipelineStep.COMPLETE, PipelineStep.FAILED):
        return JSONResponse(
            status_code=202,
            content={"detail": "Pipeline still running.", "status": state.status},
        )

    return {
        "session_id": session_id,
        "status": state.status,
        "goal": state.goal,
        "dataset_summary": state.dataset_summary,
        "profile": state.profile,
        "cleaning_plan": state.cleaning_plan,
        "audit_log": state.audit_log,
        "ml_result": state.ml_result,
        "insights": state.insights,
        "report_ready": bool(state.report_path),
        "error": state.error,
    }


# ── Cleaned CSV download (for Streamlit) ──────────────────────────────────────

@router.get("/sessions/{session_id}/cleaned-csv")
def download_cleaned_csv(session_id: str):
    state = _get_or_404(session_id)
    if not state.cleaned_file_path or not os.path.exists(state.cleaned_file_path):
        raise HTTPException(status_code=404, detail="Cleaned CSV not available yet.")
    return FileResponse(
        state.cleaned_file_path,
        media_type="text/csv",
        filename=f"cleaned_{session_id[:8]}.csv",
    )


# ── Helper ────────────────────────────────────────────────────────────────────

def _get_or_404(session_id: str):
    state = store.get_session(session_id)
    if not state:
        raise HTTPException(status_code=404, detail="Session not found.")
    return state

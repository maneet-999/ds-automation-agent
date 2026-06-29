"""
Pipeline orchestrator.
Called as a FastAPI BackgroundTask after upload.
Runs every step in sequence, updating session state along the way.
"""
from datetime import datetime

from core import session_store as store
from schemas.session import PipelineStep
from modules import ingestion, profiler, llm_planner, cleaner, reporter


def run(session_id: str) -> None:
    try:
        _run_pipeline(session_id)
    except Exception as exc:
        store.set_failed(session_id, str(exc))
        raise


def _run_pipeline(session_id: str) -> None:
    state = store.get_session(session_id)

    # ── 1. Ingestion ────────────────────────────────────────────────
    store.set_step(session_id, PipelineStep.INGESTION, "Loading and validating dataset")
    df, summary = ingestion.load(state.file_path)
    state = store.get_session(session_id)
    state.dataset_summary = summary
    store.update_session(state)

    # ── 2. Profiling ─────────────────────────────────────────────────
    store.set_step(session_id, PipelineStep.PROFILING, "Profiling dataset")
    profile = profiler.profile(df)
    state = store.get_session(session_id)
    state.profile = profile.model_dump()
    store.update_session(state)

    # ── 3. LLM Cleaning Plan ─────────────────────────────────────────
    store.set_step(session_id, PipelineStep.PLANNING, "Generating cleaning plan")
    plan = llm_planner.generate_cleaning_plan(profile, state.goal)
    state = store.get_session(session_id)
    state.cleaning_plan = plan.model_dump()
    store.update_session(state)

    # ── 4. Cleaning ───────────────────────────────────────────────────
    store.set_step(session_id, PipelineStep.CLEANING, "Executing cleaning plan")
    cleaned_df, audit_log = cleaner.execute(df, plan)
    import os
    cleaned_path = os.path.join("storage", "sessions", session_id, "cleaned.csv")
    cleaned_df.to_csv(cleaned_path, index=False)
    state = store.get_session(session_id)
    state.cleaned_file_path = cleaned_path
    state.audit_log = audit_log
    store.update_session(state)

    # ── 5. ML Recommendation ──────────────────────────────────────────
    store.set_step(session_id, PipelineStep.ML_RECOMMENDATION, "Identifying ML task and models")
    cleaned_profile = profiler.profile(cleaned_df)
    ml_result, insights = llm_planner.generate_ml_result(cleaned_profile, state.goal)
    state = store.get_session(session_id)
    state.ml_result = ml_result.model_dump()
    state.insights = insights
    store.update_session(state)

    # ── 6. Report ─────────────────────────────────────────────────────
    store.set_step(session_id, PipelineStep.REPORTING, "Generating PDF report")
    report_path = reporter.generate(state)
    state = store.get_session(session_id)
    state.report_path = report_path
    state.status = PipelineStep.COMPLETE
    state.current_step_label = "Done"
    state.completed_at = datetime.utcnow()
    store.update_session(state)

import json
import os
from typing import Optional
from datetime import datetime

from schemas.session import SessionState, PipelineStep
from core.config import settings

_store: dict[str, dict] = {}


def _session_dir(session_id: str) -> str:
    path = os.path.join(settings.storage_dir, session_id)
    os.makedirs(path, exist_ok=True)
    return path


def _state_path(session_id: str) -> str:
    return os.path.join(_session_dir(session_id), "state.json")


def _persist(state: SessionState) -> None:
    with open(_state_path(state.session_id), "w") as f:
        json.dump(state.model_dump(), f, default=str, indent=2)


def create_session(session_id: str, file_path: str, goal: Optional[str]) -> SessionState:
    state = SessionState(session_id=session_id, file_path=file_path, goal=goal)
    _store[session_id] = state.model_dump()
    _persist(state)
    return state


def get_session(session_id: str) -> Optional[SessionState]:
    if session_id in _store:
        return SessionState(**_store[session_id])
    path = _state_path(session_id)
    if os.path.exists(path):
        with open(path) as f:
            data = json.load(f)
        _store[session_id] = data
        return SessionState(**data)
    return None


def update_session(state: SessionState) -> None:
    _store[state.session_id] = state.model_dump()
    _persist(state)


def set_step(session_id: str, step: PipelineStep, label: str) -> SessionState:
    state = get_session(session_id)
    state.status = step
    state.current_step_label = label
    update_session(state)
    return state


def set_failed(session_id: str, error: str) -> SessionState:
    state = get_session(session_id)
    state.status = PipelineStep.FAILED
    state.error = error
    update_session(state)
    return state

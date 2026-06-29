"""
DS Automation Agent — FastAPI entry point.

Start with:
    uvicorn main:app --reload --port 8000

Docs at:
    http://localhost:8000/docs
"""
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes.sessions import router

# Ensure storage dir exists on startup
os.makedirs("storage/sessions", exist_ok=True)

app = FastAPI(
    title="DS Automation Agent",
    description="Upload a CSV, get automated profiling, cleaning, ML recommendations and a PDF report.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # tighten this when deploying
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, tags=["pipeline"])


@app.get("/")
def root():
    return {"status": "ok", "service": "DS Automation Agent", "docs": "/docs"}


@app.get("/health")
def health():
    return {"status": "ok"}

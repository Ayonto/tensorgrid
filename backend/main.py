"""TensorGrid backend — this developer's project (Md. Shakibul Islam · 23301399).

Features in this project:  F1 GPU Marketplace & Node Management · F4 AI Resource Estimation ·
F8 Job Submission.
Runs on port 1399 (last four digits of the student id).

Run from this backend/ folder:
    uvicorn main:app --reload --port 1399
or:
    python main.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import Base, engine
import models  # noqa: F401  (registers the shared schema)
from routers import auth, estimate, jobs, nodes

PORT = 1399

Base.metadata.create_all(bind=engine)

app = FastAPI(title="TensorGrid API — Marketplace, Estimation & Jobs (F1, F4, F8)", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.include_router(auth.router)
app.include_router(nodes.router)
app.include_router(estimate.router)
app.include_router(jobs.router)


@app.get("/", tags=["meta"])
def root():
    return {"service": "TensorGrid API", "features": ["F1 Marketplace & Nodes", "F4 Resource Estimation", "F8 Job Submission"],
            "docs": "/docs", "port": PORT}


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)

"""TensorGrid backend — this developer's project (Junaed Ahmed · 23301371).

Features in this project:  F2 Accounts & RBAC · F12 Administration & Platform Monitoring.
Runs on port 1371 (last four digits of the student id).

Run from this backend/ folder:
    uvicorn main:app --reload --port 1371
or:
    python main.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import Base, engine
import models  # noqa: F401
from routers import accounts, admin, auth

PORT = 1371

Base.metadata.create_all(bind=engine)

app = FastAPI(title="TensorGrid API — Accounts & Admin (F2, F12)", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.include_router(auth.router)
app.include_router(accounts.router)
app.include_router(admin.router)
app.include_router(admin.complaints_router)


@app.get("/", tags=["meta"])
def root():
    return {"service": "TensorGrid API", "features": ["F2 Accounts & RBAC", "F12 Administration"],
            "docs": "/docs", "port": PORT}


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)

"""TensorGrid backend — this developer's project (Mehedi Hasan · 23301352).

Features in this project:  F7 Wallet, Escrow & Billing · F11 Rentals & Fixed Hourly Pricing.
Runs on port 1352 (last four digits of the student id).

Run from this backend/ folder:
    uvicorn main:app --reload --port 1352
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
from routers import auth, rentals, wallet, workspace

PORT = 1352

Base.metadata.create_all(bind=engine)

app = FastAPI(title="TensorGrid API — Wallet & Rentals (F7, F11)", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.include_router(auth.router)
app.include_router(wallet.router)
app.include_router(rentals.router)
app.include_router(workspace.router)


@app.get("/", tags=["meta"])
def root():
    return {"service": "TensorGrid API", "features": ["F3 Workspace Isolation", "F7 Wallet & Billing", "F11 Rentals & Pricing"],
            "docs": "/docs", "port": PORT}


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)

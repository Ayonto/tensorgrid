"""TensorGrid API. Run from backend/ with python -m uvicorn main:app --reload."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import FRONTEND_URL, ON_RENDER
from database import Base, engine
import models  # noqa: F401
from routers import accounts, admin, auth, jobs, nodes, rentals, wallet, workspace
import node_health
from routers import drive_workspaces, estimate, telemetry

PORT = int(os.getenv("PORT", "8000"))

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="TensorGrid API",
    version="1.0.0",
    description=("Sign in via /auth/google and enter the session token in Authorize. "
                 "All /admin routes require an active administrator. Workers use X-Agent-Key. "
                 "Timestamps are UTC and wallet amounts are in BDT."),
    lifespan=node_health.lifespan,
)

app.add_middleware(
    CORSMiddleware, allow_origins=[FRONTEND_URL] if ON_RENDER else ["*"],
    allow_methods=["*"], allow_headers=["*"],
)
app.include_router(auth.router)
app.include_router(accounts.router)
app.include_router(admin.router)
app.include_router(admin.complaints_router)
app.include_router(nodes.router)
app.include_router(jobs.router)
app.include_router(workspace.router)
app.include_router(wallet.router)
app.include_router(rentals.router)
app.include_router(telemetry.router)
app.include_router(estimate.router)
app.include_router(drive_workspaces.router)

@app.get("/", tags=["meta"])
def root():
    return {
        "service": "TensorGrid API",
        "features": [
            "F1 Marketplace & Nodes", "F2 Accounts & RBAC", "F3 Workspace Isolation",
            "F4 Resource Estimation", "F5 Worker Agent & Telemetry", "F6 Drive Workspaces",
            "F7 Wallet & Billing", "F8 Job Submission", "F9 Training Studio",
            "F11 Rentals & Pricing", "F12 Administration", "Training Job Queue Management",
        ],
        "docs": "/docs",
        "port": PORT,
    }


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)

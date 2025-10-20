"""Minimal signing backend for the Chrome extension.

Usage
- pip install fastapi uvicorn
- export SIGN_SECRET="change-me"
- uvicorn fastapi_server:app --host 0.0.0.0 --port 8080

This exposes GET /sign?url=<raw-url> and returns {"signed": "<signed-url>"}.
"""
from __future__ import annotations

import os

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware

from steamship_langchain.tools import HmacURLSigner

SECRET = os.getenv("SIGN_SECRET", "change-me")
API_KEY = os.getenv("API_KEY", "")
ALLOWED_ORIGINS = ["*"]  # Restrict in production

app = FastAPI(title="Signed Download API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

signer = HmacURLSigner(secret=SECRET, expires_in_seconds=int(os.getenv("EXPIRES", "3600")))


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.get("/sign")
def sign(url: str = Query(..., description="Raw URL to sign"), request: Request = None) -> dict:  # type: ignore[assignment]
    if API_KEY:
        provided = request.headers.get("x-api-key") if request else None
        if provided != API_KEY:
            raise HTTPException(status_code=401, detail="invalid api key")

    signed = signer.sign_url(url)
    return {"signed": signed}

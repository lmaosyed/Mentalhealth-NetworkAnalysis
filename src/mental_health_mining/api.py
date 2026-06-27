from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .pipeline import run_pipeline

app = FastAPI(title="Mental Health Risk Mining API", version="0.1.0")


class RunRequest(BaseModel):
    input_path: str = "data/sample_reddit_posts.csv"
    output_dir: str = "outputs/api_run"
    salt: str = "webmining-demo"


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/runs")
def create_run(request: RunRequest) -> dict[str, object]:
    input_path = Path(request.input_path)
    if not input_path.exists():
        raise HTTPException(status_code=404, detail=f"Input file not found: {input_path}")
    return run_pipeline(input_path, request.output_dir, salt=request.salt)

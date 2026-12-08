import json
import os
from contextlib import asynccontextmanager
from pathlib import Path
from time import perf_counter
from typing import Literal, Annotated
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict, StringConstraints
from .model import Baseline
from . import transformer
from .candidates import candidates, choose

ROOT = Path(__file__).resolve().parents[1]


class Query(BaseModel):
    model_config = ConfigDict(extra="forbid")
    recent: list[
        Annotated[
            str, StringConstraints(max_length=64, pattern=r"^[A-Za-z]+(?:'[A-Za-z]+)*$")
        ]
    ] = Field(default_factory=list, max_length=48)
    pool_size: Literal[12, 24, 48] = 12
    context: str = Field(default="", max_length=512)
    prefix: str = Field(
        default="", max_length=64, pattern=r"^(?:[a-zA-Z]+(?:['’][a-zA-Z]+)*['’]?)?$"
    )
    model: Literal["ngram", "transformer"] = "ngram"


@asynccontextmanager
async def lifespan(app):
    base = Baseline.load(
        os.environ.get("WORDAHEAD_MODEL", ROOT / "assets/gutenberg-demo.json.gz")
    )
    app.state.models = {"ngram": base}
    if os.environ.get("WORDAHEAD_DISABLE_TRANSFORMER") != "1":
        try:
            app.state.models["transformer"] = transformer.load(base)
        except (ImportError, OSError, ValueError, RuntimeError):
            pass
    yield


app = FastAPI(title="WordAhead", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.middleware("http")
async def bounded(request: Request, call_next):
    if request.method == "POST":
        data = bytearray()
        async for chunk in request.stream():
            if len(data) + len(chunk) > 8192:
                return JSONResponse({"detail": "Request exceeds 8192 bytes"}, 413)
            data.extend(chunk)
        request._body = bytes(data)
    return await call_next(request)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse({"detail": "Invalid model, context, or English prefix"}, 422)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/models")
def models():
    return {
        "corpus": app.state.models["ngram"].meta["corpus"],
        "models": {k: k in app.state.models for k in ("ngram", "transformer")},
    }


@app.post("/api/predict")
def predict(q: Query):
    engine = app.state.models.get(q.model)
    if engine is None:
        raise HTTPException(
            503,
            "Transformer unavailable. Install its dependencies and cache the checkpoint.",
        )
    start = perf_counter()
    pool, uncertain = candidates(
        app.state.models["ngram"], q.context, q.prefix, q.recent, q.pool_size, 1
    )
    suggestions = choose(pool, engine if q.model == "transformer" else None, q.context)
    return dict(
        model=q.model,
        uncertain=uncertain,
        mode="prefix" if q.prefix else "next",
        suggestions=suggestions,
        inference_ms=(perf_counter() - start) * 1000,
    )


@app.get("/api/benchmark")
def benchmark():
    path = Path(os.environ.get("WORDAHEAD_REPORT", ROOT / "assets/benchmark.json"))
    if not path.exists():
        raise HTTPException(404, "No saved benchmark")
    return json.loads(path.read_text(encoding="utf8"))


@app.get("/api/experiment")
def experiment():
    path = ROOT / "assets/experiment.json"
    if not path.exists():
        raise HTTPException(404, "Run the candidate experiment first")
    return json.loads(path.read_text())


if (ROOT / "web/dist").exists():
    app.mount("/", StaticFiles(directory=ROOT / "web/dist", html=True), name="editor")

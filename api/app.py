"""HTTP API in front of the policy query engine.

    .venv/bin/uvicorn api.app:app --host 127.0.0.1 --port 8000
"""

import re
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, field_validator

from rag import build_query_engine, format_response
from rag.formatting import confidence_percent


class AskRequest(BaseModel):
    question: str

    @field_validator("question")
    @classmethod
    def question_not_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Question is required")
        return cleaned


class AskResponse(BaseModel):
    answer: str
    source: str | None
    confidence: int | None = None


def split_formatted(text: str) -> tuple[str, str | None]:
    match = re.search(r"(?is)^Answer:\s*(.*?)(?:\nSource:\s*(.*))?$", text.strip())
    if not match:
        return text.strip(), None
    source = (match.group(2) or "").strip()
    if not source or source.lower() == "none":
        return match.group(1).strip(), None
    return match.group(1).strip(), source


def error_body(code: str, message: str, details: list | None = None) -> dict:
    error = {"code": code, "message": message}
    if details is not None:
        error["details"] = details
    return {"error": error}


def create_app(engine=None) -> FastAPI:
    """Build the API. Tests pass an engine; the server loads the real one."""

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if engine is None:
            loaded, status = build_query_engine()
        else:
            loaded, status = engine, "Using provided engine"
        app.state.engine = loaded
        app.state.status = status
        yield

    app = FastAPI(title="Policy Assistant", lifespan=lifespan)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request, exc: RequestValidationError):
        details = [
            {
                "loc": [str(part) for part in err.get("loc", ())],
                "msg": str(err.get("msg", "")),
            }
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content=error_body("VALIDATION_ERROR", "Question is required", details),
        )

    @app.post("/ask", response_model=AskResponse)
    def ask(body: AskRequest):
        try:
            raw = app.state.engine.query(body.question)
            formatted = format_response(raw)
        except Exception:
            return JSONResponse(
                status_code=500,
                content=error_body("QUERY_FAILED", "Could not answer that question"),
            )
        answer, source = split_formatted(formatted)
        return AskResponse(
            answer=answer,
            source=source,
            confidence=confidence_percent(raw, source),
        )

    return app


app = create_app()

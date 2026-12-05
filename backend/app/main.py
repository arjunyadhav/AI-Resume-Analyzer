"""HTTP API and production single-page application."""
import os
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from .analysis import analyze
from .documents import MAX_FILE, extract_resume
from .reports import render_report

MAX_REQUEST = MAX_FILE + 96 * 1024
MAX_DESCRIPTION = 12_000


class RequestLimit:
    """Bound multipart bodies even when Content-Length is absent."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST" or not scope["path"].startswith("/api/"):
            await self.app(scope, receive, send)
            return
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body.extend(message.get("body", b""))
            if len(body) > MAX_REQUEST:
                await JSONResponse({"detail": "Request is too large. The upload limit is 5 MB."}, status_code=413)(scope, receive, send)
                return
            if not message.get("more_body"):
                break

        async def replay():
            if body is None:
                return await receive()
            return consume()

        def consume():
            nonlocal body
            message = {"type": "http.request", "body": bytes(body), "more_body": False}
            body = None
            return message

        await self.app(scope, replay, send)


app = FastAPI(title="AI Resume Analyzer", version="1.0.0", docs_url="/api/docs",
              redoc_url=None, openapi_url="/api/openapi.json")
app.add_middleware(RequestLimit)


@app.middleware("http")
async def protect_api_responses(request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.get("/api/health")
def health():
    return {"status": "ok"}


def run_analysis(resume, job_description):
    if len(job_description) > MAX_DESCRIPTION:
        raise HTTPException(422, "The job description must be at most 12,000 characters.")
    filename = resume.filename or ""
    data = resume.file.read(MAX_FILE + 1)
    try:
        text, meta = extract_resume(filename, data)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return analyze(text, meta, job_description)


@app.post("/api/analyze")
def analyze_resume(resume: UploadFile = File(...), job_description: str = Form("")):
    return run_analysis(resume, job_description)


@app.post("/api/report")
def download_report(resume: UploadFile = File(...), job_description: str = Form("")):
    return Response(render_report(run_analysis(resume, job_description)), media_type="application/pdf",
                    headers={"Content-Disposition": 'attachment; filename="resume-analysis.pdf"'})


ui_dir = Path(os.environ.get("RESUME_UI_DIR", Path(__file__).resolve().parents[2] / "frontend" / "dist"))
if ui_dir.is_dir():
    app.mount("/", StaticFiles(directory=ui_dir, html=True), name="dashboard")


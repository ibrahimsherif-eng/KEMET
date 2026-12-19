from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from backend.guide import router as guide_router
from backend.key_settings import router as key_settings_router
from backend.previews import preview_path, preview_url
from backend.recognition_pipeline import analyze_upload
from backend.schemas.api import ChatRequest, ChatResponse
from heritage_ai.common.config import ROOT, config
from heritage_ai.common.gemini import GeminiError, configured
from heritage_ai.cv.image_pipeline import decode_image
from heritage_ai.cv.inference import Recognizer
from heritage_ai.nlp.action_planner import plan
from heritage_ai.rag.catalog import display_order, display_record
from heritage_ai.rag.guide import fallback, respond
from heritage_ai.rag.knowledge import load_knowledge

load_dotenv(ROOT / ".env")
settings = config("backend")
recognizer = Recognizer()


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_knowledge()
    yield


app = FastAPI(title="Kemet Heritage Guide", version="0.1.0", lifespan=lifespan)
app.include_router(guide_router)
app.include_router(key_settings_router)
app.add_middleware(CORSMiddleware, allow_origins=settings["allowed_origins"],
                   allow_methods=["GET", "POST", "PUT", "DELETE"],
                   allow_headers=["Content-Type"])


@app.middleware("http")
async def fresh_frontend_html(request: Request, call_next):
    response = await call_next(request)
    if response.headers.get("content-type", "").startswith("text/html"):
        response.headers["Cache-Control"] = "no-cache, must-revalidate"
    return response


@app.get("/api/health")
def health():
    artifacts, _ = load_knowledge()
    return {"status": "ok", "recognition": recognizer.status(),
            "chat": "gemini" if configured() else "local",
            "artifacts": len(artifacts),
            "sourced_artifacts": sum(bool(a.facts) for a in artifacts.values())}


@app.get("/api/artifacts")
def artifacts():
    records, _ = load_knowledge()
    return [display_record(a, preview_url(a.id)) for a in display_order(records)]


@app.get("/api/artifacts/{artifact_id}")
def artifact(artifact_id: str):
    records, sources = load_knowledge()
    if artifact_id not in records:
        raise HTTPException(404, "Artifact not found.")
    record = records[artifact_id]
    return {**display_record(record, preview_url(record.id)), "sources": {
        fact.source_id: sources[fact.source_id].model_dump(mode="json") for fact in record.facts
    }}


@app.get("/api/artifacts/{artifact_id}/image")
def artifact_image(artifact_id: str):
    if artifact_id not in load_knowledge()[0]:
        raise HTTPException(404, "Artifact not found.")
    path = preview_path(artifact_id)
    if not path:
        raise HTTPException(404, "No reference image is available.")
    return FileResponse(path, headers={"Cache-Control": "public, max-age=3600"})


@app.post("/api/chat", response_model=ChatResponse)
async def chat(body: ChatRequest):
    if body.artifact_id not in load_knowledge()[0] and not body.artifact_name:
        raise HTTPException(404, "Artifact not found.")
    actions = plan(body.question)
    if actions:
        text = ("تم تحديث العرض التوضيحي." if body.language == "ar"
                else "Updated the study model view.")
        return ChatResponse(answer=text, grounded=False, citations=[], actions=actions)
    try:
        reply = await respond(body.artifact_id, body.question, body.language,
                              [turn.model_dump() for turn in body.history], body.image_evidence,
                              body.artifact_name)
    except GeminiError as error:
        if error.status in {429, 503, 504} and body.artifact_id in load_knowledge()[0]:
            reply = fallback(body.artifact_id, body.question, body.language,
                             body.image_evidence, error)
            return ChatResponse(**reply, actions=[])
        raise HTTPException(error.status, str(error), headers={
            "Retry-After": str(error.retry_after)} if error.retry_after else None) from None
    return ChatResponse(**reply, actions=[])


@app.post("/api/recognize")
async def recognize(request: Request):
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > settings["max_upload_bytes"]:
            raise HTTPException(413, "Image must be no larger than 8 MB.")
        data.extend(chunk)
    try:
        image = await run_in_threadpool(decode_image, bytes(data), settings["max_image_pixels"])
    except ValueError as error:
        raise HTTPException(400, str(error)) from error
    try:
        result = await run_in_threadpool(analyze_upload, image, recognizer)
    except RuntimeError as error:
        raise HTTPException(503, str(error)) from error
    finally:
        image.close()
    return result


# Build with npm run build; then one server serves both UI and API.
if (ROOT / "frontend/dist").is_dir():
    app.mount("/", StaticFiles(directory=ROOT / "frontend/dist", html=True), name="frontend")

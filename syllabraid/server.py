"""Local-only browser UI with a serial worker and same-origin write barrier."""

from __future__ import annotations

import logging
import os
import re
import shutil
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from importlib.util import find_spec
from pathlib import Path
from typing import Annotated

import psutil
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from filelock import FileLock, Timeout
from pydantic import ValidationError

from syllabraid_proof.intervals import ExactLimitError

from . import cloud, jobs, models, proof
from .config import Settings, languages_for
from .engine import read, save
from .exports import FORMATS, export

app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None)
queue = ThreadPoolExecutor(max_workers=1)
active: set[str] = set()
downloads: dict[str, str] = {}
lock = threading.Lock()
web = Path(__file__).parent / "web"


@app.middleware("http")
async def guard(request: Request, call_next):
    host = request.headers.get("host", "")
    if not re.fullmatch(r"(?:localhost|127\.0\.0\.1)(?::\d{1,5})?", host):
        return Response(status_code=403)
    if request.method not in ("GET", "HEAD") and (
        request.headers.get("x-syllabraid") != "1"
        or request.headers.get("origin", "http://" + host) != "http://" + host
    ):
        return Response(status_code=403)
    if request.url.path in ("/api/import", "/api/jobs") and request.method == "POST":
        # Refuse oversized browser uploads before multipart spooling. Local
        # users with larger media can still stream through the CLI.
        size = request.headers.get("content-length", "")
        if not re.fullmatch(r"[0-9]{1,12}", size):
            return JSONResponse({"detail": "A valid upload length is required."}, 411)
        if int(size) > 8 * 1024**3:
            return JSONResponse(
                {"detail": "Upload exceeds 8 GiB. Use the local CLI for larger files."}, 413
            )
    response = await call_next(request)
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Cross-Origin-Resource-Policy": "same-origin",
            "Referrer-Policy": "no-referrer",
            "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
        }
    )
    return response


@app.exception_handler(RequestValidationError)
async def invalid_input(request, exc):
    # Never echo a malformed body, a transcript fragment or unknown field.
    return JSONResponse({"detail": "Invalid request fields. Check types, lengths and ranges."}, 422)


@app.exception_handler(ValueError)
@app.exception_handler(FileNotFoundError)
async def missing(request, exc):
    return JSONResponse({"detail": "File not found"}, 404)


def submit(uid: str, resume: bool = False, consent: bool = False) -> None:
    def work():
        try:
            jobs.run(uid)
        except (jobs.Cancelled, Timeout):
            pass
        except Exception:  # noqa: BLE001 - keep the worker alive
            logging.getLogger(__name__).error("worker_failed id=%s", uid)
        finally:
            with lock:
                active.discard(uid)

    with lock:
        if uid in active:
            raise HTTPException(409, "Already queued")
        if resume:
            try:
                jobs.resume(uid, consent=consent)
            except (Timeout, ValueError):
                raise HTTPException(409, "Job busy or finished")
        active.add(uid)
        queue.submit(work)


def gpu_stats() -> str | None:
    binary = shutil.which("nvidia-smi")
    if not binary:
        return None
    try:
        out = subprocess.check_output(
            [
                binary,
                "--query-gpu=name,utilization.gpu,memory.used,memory.total",
                "--format=csv,noheader,nounits",
            ],
            timeout=2,
            env={k: v for k, v in os.environ.items() if k.upper() != "OPENAI_API_KEY"},
            text=True,
            stderr=subprocess.DEVNULL,
        )
        name, busy, used, total = out.splitlines()[0].split(", ")
        return f"{name} · {busy}% · {used}/{total} MiB"
    except (IndexError, ValueError, OSError, subprocess.SubprocessError):
        return None


@app.get("/api/status")
def status():
    states = jobs.all_jobs()
    for item in states:
        item["settings"] = {"mode": item["settings"]["mode"]}
    with lock:
        for item in states:
            if item["status"] == "queued" and item["id"] not in active:
                item.update(status="interrupted", stage="Interrupted")
        installs = downloads.copy()
    return {
        "jobs": states,
        "models": {n: models.installed(n) for n in [*models.ASR, "speakers"]},
        "downloads": installs,
        "cpu": psutil.cpu_percent(),
        "ram": psutil.virtual_memory().percent,
        "gpu": gpu_stats(),
        "languages": {n: sorted(languages_for(n)) for n in models.ASR},
        "key": cloud.enabled(),
        "formats": FORMATS,
        "parakeet": bool(find_spec("onnx_asr")),
        "speakers": bool(find_spec("sherpa_onnx")),
    }


@app.post("/api/models/{name}")
def download(name: str):
    if name not in (*models.ASR, "speakers"):
        raise HTTPException(404)

    def work():
        try:
            models.install(name)
            with lock:
                downloads.pop(name, None)
        except Exception as exc:  # noqa: BLE001 - report installer failures
            logging.getLogger(__name__).error(
                "install_failed model=%s error=%s", name, type(exc).__name__
            )
            with lock:
                downloads[name] = "failed"

    with lock:
        if downloads.get(name) != "installing":
            downloads[name] = "installing"
            queue.submit(work)
    return {"queued": True}


@app.post("/api/jobs")
def create(file: Annotated[UploadFile, File()], settings: Annotated[str, Form()]):
    try:
        s = Settings.model_validate_json(settings)
        uid = jobs.create(file.filename or "Recording", file.file, s)
    except ValidationError as e:
        raise HTTPException(422, e.errors()[0]["msg"])
    except ValueError as e:
        raise HTTPException(400, str(e))
    submit(uid)
    return {"id": uid}


@app.post("/api/jobs/{uid}/cancel")
def cancel(uid: str):
    (jobs.path(uid) / "cancel").touch()
    return {"ok": True}


@app.post("/api/jobs/{uid}/resume")
def resume(uid: str, consent: bool = False):
    submit(uid, resume=True, consent=consent)
    return {"ok": True}


@app.delete("/api/jobs/{uid}")
def remove(uid: str):
    p = jobs.path(uid)
    with lock:
        if uid in active:
            raise HTTPException(409, "Cancel and wait first")
        try:
            with jobs.job_lock(p):
                trash = p.with_name("deleting-" + uid)
                p.rename(trash)
        except Timeout:
            raise HTTPException(409, "Job busy")
        shutil.rmtree(trash)
    return {"ok": True}


@app.get("/api/jobs/{uid}/audio")
def audio(uid: str):
    return FileResponse(jobs.path(uid) / "audio.wav", media_type="audio/wav")


@app.get("/api/jobs/{uid}/result")
def result(uid: str):
    return read(jobs.path(uid) / "result.json")


@app.post("/api/demo")
def demo():
    return {"id": proof.completed("Art criticism · LibriSpeech demo")}


@app.exception_handler(ExactLimitError)
async def exact_limit(request, exc):
    return JSONResponse(
        {
            "detail": "Exact scheduling exceeds the 64 million cell limit. Choose Auto or reduce the budget. Your saved progress is unchanged."
        },
        422,
    )


@app.post("/api/import")
def imported(
    transcript: Annotated[UploadFile, File()],
    file: Annotated[UploadFile | None, File()] = None,
    glossary: Annotated[str, Form(max_length=90500)] = "",
    seconds: Annotated[float, Form(ge=0, le=86400)] = 60,
    estimate: Annotated[bool, Form()] = False,
    method: Annotated[proof.Method, Form()] = "auto",
):
    data = transcript.file.read(16 * 1024 * 1024 + 1)
    if len(data) > 16 * 1024 * 1024:
        raise HTTPException(413, "Transcript exceeds 16 MiB")
    try:
        entries = [x.strip() for x in glossary.splitlines() if x.strip()]
        if len(entries) > 500 or any(len(x) > 180 for x in entries):
            raise HTTPException(422, "Use up to 500 glossary entries, each at most 180 characters.")
        suffix = Path(transcript.filename or "").suffix.lower()
        fmt = suffix[1:] if suffix in {".txt", ".jsonl"} else "auto"
        if file is None:
            return proof.checklist(data, fmt, entries, seconds, estimate, method)
        if fmt == "txt":
            raise HTTPException(
                422, "Remove the recording for untimed text, or choose a timed transcript."
            )
        return {
            "id": proof.completed(
                file.filename or "Imported recording",
                file.file,
                data,
                fmt=fmt,
                glossary=entries,
                estimate=estimate,
            )
        }
    except ExactLimitError:
        raise
    except (OSError, ValueError, RecursionError, OverflowError):
        raise HTTPException(
            422,
            "Check the UTF-8 file. Use .txt for untimed text or up to 200,000 chronological words that fit the recording.",
        )


@app.post("/api/jobs/{uid}/proof")
def review_session(uid: str, op: proof.Operation):
    try:
        return proof.session(uid, op)
    except ExactLimitError:
        raise
    except ValueError:
        raise HTTPException(422, "Cannot plan these timestamps. Check the transcript and audio.")


@app.patch("/api/jobs/{uid}")
def edit(uid: str, changes: list[proof.Edit], revision: int | None = None):
    p = jobs.path(uid)
    with FileLock(p / "edit.lock"):
        doc = result(uid)
        if revision is not None and doc.get("revision", 0) != revision:
            raise HTTPException(409, "Transcript changed. Copy your edit and reload before saving.")
        for change in changes:
            if change.index >= len(doc["segments"]):
                raise HTTPException(422, "Invalid cue")
            doc["segments"][change.index].update(text=change.text, edited=True)
        doc["revision"] = doc.get("revision", 0) + 1
        save(p / "result.json", doc)
    return {"ok": True, "revision": doc["revision"]}


@app.get("/api/jobs/{uid}/export/{fmt}")
def output(uid: str, fmt: str):
    if fmt not in FORMATS:
        raise HTTPException(404)
    return Response(
        export(result(uid), fmt),
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="transcript.{fmt}"'},
    )


app.mount("/", StaticFiles(directory=web, html=True))

from __future__ import annotations
import os
import uuid
import time
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any

import pandas as pd
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel

from .config import settings
from .email_parser import parse_email
from .classifier import classify
from .security import detect_prompt_injection, phishing_risk_score, redact_for_logs

app = FastAPI(title="MailLens API", version="1.0.0")

os.makedirs(settings.RESULTS_DIR, exist_ok=True)
os.makedirs(settings.LOGS_DIR, exist_ok=True)
RESULTS_CSV = os.path.join(settings.RESULTS_DIR, "results.csv")
RESULTS_JSONL = os.path.join(settings.RESULTS_DIR, "results.jsonl")
LOG_FILE = os.path.join(settings.LOGS_DIR, "app.log")

def _log(line: str) -> None:
    ts = datetime.now(timezone.utc).isoformat()
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"{ts} {line}\n")

def _append_result(row: Dict[str, Any]) -> None:
    # CSV append
    df = pd.DataFrame([row])
    if not os.path.exists(RESULTS_CSV):
        df.to_csv(RESULTS_CSV, index=False)
    else:
        df.to_csv(RESULTS_CSV, mode="a", header=False, index=False)
    # JSONL append
    import json
    with open(RESULTS_JSONL, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")

@app.get("/health")
def health():
    return {"status": "ok", "model": settings.EMBEDDING_MODEL_NAME, "device": settings.DEVICE}

@app.post("/classify")
async def classify_email(
    file: UploadFile = File(...),
    categories: str = Form(..., description="One category per line"),
    top_n: Optional[int] = Form(None),
    threshold: Optional[float] = Form(None),
):
    request_id = str(uuid.uuid4())
    t0 = time.time()

    data = await file.read()
    parsed = parse_email(file.filename, data)

    # Build email text for embedding
    attach_text = " ".join([a.extracted_text for a in parsed.attachments if a.extracted_text])
    attach_meta = " ".join([f"[{a.filename}:{a.extraction}]" for a in parsed.attachments])
    urls_str = " ".join(parsed.urls)

    email_text = f"SUBJECT: {parsed.subject}\nBODY: {parsed.body_text}\nATTACHMENTS: {attach_meta}\nATTACH_TEXT: {attach_text}\nURLS: {urls_str}".strip()

    # Security signals (do NOT block classification; just flag)
    injection_flag = detect_prompt_injection(email_text)
    risk = phishing_risk_score(email_text, parsed.urls)

    # Parse categories
    cats = [c.strip() for c in categories.splitlines() if c.strip()]
    res = classify(email_text=email_text, categories=cats, top_n=top_n, threshold=threshold)

    dt = time.time() - t0
    row = {
        "request_id": request_id,
        "filename": parsed.filename,
        "predicted_label": res.predicted,
        "is_undefined": res.is_undefined,
        "max_similarity": res.max_similarity,
        "threshold": res.threshold,
        "topN_labels": [x["category"] for x in res.top_n],
        "topN_similarity": [x["similarity"] for x in res.top_n],
        "topN_confidence": [x["confidence"] for x in res.top_n],
        "urls_count": len(parsed.urls),
        "attachments_count": len(parsed.attachments),
        "prompt_injection_flag": injection_flag,
        "phishing_risk_score": risk,
        "parse_errors": parsed.errors,
        "latency_sec": round(dt, 4),
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    _append_result(row)

    _log(
        f"rid={request_id} file={parsed.filename} pred={res.predicted} undef={res.is_undefined} "
        f"maxsim={res.max_similarity:.4f} thr={res.threshold:.3f} urls={len(parsed.urls)} att={len(parsed.attachments)} "
        f"injection={injection_flag} risk={risk:.2f} latency={dt:.3f}s "
        f"subject='{redact_for_logs(parsed.subject)}' errors={len(parsed.errors)}"
    )

    return JSONResponse({
        "request_id": request_id,
        "parsed_email": parsed.to_dict(),
        "result": {
            "predicted": res.predicted,
            "is_undefined": res.is_undefined,
            "max_similarity": res.max_similarity,
            "threshold": res.threshold,
            "top_n": res.top_n,
        },
        "security": {
            "prompt_injection_flag": injection_flag,
            "phishing_risk_score": risk,
        },
        "artifacts": {
            "results_csv": RESULTS_CSV,
            "results_jsonl": RESULTS_JSONL,
            "log_file": LOG_FILE,
        }
    })

@app.get("/export/results.csv")
def export_csv():
    if not os.path.exists(RESULTS_CSV):
        return JSONResponse({"error": "results.csv not found yet"}, status_code=404)
    return FileResponse(RESULTS_CSV, media_type="text/csv", filename="results.csv")

@app.get("/export/results.jsonl")
def export_jsonl():
    if not os.path.exists(RESULTS_JSONL):
        return JSONResponse({"error": "results.jsonl not found yet"}, status_code=404)
    return FileResponse(RESULTS_JSONL, media_type="application/json", filename="results.jsonl")

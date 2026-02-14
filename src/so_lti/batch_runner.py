import os
import json
import time
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd
import requests

from so_lti.bundle_builder import build_thread_bundle
from so_lti.prompt_builder import build_lti_prompt
from so_lti.utils import (
    already_done_set,
    append_row,
    compute_lti_scores,
    ensure_output_csv,
    extract_dims_from_llm_json,
    load_progress,
    save_progress,
)

# =========================
# CONFIG
# =========================
BASE_URL = "https://api.mistral.ai/v1"
API_KEY = os.getenv("MISTRAL_API_KEY", "")

MODEL_NAME = "mistral-medium"
PROMPT_VERSION = "v1"

# Chat settings (in each batch request body)
TEMPERATURE = 0.0
MAX_TOKENS = 800
JSON_MODE = True  # set response_format={"type":"json_object"} in body

# Polling
POLL_SECONDS = 10

DIMS = ["TA", "PL", "EN", "MO", "EV", "SC", "HR", "RF"]



# =========================
# Mistral Batch API (REST)
# =========================
def _headers():
    if not API_KEY:
        raise RuntimeError("Missing MISTRAL_API_KEY environment variable.")
    return {"Authorization": f"Bearer {API_KEY}"}


def upload_batch_file(jsonl_path: Path) -> str:
    """
    POST /v1/files (multipart) with purpose=batch  [
    """
    url = f"{BASE_URL}/files"
    with open(jsonl_path, "rb") as f:
        files = {"file": (jsonl_path.name, f, "application/jsonl")}
        data = {"purpose": "batch"}
        r = requests.post(url, headers=_headers(), files=files, data=data, timeout=120)
    r.raise_for_status()
    return r.json()["id"]


def create_batch_job(file_id: str) -> dict:
    """
    POST /v1/batch/jobs with input_files + endpoint + model  
    """
    url = f"{BASE_URL}/batch/jobs"
    payload = {
        "input_files": [file_id],
        "endpoint": "/v1/chat/completions",
        "model": MODEL_NAME,
        "metadata": {"job_type": "lti_annotation", "prompt_version": PROMPT_VERSION},
        "timeout_hours": 24,
    }
    r = requests.post(url, headers={**_headers(), "Content-Type": "application/json"}, json=payload, timeout=120)
    r.raise_for_status()
    return r.json()


def get_batch_job(job_id: str, inline: bool = False) -> dict:
    """
    GET /v1/batch/jobs/{job_id} (inline=true returns outputs inline)  
    """
    url = f"{BASE_URL}/batch/jobs/{job_id}"
    params = {"inline": "true"} if inline else None
    r = requests.get(url, headers=_headers(), params=params, timeout=120)
    r.raise_for_status()
    return r.json()


def wait_for_batch(job_id: str) -> dict:
    while True:
        job = get_batch_job(job_id, inline=False)
        status = job.get("status")
        print(f"[batch] {job_id} status={status} succeeded={job.get('succeeded_requests')} failed={job.get('failed_requests')}")
        if status in ("SUCCESS", "FAILED", "TIMEOUT_EXCEEDED", "CANCELLED"):
            return job
        time.sleep(POLL_SECONDS)


# =========================
# Build JSONL input
# =========================
def build_batch_jsonl(selected: list[dict], jsonl_path: Path):
    """
    Each line: {"custom_id": "...", "body": {<request body for /v1/chat/completions>}}
    Format described in docs 
    """
    jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    with open(jsonl_path, "w", encoding="utf-8") as f:
        for item in selected:
            qid = item["question_id"]
            prompt = item["prompt"]

            body = {
                "messages": [{"role": "user", "content": prompt}],
                "temperature": TEMPERATURE,
                "max_tokens": MAX_TOKENS,
            }
            if JSON_MODE:
                body["response_format"] = {"type": "json_object"} 

            line = {"custom_id": qid, "body": body}
            f.write(json.dumps(line, ensure_ascii=False) + "\n")


# =========================
# Parse outputs inline
# =========================
def parse_batch_outputs_inline(job_id: str) -> list[dict]:
    """
    Returns list of {"custom_id": qid, "content": <assistant text>, "status_code": int}
    Output format can vary; we parse defensively.
    """
    job = get_batch_job(job_id, inline=True)  #  [oai_citation:8‡docs.mistral.ai](https://docs.mistral.ai/api/endpoint/batch?utm_source=chatgpt.com)
    outputs = job.get("outputs") or []
    parsed = []

    for o in outputs:
        # Common pattern: {"custom_id": "...", "response": {"status_code": 200, "body": {...}}}
        custom_id = o.get("custom_id") or o.get("id") or o.get("customId")
        resp = o.get("response") or {}
        status_code = resp.get("status_code") or resp.get("statusCode") or o.get("status_code") or 0
        body = resp.get("body") or resp.get("data") or resp.get("output") or {}

        # Try to recover chat completion content
        content = None
        try:
            # typical chat completion shape: body["choices"][0]["message"]["content"]
            choices = body.get("choices") or []
            if choices:
                msg = choices[0].get("message") or {}
                content = msg.get("content")
        except Exception:
            content = None

        parsed.append({"custom_id": str(custom_id), "status_code": int(status_code or 0), "content": content})

    return parsed


# =========================
# Main: one batch run
# =========================
def run_batch_annotation(
    start_index: int,
    max_questions: int,
    questions: pd.DataFrame,
    answers: pd.DataFrame,
    comments: pd.DataFrame,
    edits: pd.DataFrame,
    users: pd.DataFrame,
    config: map,
):
    ids_csv, out_csv, progress_json, batch_dir = (
        config["ids_csv"],
        config["out_csv"],
        config["progress_json"],
        config["batch_dir"]
    )

    ensure_output_csv(out_csv)
    ids = pd.read_csv(ids_csv)["QuestionId"].astype(str).tolist()
    done = already_done_set(out_csv)
    prog = load_progress(progress_json)

    if start_index == -1:
        if prog.get("last_failed_index", -1) != -1:
            i0 = int(prog["last_failed_index"])
        else:
            i0 = int(prog.get("last_completed_index", -1)) + 1
    else:
        i0 = int(start_index)

    i0 = max(i0, 0)
    i_end = min(i0 + int(max_questions), len(ids))

    # Build selected prompts
    selected = []
    meta_by_qid = {}

    for idx in range(i0, i_end):
        qid = ids[idx]
        if qid in done:
            save_progress(progress_json, last_completed=idx, last_failed=-1)
            continue

        try:
            bundle = build_thread_bundle(
                qid, questions, answers, comments, edits, users
            )
            prompt = build_lti_prompt(bundle)
            selected.append({"question_id": qid, "prompt": prompt, "index": idx})

            meta_by_qid[qid] = {
                "created_at": bundle["question_meta"]["created_at"],
                "asker_id": bundle["asker"]["user_id"],
                "asker_reputation": bundle["asker"]["reputation"],
                "experience_group": bundle["asker"]["experience_group"],
                "index": idx,
            }
        except Exception as e:
            save_progress(progress_json, last_failed=idx)
            raise RuntimeError(f"Failed to build prompt for idx={idx} qid={qid}: {repr(e)}")

    if not selected:
        print("Nothing to submit (all done or empty slice).")
        return

    # Write JSONL
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    jsonl_path = Path(batch_dir) / f"batch_{ts}_i{i0}_n{len(selected)}.jsonl"
    build_batch_jsonl(selected, jsonl_path)

    # Upload + create job
    file_id = upload_batch_file(jsonl_path)  
    job = create_batch_job(file_id)          
    job_id = job["id"]

    print(f"Submitted batch job_id={job_id} file_id={file_id} requests={len(selected)}")

    # Wait
    final_job = wait_for_batch(job_id)
    status = final_job.get("status")
    if status != "SUCCESS":
        # Pull inline to inspect errors if any
        _ = get_batch_job(job_id, inline=True)
        raise RuntimeError(f"Batch ended with status={status}. See job details (inline) for errors.")

    # Fetch outputs inline and parse
    parsed = parse_batch_outputs_inline(job_id)

    rows_to_append = []
    max_completed_idx = prog.get("last_completed_index", -1)

    for item in parsed:
        qid = item["custom_id"]
        idx = meta_by_qid.get(qid, {}).get("index", None)

        if item["status_code"] and int(item["status_code"]) != 200:
            # mark failed
            if idx is not None:
                save_progress(progress_json, last_failed=int(idx))
            continue

        content = item["content"]
        if not content:
            if idx is not None:
                save_progress(progress_json, last_failed=int(idx))
            continue

        try:
            llm_json = json.loads(content)
            dims = extract_dims_from_llm_json(llm_json, DIMS)
            lti, ltiv2 = compute_lti_scores(dims)

            meta = meta_by_qid[qid]
            row = {
                "question_id": qid,
                "created_at": meta["created_at"],
                "asker_id": meta["asker_id"],
                "asker_reputation": meta["asker_reputation"],
                "experience_group": meta["experience_group"],
                **dims,
                "LTI": lti,
                "LTIv2": ltiv2,
                "prompt_version": PROMPT_VERSION,
            }
            rows_to_append.append(row)
            if idx is not None:
                max_completed_idx = max(max_completed_idx, int(idx))

        except Exception:
            if idx is not None:
                save_progress(progress_json, last_failed=int(idx))
            continue

    for row in rows_to_append:
        append_row(row, out_csv)

    # Update progress: completed up to max_completed_idx, clear failed if none
    save_progress(progress_json, last_completed=int(max_completed_idx), last_failed=-1)
    print(f"Batch SUCCESS. Appended {len(rows_to_append)} rows. last_completed_index={max_completed_idx}")

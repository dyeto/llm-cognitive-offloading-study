import os
import json
import time
from pathlib import Path
from datetime import datetime

import pandas as pd

from dotenv import load_dotenv
from so_lti.bundle_builder import build_thread_bundle
from so_lti.llm import generate
from so_lti.prompt_builder import build_lti_prompt
from so_lti.utils import already_done_set, append_row, compute_lti_scores, ensure_output_csv, extract_dims_from_llm_json, load_progress, save_progress

load_dotenv()

from mistralai import Mistral

# -----------------------------
# CONFIG
# -----------------------------

MODEL_NAME = "mistral-medium"
PROMPT_VERSION = "v1"
SLEEP_SECONDS = 0.2  # polite pacing


# If you want: stop on parse errors or skip them
STOP_ON_PARSE_ERROR = True

# -----------------------------
# REQUIRED: your functions must already exist in the notebook
# build_thread_bundle(question_id) -> dict
# build_lti_prompt(bundle) -> str
# -----------------------------



def run_annotation(
    start_index: int,
    max_questions: int,
    questions: pd.DataFrame,
    answers: pd.DataFrame,
    comments: pd.DataFrame,
    edits: pd.DataFrame,
    users: pd.DataFrame,
    config: map,
):
    DIMS = ["TA", "PL", "EN", "MO", "EV", "SC", "HR", "RF"]

    ids_csv, out_csv,progress_json = config["ids_csv"], config["out_csv"],config["progress_json"]
    # Load IDs
    ids = pd.read_csv(ids_csv)["QuestionId"].astype(str).tolist()

    ensure_output_csv(out_csv)
    done = already_done_set(out_csv)

    # Resume logic
    prog = load_progress(progress_json)
    if start_index == -1:
        # Prefer failed index if present; else resume after last completed
        if prog.get("last_failed_index", -1) != -1:
            i0 = int(prog["last_failed_index"])
        else:
            i0 = int(prog.get("last_completed_index", -1)) + 1
    else:
        i0 = int(start_index)

    if i0 < 0:
        i0 = 0

    i_end = min(i0 + int(max_questions), len(ids))

    api_key = os.getenv("MISTRAL_API_KEY", "")
    if not api_key:
        raise RuntimeError("Missing MISTRAL_API_KEY env var. Export it before running.")

    print(f"Total IDs: {len(ids)}")
    print(
        f"Starting at index: {i0}, ending before: {i_end} (max_questions={max_questions})"
    )
    print(f"Output CSV: {out_csv}")
    print(f"Progress file: {progress_json}")

    with Mistral(
        api_key=api_key
    ) as llm_client:  #  [oai_citation:3‡GitHub](https://github.com/mistralai/client-python?utm_source=chatgpt.com)
        processed = 0

        for idx in range(i0, i_end):
            qid = ids[idx]

            # Skip if already annotated
            if qid in done:
                save_progress(progress_json,last_completed=idx, last_failed=-1)
                continue

            try:
                bundle = build_thread_bundle(
                    qid, questions, answers, comments, edits, users
                )
                prompt = build_lti_prompt(bundle)
                
                content = generate(llm_client, MODEL_NAME ,prompt)
                
                if not content:
                    raise ValueError("Empty model response content")

                # Parse JSON
                llm_json = json.loads(content)

                dims = extract_dims_from_llm_json(llm_json,DIMS)
                lti, ltiv2 = compute_lti_scores(dims)

                row = {
                    "question_id": bundle["question_id"],
                    "created_at": bundle["question_meta"]["created_at"],
                    "asker_id": bundle["asker"]["user_id"],
                    "asker_reputation": bundle["asker"]["reputation"],
                    "experience_group": bundle["asker"]["experience_group"],
                    **dims,
                    "LTI": lti,
                    "LTIv2": ltiv2,
                    "prompt_version": PROMPT_VERSION,
                    "model_name": MODEL_NAME,
                }

                append_row(row,out_csv)

                # Update progress
                save_progress(progress_json,last_completed=idx, last_failed=-1)

                processed += 1
                time.sleep(SLEEP_SECONDS)

            except json.JSONDecodeError as e:
                save_progress(progress_json,last_failed=idx)
                print(f"[FAIL][JSON] index={idx} qid={qid} error={e}")
                if STOP_ON_PARSE_ERROR:
                    raise
                else:
                    continue

            except Exception as e:
                save_progress(progress_json,last_failed=idx)
                print(f"[FAIL] index={idx} qid={qid} error={repr(e)}")
                raise

        print(f"Done. Processed new rows: {processed}")
        # If we completed the loop without errors, clear failed index
        save_progress(progress_json,last_failed=-1)

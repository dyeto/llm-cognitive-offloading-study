from datetime import datetime,timezone
import json
from pathlib import Path
import pandas as pd


def experience_group(rep: int) -> str:
    try:
        rep = int(rep)
    except Exception:
        return "Unknown"
    if rep < 100:
        return "Novice(<100)"
    elif rep < 1000:
        return "Intermediate(100-999)"
    elif rep < 10000:
        return "Experienced(1k-9,999)"
    else:
        return "Expert(>=10k)"


def compute_lti_scores(d: dict) -> tuple[int, float]:
    """LTI = sum; LTIv2 = weighted."""
    lti = sum(d.values())
    ltiv2 = (
        1.0 * d["TA"]
        + 0.5 * (d["PL"] + d["EN"])
        + (1.0 / 3.0) * (d["MO"] + d["EV"] + d["SC"])
        + 0.5 * (d["HR"] + d["RF"])
    )
    return lti, ltiv2


def extract_dims_from_llm_json(llm_json: dict, dims: list[str]) -> dict:
    """
    Expecting:
    {
      "TA": {"value": 0/1, ...},
      ...
    }
    """
    out = {}
    for dim in dims:
        if dim not in llm_json:
            raise ValueError(f"Missing key: {dim}")
        v = llm_json[dim].get("value", None)
        if v not in (0, 1, "0", "1"):
            raise ValueError(f"Bad value for {dim}: {v}")
        out[dim] = int(v)
    return out


def load_progress(progress_json: Path) -> dict:
    if progress_json.exists():
        return json.loads(progress_json.read_text())
    return {
        "last_completed_index": -1,
        "last_failed_index": -1,
        "updated_at": None,
    }


def save_progress(
    progress_json: Path,
    last_completed: int = None,
    last_failed: int = None,
):
    prog = load_progress(progress_json)
    if last_completed is not None:
        prog["last_completed_index"] = int(last_completed)
    if last_failed is not None:
        prog["last_failed_index"] = int(last_failed)
    prog["updated_at"] = datetime.now(timezone.utc).isoformat()
    progress_json.parent.mkdir(parents=True, exist_ok=True)
    progress_json.write_text(json.dumps(prog, indent=2))
    
    
    
    
def ensure_output_csv(out_csv:Path):
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    if not out_csv.exists():
        cols = [
            "question_id",
            "created_at",
            "asker_id",
            "asker_reputation",
            "experience_group",
            "TA",
            "PL",
            "EN",
            "MO",
            "EV",
            "SC",
            "HR",
            "RF",
            "LTI",
            "LTIv2",
            "prompt_version",
            "model_name",
        ]
        pd.DataFrame(columns=cols).to_csv(out_csv, index=False)


def append_row(row: dict,out_csv:Path):
    df = pd.DataFrame([row])
    df.to_csv(out_csv, mode="a", header=False, index=False)


def already_done_set(out_csv:Path) -> set:
    """Avoid duplicates if re-running. Reads existing CSV and returns set of question_ids already annotated."""
    if not out_csv.exists():
        return set()
    try:
        df = pd.read_csv(out_csv, usecols=["question_id"])
        return set(df["question_id"].astype(str).tolist())
    except Exception:
        return set()

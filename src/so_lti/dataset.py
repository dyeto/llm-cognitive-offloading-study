from pathlib import Path
import pandas as pd


def concat_from_dir(dir_path: Path) -> pd.DataFrame:
    BASE_DIR = Path(dir_path)
    dfs = []

    files = sorted(BASE_DIR.glob("*.csv"))
    if files:
        for f in files:
            df = pd.read_csv(f)
            df["source_file"] = f.name
            dfs.append(df)

    df = pd.concat(dfs, ignore_index=True)
    return df


def get_so_dataset(
    data_dir: Path,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:

    paths = {
        "questions": data_dir / "questions",
        "answers": data_dir / "answers",
        "comments": data_dir / "comments",
        "edits": data_dir / "edits",
        "users": data_dir / "users",
    }

    # Load
    questions = concat_from_dir(paths["questions"])
    answers = concat_from_dir(paths["answers"])
    comments = concat_from_dir(paths["comments"])
    edits = concat_from_dir(paths["edits"])
    users = concat_from_dir(paths["users"])

    # Parse dates (safe)
    for df, cols in [
        (questions, ["CreationDate", "ClosedDate"]),
        (answers, ["CreationDate"]),
        (comments, ["CreationDate"]),
        (edits, ["CreationDate"]),
        (users, ["CreationDate"]),
    ]:
        for c in cols:
            if c in df.columns:
                df[c] = pd.to_datetime(df[c], errors="coerce")

    # Ensure ids are strings (avoid int/float issues from CSV)
    for df, col in [
        (questions, "QuestionId"),
        (answers, "QuestionId"),
        (answers, "AnswerId"),
        (comments, "QuestionId"),
        (comments, "CommentId"),
        (edits, "QuestionId"),
        (users, "UserId"),
    ]:
        if col in df.columns:
            df[col] = df[col].astype(str)

    # Keep one row per entity id
    if "QuestionId" in questions.columns:
        questions = questions.drop_duplicates(subset=["QuestionId"]).reset_index(drop=True)
    if "AnswerId" in answers.columns:
        answers = answers.drop_duplicates(subset=["AnswerId"]).reset_index(drop=True)
    if "CommentId" in comments.columns:
        comments = comments.drop_duplicates(subset=["CommentId"]).reset_index(drop=True)
    if "PostId" in edits.columns:
        edits = edits.drop_duplicates(subset=["PostId"]).reset_index(drop=True)
    if "UserId" in users.columns:
        users = users.drop_duplicates(subset=["UserId"]).reset_index(drop=True)

    return questions, answers, comments, edits, users

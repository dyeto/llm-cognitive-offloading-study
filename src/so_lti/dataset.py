from pathlib import Path
import pandas as pd


def get_so_dataset(
    data_dir: Path,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:

    paths = {
        "questions": data_dir / "questions" / "questions.csv",
        "answers": data_dir / "answers" / "answers.csv",
        "comments": data_dir / "comments" / "comments.csv",
        "edits": data_dir / "edits" / "edits.csv",
        "users": data_dir / "users" / "users.csv",
    }

    # Load
    questions = pd.read_csv(paths["questions"])
    answers = pd.read_csv(paths["answers"])
    comments = pd.read_csv(paths["comments"])
    edits = pd.read_csv(paths["edits"])
    users = pd.read_csv(paths["users"])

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

    return questions, answers, comments, edits, users

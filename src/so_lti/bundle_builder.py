
import pandas as pd

from so_lti.utils import experience_group

def _format_comments(df_comments: pd.DataFrame) -> list:
    """
    Returns list of dicts with comment info in chronological order.
    """
    if df_comments is None or df_comments.empty:
        return []
    out = []
    dfc = df_comments.sort_values("CreationDate")
    for _, r in dfc.iterrows():
        out.append(
            {
                "comment_id": r.get("CommentId"),
                "user_id": r.get("UserId"),
                "created_at": r.get("CreationDate"),
                "text": r.get("Text"),
                "target_type": r.get("CommentTargetType"),  # question/answer if present
                "is_asker_comment": (
                    int(r.get("IsAskerComment", 0))
                    if pd.notna(r.get("IsAskerComment", 0))
                    else 0
                ),
                "post_id": r.get("PostId"),  # exact post receiving the comment
            }
        )
    return out


def build_thread_bundle(
    question_id: str,
    questions: pd.DataFrame,
    answers: pd.DataFrame,
    comments: pd.DataFrame,
    edits: pd.DataFrame,
    users: pd.DataFrame,
) -> dict:
    """
    Given a QuestionId, returns a structured dict for LLM prompt filling.
    Requires:
      - questions.csv includes: QuestionId, Title, Body, OwnerUserId, Tags, AcceptedAnswerId, CreationDate, etc.
      - answers.csv includes: AnswerId, QuestionId, Body, IsAcceptedAnswer (1/0), etc.
      - comments.csv includes: QuestionId, PostId, CommentTargetType, Text, CreationDate, etc.
      - edits.csv includes: QuestionId, EditTargetType, IsAskerEdit, CreationDate, etc.
      - users.csv includes: UserId, Reputation, CreationDate
    """
    qid = str(question_id)

    # --- Question row
    qrows = questions[questions["QuestionId"] == qid]
    if qrows.empty:
        raise ValueError(f"QuestionId {qid} not found in questions.csv")
    q = qrows.iloc[0]

    # --- Asker user profile
    asker_id = str(q.get("OwnerUserId"))
    urows = users[users["UserId"] == asker_id]
    if not urows.empty:
        u = urows.iloc[0]
        rep = u.get("Reputation")
        user_created = u.get("CreationDate")
    else:
        rep = None
        user_created = None

    # tenure at time of question (if dates available)
    tenure_days = None
    if (
        user_created is not None
        and pd.notna(user_created)
        and pd.notna(q.get("CreationDate"))
    ):
        tenure_days = (q.get("CreationDate") - user_created).days

    # --- Comments
    q_comments = (
        comments[
            (comments["QuestionId"] == qid)
            & (comments.get("CommentTargetType", "") == "question")
        ]
        if "CommentTargetType" in comments.columns
        else comments[comments["QuestionId"] == qid]
    )

    # For answer comments, we will filter per answer later, but we also store all answer comments for the thread
    all_answer_comments = (
        comments[
            (comments["QuestionId"] == qid)
            & (comments.get("CommentTargetType", "") == "answer")
        ]
        if "CommentTargetType" in comments.columns
        else pd.DataFrame(columns=comments.columns)
    )

    # --- Answers
    a = answers[answers["QuestionId"] == qid].copy()
    a = (
        a.sort_values(
            ["IsAcceptedAnswer", "Score", "CreationDate"],
            ascending=[False, False, True],
        )
        if "IsAcceptedAnswer" in a.columns
        else a.sort_values(["Score", "CreationDate"], ascending=[False, True])
    )

    accepted = None
    other_answers = []

    # Map PostId -> comments for faster lookup (if PostId exists)
    comments_by_post = {}
    if "PostId" in comments.columns:
        for pid, grp in comments[comments["QuestionId"] == qid].groupby("PostId"):
            comments_by_post[str(pid)] = grp

    for _, ar in a.iterrows():
        aid = str(ar.get("AnswerId"))
        answer_obj = {
            "answer_id": aid,
            "user_id": (
                str(ar.get("OwnerUserId")) if pd.notna(ar.get("OwnerUserId")) else None
            ),
            "created_at": ar.get("CreationDate"),
            "score": ar.get("Score"),
            "is_accepted": (
                int(ar.get("IsAcceptedAnswer")) if "IsAcceptedAnswer" in ar else 0
            ),
            "text": ar.get("Body"),
            "comments": _format_comments(
                comments_by_post.get(aid, pd.DataFrame(columns=comments.columns))
            ),
        }

        if answer_obj["is_accepted"] == 1:
            accepted = answer_obj
        else:
            other_answers.append(answer_obj)

    # --- Edits (StrategyChange signals)
    e = (
        edits[edits["QuestionId"] == qid].copy()
        if "QuestionId" in edits.columns
        else pd.DataFrame()
    )
    edit_events = []
    if not e.empty:
        e = e.sort_values("CreationDate")
        for _, er in e.iterrows():
            edit_events.append(
                {
                    "post_id": er.get("PostId"),
                    "edit_target_type": er.get("EditTargetType"),  # question/answer
                    "created_at": er.get("CreationDate"),
                    "editor_user_id": (
                        er.get("EditorUserId")
                        if "EditorUserId" in er
                        else er.get("UserId")
                    ),
                    "is_asker_edit": (
                        int(er.get("IsAskerEdit"))
                        if pd.notna(er.get("IsAskerEdit"))
                        else 0
                    ),
                    "post_history_type": er.get("PostHistoryTypeId"),
                }
            )

    # --- Asker comment signals
    asker_comments_count = 0
    asker_comment_24h = False
    asker_comment_7d = False

    thread_comments = comments[comments["QuestionId"] == qid].copy()
    if not thread_comments.empty and pd.notna(q.get("CreationDate")):
        q_time = q.get("CreationDate")
        if "IsAskerComment" in thread_comments.columns:
            asker_comments = thread_comments[
                thread_comments["IsAskerComment"] == 1
            ].copy()
            asker_comments_count = len(asker_comments)

            for _, r in asker_comments.iterrows():
                if pd.notna(r.get("CreationDate")):
                    dt = (r["CreationDate"] - q_time).total_seconds()
                    if 0 <= dt <= 24 * 3600:
                        asker_comment_24h = True
                    if 0 <= dt <= 7 * 24 * 3600:
                        asker_comment_7d = True

    # Basic derived flags for your SRL micro-process features (not final LTI, just helper signals)
    has_asker_edit_24h = False
    has_asker_edit_7d = False
    if edit_events and pd.notna(q.get("CreationDate")):
        q_time = q.get("CreationDate")
        for ev in edit_events:
            if ev.get("is_asker_edit") == 1 and pd.notna(ev.get("created_at")):
                dt = ev["created_at"] - q_time
                if dt.total_seconds() <= 24 * 3600 and dt.total_seconds() >= 0:
                    has_asker_edit_24h = True
                if dt.total_seconds() <= 7 * 24 * 3600 and dt.total_seconds() >= 0:
                    has_asker_edit_7d = True
    asker_edits_count = sum(1 for ev in edit_events if ev.get("is_asker_edit") == 1)

    # --- Build the bundle
    bundle = {
        "question_id": qid,
        "question_meta": {
            "created_at": q.get("CreationDate"),
            "title": q.get("Title"),
            "tags": q.get("Tags"),
            "score": q.get("Score"),
            "view_count": q.get("ViewCount"),
            "answer_count": q.get("AnswerCount"),
            "comment_count": q.get("CommentCount"),
            "favorite_count": q.get("FavoriteCount"),
            "closed_date": q.get("ClosedDate"),
            "accepted_answer_id": (
                str(q.get("AcceptedAnswerId"))
                if pd.notna(q.get("AcceptedAnswerId"))
                else None
            ),
        },
        "asker": {
            "user_id": asker_id,
            "reputation": rep,
            "experience_group": experience_group(rep) if rep is not None else "Unknown",
            "user_creation_date": user_created,
            "tenure_days_at_post": tenure_days,
        },
        "texts": {
            "question_text": f"{q.get('Title','')}\n\n{q.get('Body','')}",
            "question_title": q.get("Title"),
            "question_body": q.get("Body"),
        },
        "comments": {
            "question_comments": _format_comments(q_comments),
            "all_answer_comments": (
                _format_comments(all_answer_comments)
                if not all_answer_comments.empty
                else []
            ),
            "asker_comments_count": asker_comments_count,
            "asker_commented_within_24h": asker_comment_24h,
            "asker_commented_within_7d": asker_comment_7d,
        },
        "answers": {
            "accepted_answer": accepted,  # dict or None
            "other_answers": other_answers,  # list[dict]
        },
        "edits": {
            "edit_events": edit_events,
            "has_asker_edit_24h": has_asker_edit_24h,
            "has_asker_edit_7d": has_asker_edit_7d,
            "asker_edits_count": asker_edits_count,
        },
    }

    return bundle

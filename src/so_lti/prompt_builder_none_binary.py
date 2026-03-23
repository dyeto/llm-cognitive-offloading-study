import re

_PRE_CODE_RE = re.compile(r"(<pre>\s*<code[^>]*>)(.*?)(</code>\s*</pre>)", re.DOTALL | re.IGNORECASE)
_CODE_RE     = re.compile(r"(<code[^>]*>)(.*?)(</code>)", re.DOTALL | re.IGNORECASE)

def truncate_code_block(
    text: str,
    max_block_chars: int = 300,
    max_inline_chars: int = 200,
) -> str:
    """
    Truncate code inside StackOverflow HTML <code> tags and report removed character counts.
    - <pre><code>...</code></pre> blocks: keep max_block_chars, append removed chars count.
    - Inline <code>...</code>: keep max_inline_chars, append removed chars count.
    """
    if not text:
        return text

    def _truncate_with_count(s: str, limit: int, marker_prefix: str) -> str:
        s = "" if s is None else str(s)
        if len(s) <= limit:
            return s
        removed = len(s) - limit
        kept = s[:limit].rstrip()
        return f"{kept}{marker_prefix}{removed} chars)"

    # 1) Truncate <pre><code> blocks
    def _pre_code_repl(m):
        open_tag, code, close_tag = m.group(1), m.group(2), m.group(3)
        code_t = _truncate_with_count(code, max_block_chars, "\n...(truncated code block, removed ")
        return f"{open_tag}{code_t}{close_tag}"

    text = _PRE_CODE_RE.sub(_pre_code_repl, text)

    # 2) Protect <pre> blocks so inline truncation doesn't re-truncate them
    sentinel_open = "§§PRECODE_OPEN§§"
    sentinel_close = "§§PRECODE_CLOSE§§"
    text = text.replace("<pre>", sentinel_open).replace("</pre>", sentinel_close)

    # 3) Truncate remaining <code> (inline)
    def _code_repl(m):
        open_tag, code, close_tag = m.group(1), m.group(2), m.group(3)
        code_t = _truncate_with_count(code, max_inline_chars, "...(truncated, removed ")
        return f"{open_tag}{code_t}{close_tag}"

    text = _CODE_RE.sub(_code_repl, text)

    # restore <pre> tags
    text = text.replace(sentinel_open, "<pre>").replace(sentinel_close, "</pre>")

    return text

def build_lti_prompt(
    bundle: dict,
    max_question_chars: int = 2500,
    max_answer_chars: int = 1500,
    max_comments: int = 6,
    max_comment_chars: int = 240,
    include_other_answers: int = 2,
) -> str:
    """
    Build an LLM prompt to label SRL/LTI micro-process indicators for one Stack Overflow thread bundle.

    Outputs: JSON with 8 binary indicators + short evidence.
    """
    
    def clip(s, n, max_block_chars=400, max_inline_chars=200):
        if s is None:
            return ""
        s = truncate_code_block(str(s), max_block_chars=max_block_chars, max_inline_chars=max_inline_chars)
        
        if len(s) <= n:
            return s

        removed = len(s) - n
        return s[:n] + f" ...[TRUNCATED, removed {removed} chars]"

    qmeta = bundle.get("question_meta", {})
    asker = bundle.get("asker", {})
    texts = bundle.get("texts", {})
    answers = bundle.get("answers", {})
    comments = bundle.get("comments", {})
    edits = bundle.get("edits", {})

    # Question text
    question_text = clip(texts.get("question_text", ""), max_question_chars)

    # Accepted answer
    acc = answers.get("accepted_answer")
    acc_text = clip(acc.get("text"), max_answer_chars) if acc else ""
    acc_comments = (acc.get("comments", []) if acc else [])[:max_comments]
    acc_comments_txt = "\n".join(
        [
            f"- ({c.get('created_at')}) "
            f"[{'ASKER' if c.get('is_asker_comment', 0) == 1 else 'OTHER'}] "
            f"{clip(c.get('text'), max_comment_chars)}"
            for c in acc_comments
        ]
    )

    # Other answers (top K)
    other = (answers.get("other_answers") or [])[:include_other_answers]
    other_blocks = []
    for i, a in enumerate(other, start=1):
        a_text = clip(a.get("text"), max_answer_chars)
        a_comments = (a.get("comments", []) or [])[:max_comments]
        a_comments_txt = "\n".join(
            [
                f"  - ({c.get('created_at')}) "
                f"[{'ASKER' if c.get('is_asker_comment', 0) == 1 else 'OTHER'}] "
                f"{clip(c.get('text'), max_comment_chars)}"
                for c in a_comments
            ]
        )
        other_blocks.append(
            f"[Other Answer {i}] (score={a.get('score')}, created_at={a.get('created_at')})\n"
            f"{a_text}\n"
            f"[Other Answer {i} Comments]\n{a_comments_txt if a_comments_txt else '(none)'}"
        )
    other_answers_txt = "\n\n".join(other_blocks)

    # Question comments (top K)
    q_comments = (comments.get("question_comments") or [])[:max_comments]
    q_comments_txt = "\n".join(
        [
            f"- ({c.get('created_at')}) "
            f"[{'ASKER' if c.get('is_asker_comment', 0) == 1 else 'OTHER'}] "
            f"{clip(c.get('text'), max_comment_chars)}"
            for c in q_comments
        ]
    )

    # Thread-level edit signals (SC)
    edit_events = edits.get("edit_events", [])[:10]  # keep small
    edit_txt = "\n".join(
        [
            f"- ({e.get('created_at')}) "
            f"[{'ASKER' if int(e.get('is_asker_edit', 0)) == 1 else 'OTHER'}] "
            f"target={e.get('edit_target_type')}"
            for e in edit_events
        ]
    )

    asker_comment_24h = bundle.get("comments", {}).get(
        "asker_commented_within_24h", False
    )
    asker_comment_7d = bundle.get("comments", {}).get(
        "asker_commented_within_7d", False
    )
    asker_comments_n = bundle.get("comments", {}).get("asker_comments_count", 0)

    asker_edit_24h = bundle.get("edits", {}).get("has_asker_edit_24h", False)
    asker_edit_7d = bundle.get("edits", {}).get("has_asker_edit_7d", False)
    asker_edits_n = bundle.get("edits", {}).get("asker_edits_count", 0)

    asker_signals_txt = (
        f"- asker_comments_count: {int(asker_comments_n)}\n"
        f"- asker_commented_within_24h: {bool(asker_comment_24h)}\n"
        f"- asker_commented_within_7d: {bool(asker_comment_7d)}\n"
        f"- asker_edits_count: {int(asker_edits_n)}\n"
        f"- asker_edit_within_24h: {bool(asker_edit_24h)}\n"
        f"- asker_edit_within_7d: {bool(asker_edit_7d)}\n"
    )

    # Core instruction: binary + evidence
    prompt = f"""
You are annotating learning/self-regulation traces in a Stack Overflow thread.

Task:
Given the thread content, output a SINGLE JSON object with 8 scored indicators (0-5) and short evidence.
Be conservative and use the full scale only when justified by the text.
Do NOT add extra keys beyond those requested.

Scoring scale (applies to all dimensions):
- 0 = absent: no evidence
- 1 = minimal: very weak or indirect hint
- 2 = weak: one limited but identifiable signal
- 3 = moderate: clear evidence, but not detailed or repeated
- 4 = strong: explicit and well-developed evidence
- 5 = very strong: rich, repeated, or highly detailed evidence

Definitions and scoring guidance:
- TA (Task Analysis & goal setting): problem statement, constraints/context (OS/version), expected vs actual, reproducible details.
  Score higher when the problem is clearly framed, contextualized, and reproducible.

- PL (Planning / strategy selection): explicit plan or chosen strategy (e.g., "I will isolate...", "I searched docs...", "I'll bisect...").
  Score higher when the user clearly states a strategy or structured approach.

- EN (Enactment / trial actions): evidence of attempts before asking (e.g., “I tried A/B/C”, code variations, commands run).
  Score higher when multiple or detailed attempts are described.

- MO (Monitoring): diagnostic evidence while troubleshooting (logs, stack traces, intermediate outputs, incremental observations).
  Score higher when diagnostic information is explicit, detailed, or repeated.

- EV (Evaluation): checking solution quality or interpreting outcomes ("works for X but not Y", tests, confirmation, edge cases).
  Score higher when the user clearly evaluates results or compares expected vs observed outcomes.

- SC (Strategy change / iteration): revisions after feedback (edits, updated code, changed approach, follow-up adjustments).
  Score higher when the thread shows clear adaptation or multiple revisions over time.

- HR (Help-seeking regulation): effective help-seeking behaviors (responds to clarifications, provides new info, targeted question, quick follow-up).
  Score higher when help-seeking is focused, responsive, and well-regulated.

- RF (Reflection / knowledge consolidation): root cause, lesson learned, generalization for future use.
  Score higher when the thread includes explicit reflection or transferable understanding.

Evidence: keep it under 20 words, directly from the text, ideally quoting the relevant snippet.

Output JSON format:
{{
  "TA": {{"value": 0 to 5, "evidence": "..." }},
  "PL": {{"value": 0 to 5, "evidence": "..." }},
  "EN": {{"value": 0 to 5, "evidence": "..." }},
  "MO": {{"value": 0 to 5, "evidence": "..." }},
  "EV": {{"value": 0 to 5, "evidence": "..." }},
  "SC": {{"value": 0 to 5, "evidence": "..." }},
  "HR": {{"value": 0 to 5, "evidence": "..." }},
  "RF": {{"value": 0 to 5, "evidence": "..." }}
}}

Thread metadata:
- QuestionId: {bundle.get("question_id")}
- CreatedAt: {qmeta.get("created_at")}
- Tags: {qmeta.get("tags")}

[ASKER INTERACTION SIGNALS]
{asker_signals_txt if asker_signals_txt else "(none)"}

[QUESTION]
{question_text}

[QUESTION COMMENTS] (showing up to {max_comments})
{q_comments_txt if q_comments_txt else "(none)"}

[ACCEPTED ANSWER]
{acc_text if acc_text else "(no accepted answer in provided data)"}

[ACCEPTED ANSWER COMMENTS] (up to {max_comments})
{acc_comments_txt if acc_comments_txt else "(none)"}

[OTHER ANSWERS] (up to {include_other_answers})
{other_answers_txt if other_answers_txt else "(none)"}

[EDIT EVENTS] (limited)
{edit_txt if edit_txt else "(none)"}

Now produce the JSON only.
""".strip()

    return prompt
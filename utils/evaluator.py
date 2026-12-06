"""
evaluator.py
Deterministic application logic that sits around the LLM calls:
- turns raw history into the compact form used in prompts
- applies the adaptive-difficulty rule as a safety net on top of
  whatever the LLM suggests, so the app behaves predictably even if
  the model's "next_difficulty" field is missing or malformed
"""

VALID_DIFFICULTIES = ("easy", "medium", "hard")


def decide_next_difficulty(score: float, llm_suggested: str = None) -> str:
    """
    Deterministic fallback rule (used to validate/override the LLM's
    suggestion so the app never crashes on unexpected output):
      score > 8   -> hard
      5 <= score <= 8 -> medium
      score < 5   -> easy
    """
    if llm_suggested in VALID_DIFFICULTIES:
        return llm_suggested

    if score > 8:
        return "hard"
    elif score >= 5:
        return "medium"
    else:
        return "easy"


def compact_history(history: list) -> list:
    """Reduce full history objects to the fields the prompts actually need."""
    compact = []
    for item in history:
        compact.append({
            "question": item.get("question"),
            "answer": item.get("answer"),
            "score": item.get("evaluation", {}).get("overall_score"),
        })
    return compact


def average_category_scores(history: list) -> dict:
    """Simple deterministic aggregation used as a sanity check / fallback
    for the dashboard if the LLM final-report call fails."""
    if not history:
        return {}

    fields = ["relevance", "technical_accuracy", "completeness", "clarity"]
    totals = {f: 0.0 for f in fields}
    count = 0

    for item in history:
        ev = item.get("evaluation", {})
        if not ev:
            continue
        count += 1
        for f in fields:
            totals[f] += float(ev.get(f, 0) or 0)

    if count == 0:
        return {}

    return {f: round(totals[f] / count, 1) for f in fields}

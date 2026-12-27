import json
from datetime import datetime, timezone
from .notes import DATA


def load_scores():
    """Read saved quiz results."""
    path = DATA / "scores.json"
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else []


def save_score(topic, correct, total):
    """Save a completed quiz score with its UTC date."""
    if not isinstance(correct, int) or not isinstance(total, int) or not 0 <= correct <= total or total <= 0:
        raise ValueError("Invalid score")
    scores = load_scores()
    scores.append({"topic": topic, "correct": correct, "total": total,
                   "date": datetime.now(timezone.utc).isoformat()})
    DATA.mkdir(parents=True, exist_ok=True)
    temp = DATA / "scores.tmp"
    temp.write_text(json.dumps(scores, indent=2), encoding="utf-8")
    temp.replace(DATA / "scores.json")
    return scores[-1]


def get_weak_topics():
    """Return topics whose cumulative accuracy is below 60 percent."""
    totals = {}
    for score in load_scores():
        counts = totals.setdefault(score["topic"], [0, 0])
        counts[0] += score["correct"]
        counts[1] += score["total"]
    return [{"topic": t, "accuracy": c / n} for t, (c, n) in sorted(totals.items()) if n and c / n < 0.6]

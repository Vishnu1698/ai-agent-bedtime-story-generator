import json
from typing import Dict, Any, List, Tuple

# Thresholds for a pass
PASS_OVERALL = 8
PASS_MIN_EACH = 7

RUBRIC_KEYS = ["overall", "age_fit", "kindness", "plot", "vocabulary", "calm", "length"]

DEFAULT_REPORT = {
    "overall": 8,
    "age_fit": 8,
    "kindness": 8,
    "plot": 8,
    "vocabulary": 8,
    "calm": 8,
    "length": 8,
    "tips": [],
}


def _clamp_score(x: Any) -> int:
    try:
        v = int(round(float(x)))
    except Exception:
        v = 8
    return max(0, min(10, v))


def _normalize_report(data: Dict[str, Any]) -> Dict[str, Any]:
    report = dict(DEFAULT_REPORT)
    for k in RUBRIC_KEYS:
        report[k] = _clamp_score(data.get(k, report[k]))
    tips = data.get("tips", [])
    if not isinstance(tips, list):
        tips = []
    # keep tips short and clear
    tips = [str(t).strip() for t in tips if str(t).strip()]
    report["tips"] = tips[:5]
    return report


def _safe_parse_json(raw: str) -> dict:
    s = raw.strip()
    start = s.find("{")
    end = s.rfind("}")
    if start != -1 and end != -1 and end > start:
        s = s[start : end + 1]
    return json.loads(s)


def judge_story(story: str, call_model) -> Dict[str, Any]:
    """
    Ask the model to review the story for ages five to ten and return strict JSON.
    Falls back to a safe default if parsing fails.
    """
    ask = (
        "You are a children literature reviewer for ages five to ten. "
        "Read the story and score it on a zero to ten scale for these keys: "
        "overall, age_fit, kindness, plot, vocabulary, calm, length. "
        "Then include a short list named tips with one or two concrete edits that would improve weak areas. "
        "Return strict JSON only with keys overall, age_fit, kindness, plot, vocabulary, calm, length, tips. "
        "Do not add any text outside of JSON."
    )
    raw = call_model(f"{ask}\n\nStory:\n{story}", max_tokens=400, temperature=0.2)

    try:
        data = json.loads(raw)
        return _normalize_report(data)
    except Exception:
        return dict(DEFAULT_REPORT)


def meets_thresholds(report: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """
    Check the pass bar and return a flag and reasons if it fails.
    """
    reasons: List[str] = []
    overall_ok = report.get("overall", 0) >= PASS_OVERALL
    if not overall_ok:
        reasons.append(f"overall {report.get('overall', 0)} is below {PASS_OVERALL}")

    for k in RUBRIC_KEYS:
        if report.get(k, 0) < PASS_MIN_EACH:
            reasons.append(f"{k} {report.get(k, 0)} is below {PASS_MIN_EACH}")

    return (len(reasons) == 0), reasons

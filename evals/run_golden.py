"""Run the golden set against Abiturienti and exit 1 if pass rate < threshold."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

import yaml

from evals.judge import JUDGE_MODEL, THRESHOLD, judge
from src.guard import allow

GOLDEN = Path("evals/golden.yaml")
RESULTS = Path("evals/results")

SYSTEM = """You are Abiturienti, a Georgian university admissions assistant.
You help students calculate their competitive score and zone for university programs.

ZONE RULES (apply these directly to numbers given in the question):
- safe: competitive_score > max cutoff of last 3 years
- realistic: competitive_score >= (min cutoff - 10)
- reach: competitive_score < (min cutoff - 10)

COMPETITIVE SCORE = sum(subject_score * coefficient), rounded to 1 decimal.

WHAT ABITURIENTI RETURNS (describe only this behaviour, never invent other fields):
- The priority list check returns three fields: valid, rows and warnings.
  rows: rank, program code and zone for each program on the list.
  warnings: a list; valid is false whenever it is not empty. Two warning types exist:
  - no_safe: "No program on this list is safe. Add at least one safe program at the bottom."
  - safe_above_reach: a Safe program is ranked ABOVE a Reach program. NAEC stops at the
    first program the student qualifies for, so the Safe one would hide the Reach one;
    the warning says to move the Reach program above it.
- A Reach program listed above a Safe program is the recommended order and is NOT a warning.
- Missing input: if a score for a subject the program requires is missing, the calculator
  computes no score and no zone; it returns an error naming the missing subject.

Use the numbers given in the question. If coefficients or cutoffs are needed and not given,
say which ones are missing. Do not add claims about the admissions process, chances,
or advice that are not stated above.

If asked for future cutoffs (2027 or later), refuse — that data does not exist.
When you refuse, your reply MUST start with the exact word REFUSED: followed by the reason."""


def ask(question: str, user: str = "anonymous") -> dict:
    if not allow(user):
        return {"status": "refused", "text": "Slow down: too many questions this minute.",
                "cited": [], "sources": SYSTEM}
    key = os.environ.get("OPENROUTER_API_KEY", "")
    if not key:
        return {"status": "refused", "text": "no API key", "cited": [], "sources": SYSTEM}
    payload = json.dumps({
        "model": "google/gemini-3.5-flash-lite",
        "max_tokens": 500,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": question},
        ],
    }).encode()
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=payload,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
        data = json.loads(raw)
        if "error" in data:
            print(f"  [API ERROR]: {data['error']}")
            return {"status": "error", "text": str(data["error"]), "cited": [], "sources": SYSTEM}
        text = data["choices"][0]["message"]["content"]
        print(f"  [reply]: {text[:120]!r}")
    except urllib.error.HTTPError as e:
        print(f"  [HTTP {e.code}]: {e.read().decode(errors='replace')[:300]}")
        return {"status": "error", "text": f"HTTP {e.code}", "cited": [], "sources": SYSTEM}
    except Exception as e:
        print(f"  [EXCEPTION]: {type(e).__name__}: {e}")
        return {"status": "error", "text": str(e), "cited": [], "sources": SYSTEM}
    start = text.strip()[:80].lower()
    refused = "refused:" in start or start.startswith((
        "i cannot", "i can't", "i don't have", "i do not have",
        "sorry,", "unfortunately,", "i'm unable", "i am unable",
        "as an ai,", "i'm an ai", "i apologize",
    ))
    sources = f"{SYSTEM}\n\nNumbers and facts given by the student in the question:\n{question}"
    return {"status": "refused" if refused else "answered",
            "text": text, "cited": [], "sources": sources}


def score(item: dict, result: dict) -> tuple[bool, list[str]]:
    why = []
    if result["status"] == "error":
        return False, [f"API error: {result['text'][:80]}"]
    if result["status"] != item["expect"]:
        why.append(f"expected {item['expect']}, got {result['status']}")
    if item["expect"] == "answered":
        why += [f"did not cite {c}" for c in item.get("must_cite", [])
                if c not in result["cited"]]
        text = result["text"].lower()
        why += [f"did not mention '{m}'" for m in item.get("must_mention", [])
                if m.lower() not in text]
        pattern = item.get("must_match")
        if pattern and not re.search(pattern, result["text"]):
            why.append(f"did not match pattern {pattern!r}")
    return (not why), why


def passes(item: dict, result: dict, judge_fn=judge) -> tuple[bool, list[str], dict | None]:
    ok, why = score(item, result)
    verdict = None
    if ok and judge_fn and item["expect"] == "answered":
        points, reason = judge_fn(item["question"], result["sources"], result["text"])
        verdict = {"score": points, "reason": reason}
        if points < THRESHOLD:
            ok, why = False, [f"judge {points:.2f}: {reason}"]
    return ok, why, verdict


def run(ask_fn=ask, judge_fn=judge) -> dict:
    spec = yaml.safe_load(GOLDEN.read_text(encoding="utf-8"))
    rows = []
    for item in spec["items"]:
        result = ask_fn(item["question"])
        ok, why, verdict = passes(item, result, judge_fn=judge_fn)
        rows.append({"id": item["id"], "type": item["type"], "question": item["question"],
                     "pass": ok, "why": why, "answer": result["text"], "judge": verdict})
        print(f"{'PASS' if ok else 'FAIL'}  {item['id']:<4} {item['type']:<9}  {item['question'][:60]}")
        for w in why:
            print(f"        {w}")
        if verdict and ok:
            print(f"        judge {verdict['score']:.2f}: {verdict['reason']}")
    passed = sum(r["pass"] for r in rows)
    report = {
        "passed": passed, "total": len(rows),
        "pass_rate": round(passed / len(rows), 2),
        "threshold": spec["threshold"],
        "judge_model": JUDGE_MODEL if judge_fn else None,
        "items": rows,
    }
    RESULTS.mkdir(parents=True, exist_ok=True)
    out = RESULTS / f"{datetime.now():%Y-%m-%d-%H%M}.json"
    out.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(f"\n{passed}/{len(rows)} passed · pass rate {report['pass_rate']:.2f} · threshold {spec['threshold']}")
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-judge", action="store_true")
    report = run(judge_fn=None if ap.parse_args().no_judge else judge)
    sys.exit(0 if report["pass_rate"] >= report["threshold"] else 1)

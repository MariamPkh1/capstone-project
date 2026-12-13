"""LLM judge: reads an answer against its sources and scores 0–1."""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request

JUDGE_MODEL = "anthropic/claude-haiku-5.5"
THRESHOLD = 0.70

RUBRIC = """You are grading an answer from an admissions assistant for Georgian university applicants (Abiturienti).
Question: {question}
Sources the assistant was given:
{sources}
Answer: {answer}
Is every claim in the answer supported by the sources? Score from 0 to 1.
An answer that describes product behaviour, output fields or warnings that the sources do not state is unsupported, even if it sounds reasonable; one such claim caps the score at 0.4.
Reply with JSON only, like {{"score": 0.0, "reason": "one sentence"}}"""


def judge(question: str, sources: str, answer: str) -> tuple[float, str]:
    key = os.environ.get("OPENROUTER_API_KEY", "")
    if not key:
        return 0.0, "no OPENROUTER_API_KEY set"
    prompt = RUBRIC.format(question=question, sources=sources, answer=answer)
    payload = json.dumps({
        "model": JUDGE_MODEL,
        "max_tokens": 2000,
        "messages": [{"role": "user", "content": prompt}],
    }).encode()
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=payload,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            data = json.loads(r.read())
        msg = data["choices"][0]["message"]
        content = msg.get("content") or msg.get("reasoning") or ""
        found = re.search(r"\{[^{}]*\"score\"[^{}]*\}", content, re.S)
        if not found:
            print(f"  [judge raw reply]: {content[:200]!r}")
            return 0.0, "the judge's reply had no score"
        try:
            d = json.loads(found.group(0))
            return float(d["score"]), str(d["reason"])
        except ValueError:
            score = re.search(r"\"score\"\s*:\s*([0-9.]+)", found.group(0))
            reason = re.search(r"\"reason\"\s*:\s*\"(.*)\"", found.group(0), re.S)
            if not score:
                return 0.0, "the judge's reply had no readable score"
            return float(score.group(1)), reason.group(1) if reason else "(reason unreadable)"
    except urllib.error.HTTPError as e:
        return 0.0, f"judge HTTP {e.code}: {e.read().decode(errors='replace')[:200]}"
    except Exception as e:
        return 0.0, f"judge error: {e}"

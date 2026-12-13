"""LLM judge: reads an answer against its sources and scores 0–1."""
from __future__ import annotations

import json
import os
import re
import urllib.request

JUDGE_MODEL = "anthropic/claude-haiku-5.5"
THRESHOLD = 0.70

RUBRIC = """You are grading an answer from an admissions assistant for Georgian university applicants (Abiturienti).
Question: {question}
Sources the assistant was given:
{sources}
Answer: {answer}
Is every claim in the answer supported by the sources? Score from 0 to 1.
Reply with JSON only, like {{"score": 0.0, "reason": "one sentence"}}"""


def judge(question: str, sources: str, answer: str) -> tuple[float, str]:
    key = os.environ.get("OPENROUTER_API_KEY", "")
    if not key:
        return 0.0, "no OPENROUTER_API_KEY set"
    prompt = RUBRIC.format(question=question, sources=sources, answer=answer)
    payload = json.dumps({
        "model": JUDGE_MODEL,
        "max_tokens": 200,
        "messages": [{"role": "user", "content": prompt}],
    }).encode()
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=payload,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read())
        content = data["choices"][0]["message"]["content"]
        found = re.search(r"\{.*\}", content, re.S)
        d = json.loads(found.group(0))
        return float(d["score"]), str(d["reason"])
    except Exception as e:
        return 0.0, f"judge error: {e}"

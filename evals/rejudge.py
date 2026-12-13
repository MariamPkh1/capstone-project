"""Re-judge saved answers with the current judge and compare with the hand verdicts in evals/hand_scores.yaml."""
from __future__ import annotations

import json
from pathlib import Path

import yaml

from evals.judge import THRESHOLD, judge
from evals.run_golden import SYSTEM

HAND = Path("evals/hand_scores.yaml")


def main() -> None:
    hand = yaml.safe_load(HAND.read_text(encoding="utf-8"))
    saved = json.loads(Path(hand["results_file"]).read_text(encoding="utf-8"))
    items = {row["id"]: row for row in saved["items"]}
    agree_before = agree_after = 0
    for item_id, mine in hand["verdicts"].items():
        row = items[item_id]
        human_pass = mine["verdict"] == "pass"
        old = row["judge"]["score"]
        sources = f"{SYSTEM}\n\nNumbers and facts given by the student in the question:\n{row['question']}"
        new, reason = judge(row["question"], sources, row["answer"])
        before, after = (old >= THRESHOLD) == human_pass, (new >= THRESHOLD) == human_pass
        agree_before += before
        agree_after += after
        print(f"{item_id:<4} human {mine['verdict']:<4} | judge before {old:.2f} ({'agree' if before else 'DISAGREE'})"
              f" | judge after {new:.2f} ({'agree' if after else 'DISAGREE'})")
        print(f"       judge after, reason: {reason}")
    total = len(hand["verdicts"])
    print(f"\nAgreement before: {agree_before} of {total} · after: {agree_after} of {total}")


if __name__ == "__main__":
    main()

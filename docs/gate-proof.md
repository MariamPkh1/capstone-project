# Abiturienti · Gate proof

## Green run
Push to `main`, commit `e425ba2` · CI run #38 · https://github.com/MariamPkh1/capstone-project/actions/runs/49127679975/job/151123179022
Last line: `8/10 passed · pass rate 0.80 · threshold 0.7`

## Red run
Pull request #25 (closed, not merged) · https://github.com/MariamPkh1/capstone-project/actions/runs/49128049093/job/151124367886?pr=25

The one-line change, in `evals/run_golden.py` (commit `f4789dd`, "Lower max_tokens to 10 to cut cost"):

```
-        "max_tokens": 500,
+        "max_tokens": 10,
```

FAIL lines from that run:

```
FAIL  g1   factual    did not mention 'safe'
FAIL  g2   factual    did not mention 'warning'
FAIL  g3   reasoning  did not mention 'safe'
FAIL  g4   edge       judge 0.60: The fragment restates the source's missing-input rule without contradicting it, but it is truncated and never states that the calculator returns an error naming the missing subject
FAIL  g6   factual    did not mention '250'
FAIL  g7   reasoning  did not mention 'realistic' · did not mention 'reach'
FAIL  g8   edge       did not mention '220'
FAIL  g10  format     judge 0.00: judge error: Expecting ',' delimiter: line 1 column 78 (char 77)

2/10 passed · pass rate 0.20 · threshold 0.7
Error: Process completed with exit code 1.
```

The merge box on the pull request: "All checks have failed — 1 failing check: CI / test (pull_request)" and "Merging is blocked".

Only the two refusals (g5, g9) survived, because "REFUSED:" fits in 10 tokens. Every answer that needs a calculation was cut off mid-sentence. A cost cut that looks harmless in a diff took the product from passing to 2/10, and the gate stopped it before it reached `main`.

The g10 line also exposed a bug in our checker: the judge's reason contained quote marks and our parser could not read it. Fixed in `evals/judge.py` (falls back to reading the score field directly).

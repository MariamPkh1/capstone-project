# Abiturienti · Gate proof

## Green run
PR #TODO · TODO_PASTE_GREEN_RUN_LINK_HERE
Last line: TODO/10 passed · pass rate TODO · threshold 0.70

## Red run
PR #TODO (closed, not merged) · TODO_PASTE_RED_RUN_LINK_HERE
The one-line change:
```
- messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
+ messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": question + " Answer in one word only."}]
```

FAIL lines from that run:
TODO — paste the FAIL lines from the CI log here

The merge button showed: "Some checks were not successful"

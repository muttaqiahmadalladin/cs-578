"""Grade MATH-500 completions with the CS 577 HW2 grader (math-verify 0.9.0).

Runs under the HW2 virtual environment, which has the grader's dependencies:
    <HW2>/.venv/bin/python llm/grade_math500.py <HW2>/code  < items.json  > graded.json
stdin: JSON list of {"gold": str, "completion": str}; stdout: list of
{"prediction": str | None, "correct": bool}.
"""
import json
import sys

sys.path.insert(0, sys.argv[1])
import math500_grader as g  # noqa: E402

out = []
for item in json.load(sys.stdin):
    try:
        r = g.grade(item["gold"], item["completion"])
        out.append({"prediction": r["prediction"], "correct": bool(r["correct"])})
    except Exception:  # a malformed completion must not stop the batch
        out.append({"prediction": None, "correct": False})
json.dump(out, sys.stdout)

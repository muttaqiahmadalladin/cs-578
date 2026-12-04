"""Group answer strings that llm/math500_grader.py (math-verify 0.9.0) treats as the same value.

Runs in the grader's environment, like llm/grade_math500.py:
    .grader/bin/python llm/merge_math500.py llm  < groups.json  > clusters.json
stdin: JSON list of lists of strings (one list per problem, most frequent string first).
stdout: for each list, a list of cluster indices, one per string. A string joins the first
earlier cluster whose representative (its first member) it is equivalent to in either
direction. A string the grader cannot parse stays alone.
"""
import json
import sys

sys.path.insert(0, sys.argv[1])
import math500_grader as g  # noqa: E402


def parsed(s):
    try:
        return g.parse_one(s)
    except Exception:
        return []


def same(a, b):
    try:
        return bool(a) and bool(b) and (g.equivalent(a, b) or g.equivalent(b, a))
    except Exception:
        return False


out = []
for strings in json.load(sys.stdin):
    reps, idx = [], []
    for s in strings:
        p = parsed(s)
        hit = next((i for i, r in enumerate(reps) if same(r, p)), None)
        if hit is None:
            reps.append(p)
            hit = len(reps) - 1
        idx.append(hit)
    out.append(idx)
json.dump(out, sys.stdout)

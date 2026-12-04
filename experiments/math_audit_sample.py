"""Draw the random audit samples of the graded MATH main run.   python -m experiments.math_audit_sample

CONFERENCE_PLAN.md, Part 2, Step B, and the draft pre-registration: a hand audit of 200 graded
answers and of 100 merged groups, with the error rates reported, before any verifier score.

- 200 of the 57,600 answers, uniformly (seed 578), graded:
  data/math/main_luna/audit_sample.json (gold, extracted answer, grader's label, and the
  auditor's label, empty until filled in by hand).
- 100 of the candidates in data/math/main_luna/answers.json that hold more than one spelling,
  uniformly (seed 578): data/math/main_luna/audit_merges.json (gold, whether the group was graded
  correct, its spellings, and the auditor's verdict on whether they are all the same value).

Calls no model. Running it again redraws the same samples but clears the auditor's fields.
"""
import json

import numpy as np

from experiments.math_main import DATA, problems
from llm.tasks import Math500

N, N_MERGES, SEED = 200, 100, 578


def main():
    probs = {p["pid"]: p for p in problems()}
    ok = {}
    for line in (DATA / "main_luna" / "generations.jsonl").read_text().splitlines():
        r = json.loads(line)
        if "error" not in r:
            ok[r["id"]] = r
    ids = sorted(ok)
    pick = [ids[i] for i in sorted(np.random.default_rng(SEED).choice(len(ids), N, replace=False))]
    graded = Math500().grade([(probs[ok[i]["pid"]], ok[i]["response"]) for i in pick])
    out = [{"id": i, "level": probs[ok[i]["pid"]]["level"], "gold": probs[ok[i]["pid"]]["gold"],
            "answer": key, "grader_correct": good, "auditor_correct": None, "note": ""}
           for i, (key, good) in zip(pick, graded)]
    path = DATA / "main_luna" / "audit_sample.json"
    path.write_text(json.dumps({"seed": SEED, "sample": out}, indent=1))
    print(f"wrote {len(out)} answers to {path.relative_to(DATA.parent.parent)}; "
          f"{sum(o['grader_correct'] for o in out)} graded correct")

    answers = json.loads((DATA / "main_luna" / "answers.json").read_text())
    groups = [(pid, c) for pid in sorted(answers) for c in answers[pid]["candidates"] if len(c["spellings"]) > 1]
    pick = sorted(np.random.default_rng(SEED).choice(len(groups), N_MERGES, replace=False))
    merges = [{"pid": groups[i][0], "gold": probs[groups[i][0]]["gold"], "graded_correct": groups[i][1]["correct"],
               "spellings": groups[i][1]["spellings"], "auditor_same_value": None, "note": ""} for i in pick]
    path = DATA / "main_luna" / "audit_merges.json"
    path.write_text(json.dumps({"seed": SEED, "groups_with_several_spellings": len(groups),
                                "sample": merges}, indent=1))
    print(f"wrote {len(merges)} of {len(groups)} merged groups to {path.relative_to(DATA.parent.parent)}")


if __name__ == "__main__":
    main()

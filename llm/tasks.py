"""Tasks with machine-checkable answers.

A task provides problems ({pid, stratum, gen_prompt, ...}), a verifier prompt
for a (problem, proposed answer) pair, and a grader that maps raw responses to
(answer key, correct). The answer key identifies distinct answers so each is
scored by the verifier once.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent


def math_grader() -> list[str]:
    """Command prefix that runs a llm/*_math500.py script under the MATH grader (llm/math500_grader.py)."""
    return [str(ROOT / ".grader/bin/python"), "{script}", str(ROOT / "llm")]


def run_grader(script: str, payload: str) -> str:
    cmd = [str(ROOT / "llm" / script) if c == "{script}" else c for c in math_grader()]
    return subprocess.run(cmd, input=payload, capture_output=True, text=True, check=True).stdout


def parse_int(text: str) -> int | None:
    """Last integer in the reply, ignoring commas/underscores/spaces inside it."""
    cleaned = re.sub(r"(?<=\d)[,_ ](?=\d)", "", text or "")
    found = re.findall(r"-?\d+", cleaned)
    return int(found[-1]) if found else None


VERIFY_TAIL = (
    " Without using any tools, code, or a calculator, judge how likely the proposed answer is to be "
    "exactly correct. Do not write out a full solution. Reply with only an integer from 0 to 100, "
    "your probability in percent that the proposed answer is correct."
)


class Multiplication:
    """Mental multiplication of two d-digit integers; difficulty rises with d."""

    name = "mul"

    def __init__(self, per_stratum: int, strata=(5, 6, 7), seed: int = 578):
        self.per_stratum, self.strata, self.seed = per_stratum, strata, seed

    def problems(self) -> list[dict]:
        out = []
        for d in self.strata:
            rng = np.random.default_rng(self.seed)
            for i in range(self.per_stratum):
                a, b = (int(x) for x in rng.integers(10 ** (d - 1), 10**d, size=2))
                out.append({
                    "pid": f"mul{d}_{self.seed}_{i}", "stratum": f"{d} digits", "a": a, "b": b, "gold": a * b,
                    "gen_prompt": f"Compute {a} * {b} mentally. Do not use any tools, code, or a calculator. "
                                  "Reply with only the final integer, no words and no separators.",
                })
        return out

    def verify_prompt(self, prob: dict, key: str) -> str:
        return f"Problem: compute {prob['a']} * {prob['b']}.\nProposed answer: {key}\n" + VERIFY_TAIL

    def grade(self, items: list[tuple[dict, str]]) -> list[tuple[str | None, bool]]:
        out = []
        for prob, response in items:
            y = parse_int(response)
            out.append((None if y is None else str(y), y == prob["gold"]))
        return out


class Math500:
    """The 200 MATH-500 problems (data/cs577_hw2), graded by llm/math500_grader.py."""

    name = "math500"

    def __init__(self, per_stratum: int | None = None, levels=(1, 2, 3, 4, 5), seed: int = 578):
        self.per_stratum, self.levels, self.seed = per_stratum, levels, seed

    def problems(self) -> list[dict]:
        rows = [json.loads(l) for l in (ROOT / "data/cs577_hw2/math500_test.jsonl").read_text().splitlines()]
        rng = np.random.default_rng(self.seed)
        out = []
        for level in self.levels:
            pool = [r for r in rows if r["level"] == level]
            if self.per_stratum is not None:
                pool = [pool[i] for i in sorted(rng.permutation(len(pool))[: self.per_stratum])]
            for r in pool:
                out.append({
                    "pid": "math500_" + r["unique_id"].replace("/", "_").removesuffix(".json"),
                    "stratum": f"level {level}", "problem": r["problem"], "gold": r["answer"],
                    "gen_prompt": "Solve this problem. Do not use any tools or code, and do not show your "
                                  "working. Reply with only the final answer in the form \\boxed{answer}.\n\n"
                                  + r["problem"],
                })
        return out

    def verify_prompt(self, prob: dict, key: str) -> str:
        return f"Problem: {prob['problem']}\n\nProposed answer: {key}\n\n" + VERIFY_TAIL.strip()

    def grade(self, items: list[tuple[dict, str]]) -> list[tuple[str | None, bool]]:
        payload = json.dumps([{"gold": p["gold"], "completion": r or ""} for p, r in items])
        out = run_grader("grade_math500.py", payload)
        graded = json.loads(out[out.index("[{"):] if items else "[]")
        return [(None if g["prediction"] is None else " ".join(g["prediction"].split()), g["correct"])
                for g in graded]


from llm.trivia import Trivia  # noqa: E402  (no import cycle: trivia does not import this module)

TASKS = {"mul": Multiplication, "math500": Math500, "trivia": Trivia}

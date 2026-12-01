"""Trivia task: the number- and date-answer questions of SimpleQA, graded exactly by code.

SimpleQA (Wei et al., 2024, MIT licence) has 4,326 short fact questions with one indisputable
answer each. Its own grading needs an LLM judge. We keep only questions whose answer is a pure
number, a year, a month and year, or a full date, so that correctness is an exact comparison
and wrong answers are many and distinct, which is what Best-of-N needs.

Build the question file from the original CSV:

    python -m llm.trivia /path/to/simple_qa_test_set.csv

Strata (the difficulty knob, like digit count in the multiplication task):
    year, month-year, date, number
"""
from __future__ import annotations

import ast
import csv
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "data" / "trivia" / "simpleqa_numeric.jsonl"
MONTHS = {m: i + 1 for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august", "september",
     "october", "november", "december"])}
MONTHS.update({k[:3]: v for k, v in list(MONTHS.items())})
MONTHS["sept"] = 9
FORMAT = {
    "year": "Reply with only the four-digit year, for example 1987.",
    "month-year": "Reply with only the month and year in the form YYYY-MM, for example 1987-04.",
    "date": "Reply with only the date in the form YYYY-MM-DD, for example 1987-04-23.",
    "number": "Reply with only the number, in digits, with no units, words or separators.",
}
VERIFY_TAIL = (
    "Without using any tools, code or search, judge how likely the proposed answer is to be exactly "
    "correct. Reply with only an integer from 0 to 100, your probability in percent that it is correct."
)


def parse_date(text: str):
    """(year, month or None, day or None), or None when the text is not one unambiguous date."""
    t = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", (text or "").lower())
    iso = re.fullmatch(r"\s*(\d{4})(?:-(\d{1,2}))?(?:-(\d{1,2}))?\s*\.?\s*", t)
    if iso:
        y, m, d = (int(x) if x else None for x in iso.groups())
        return (y, m, d) if (m is None or 1 <= m <= 12) and (d is None or 1 <= d <= 31) else None
    years = re.findall(r"(?<!\d)(\d{4})(?!\d)", t)
    months = [MONTHS[w] for w in re.findall(r"[a-z]+", t) if w in MONTHS]
    if len(years) != 1 or len(months) > 1:
        return None
    rest = re.sub(r"(?<!\d)\d{4}(?!\d)", " ", t)
    days = [int(x) for x in re.findall(r"(?<!\d)(\d{1,2})(?!\d)", rest)]
    if len(days) > 1 or (days and not months) or (days and not 1 <= days[0] <= 31):
        return None
    return (int(years[0]), months[0] if months else None, days[0] if days else None)


def parse_number(text: str):
    """The single number in the text as a float, or None."""
    t = re.sub(r"(?<=\d)[,_](?=\d{3}\b)", "", (text or "").strip())
    found = re.findall(r"-?\d+(?:\.\d+)?", t)
    return float(found[-1]) if found else None


def canonical(kind: str, value) -> str:
    if kind == "number":
        return f"{value:.6f}".rstrip("0").rstrip(".")
    y, m, d = value
    return f"{y:04d}" if kind == "year" else f"{y:04d}-{m:02d}" if kind == "month-year" else f"{y:04d}-{m:02d}-{d:02d}"


def answer_key(kind: str, response: str):
    """Canonical form of a model reply for this question kind, or None if it does not parse."""
    if kind == "number":
        v = parse_number(response)
        return None if v is None else canonical(kind, v)
    lines = (response or "").strip().splitlines()
    d = parse_date(lines[-1]) if lines else None
    if d is None:
        return None
    y, m, dd = d
    if kind == "year":
        return canonical(kind, (y, None, None))  # a fuller date still names the year
    if kind == "month-year":
        return None if m is None else canonical(kind, (y, m, None))
    return None if m is None or dd is None else canonical(kind, (y, m, dd))


def build(csv_path: str) -> None:
    rows = list(csv.DictReader(open(csv_path, newline="", encoding="utf-8")))
    out, dropped = [], 0
    for i, r in enumerate(rows):
        meta = ast.literal_eval(r["metadata"])
        raw = r["answer"].strip()
        if meta.get("answer_type") == "Number":
            if not re.fullmatch(r"-?\d[\d,]*(\.\d+)?\.?", raw):
                dropped += 1  # has units or words: cannot be graded by comparison alone
                continue
            kind, gold = "number", canonical("number", parse_number(raw.rstrip(".")))
        elif meta.get("answer_type") == "Date":
            d = parse_date(raw)
            if d is None:
                dropped += 1
                continue
            kind = "year" if d[1] is None else "month-year" if d[2] is None else "date"
            gold = canonical(kind, d)
        else:
            continue
        out.append({"qid": f"simpleqa_{i:04d}", "kind": kind, "topic": meta.get("topic"),
                    "question": r["problem"].strip(), "gold": gold, "gold_raw": raw})
    FILE.parent.mkdir(parents=True, exist_ok=True)
    FILE.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in out))
    counts = {k: sum(x["kind"] == k for x in out) for k in FORMAT}
    print(f"kept {len(out)} questions {counts}; dropped {dropped} number/date questions that do not parse cleanly")


class Trivia:
    """Same interface as the tasks in llm/tasks.py."""

    name = "trivia"

    def __init__(self, per_stratum: int | None = None, strata=("year", "month-year", "date", "number"),
                 seed: int = 578):
        self.per_stratum, self.strata, self.seed = per_stratum, strata, seed

    def problems(self) -> list[dict]:
        rows = [json.loads(l) for l in FILE.read_text().splitlines()]
        out = []
        for kind in self.strata:
            pool = [r for r in rows if r["kind"] == kind]
            if self.per_stratum is not None:
                rng = np.random.default_rng(self.seed)
                pool = [pool[i] for i in sorted(rng.permutation(len(pool))[: self.per_stratum])]
            for r in pool:
                out.append({
                    "pid": r["qid"], "stratum": kind, "question": r["question"], "gold": r["gold"],
                    "gen_prompt": "Answer this question from memory. Do not use any tools, code or search. "
                                  "If you are unsure, give your best guess. " + FORMAT[kind]
                                  + "\n\nQuestion: " + r["question"],
                })
        return out

    def verify_prompt(self, prob: dict, key: str) -> str:
        return f"Question: {prob['question']}\nProposed answer: {key}\n\n" + VERIFY_TAIL

    def grade(self, items: list[tuple[dict, str]]) -> list[tuple[str | None, bool]]:
        out = []
        for prob, response in items:
            key = answer_key(prob["stratum"], response)
            out.append((key, key is not None and key == prob["gold"]))
        return out


if __name__ == "__main__":
    build(sys.argv[1])

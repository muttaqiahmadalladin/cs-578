"""The MATH grader, on math-verify 0.9.0.

    prediction: the content of the last \\boxed{...} in the completion, stripped; None if there is none
    correct:    math_verify.verify(gold, prediction), each parsed as \\boxed{<string>}

Two corrections to math-verify, both found by the grading audit (results/math_main_audit.md):
  - a row break with spacing (\\\\[2pt]) is read as a plain row break; math-verify otherwise reads
    "[2pt]" as the product 2*p*t inside the next matrix entry;
  - when both sides are numbers below 1e-6 in size, a match must also hold at 30 significant
    digits; math-verify otherwise calls -1/2004! equal to 1/2004!.

Runs in .grader/ (python3 -m venv .grader && .grader/bin/pip install math-verify==0.9.0); see
llm/tasks.py.
"""
import re

import sympy
from math_verify import parse, verify

# A row break with extra spacing, as in \begin{pmatrix}a\\[2pt]b\end{pmatrix}: math-verify reads the
# "[2pt]" as the product 2*p*t inside the next entry, so a correct matrix grades wrong.
ROW_SPACING = re.compile(r"\\\\\s*\[\s*-?[0-9.]+\s*(?:pt|em|ex|mm|cm|in|bp|mu|sp|pc|dd)\s*\]")


def last_boxed(text):
    """Content of the last \\boxed{...}, braces matched; None if there is none."""
    i = text.rfind("\\boxed")
    if i < 0:
        return None
    j = text.find("{", i)
    if j < 0:
        return None
    depth = 0
    for k in range(j, len(text)):
        depth += (text[k] == "{") - (text[k] == "}")
        if depth == 0:
            return text[j + 1:k]
    return None


def parse_one(s):
    return parse("\\boxed{" + ROW_SPACING.sub(r"\\\\", s) + "}")


def tiny_mismatch(gold, pred):
    """Both sides are numbers below 1e-6 in size that differ at 30 significant digits.

    math-verify calls -1/2004! equal to 1/2004! (and to 1/2005!): at that size both evaluate to 0.
    """
    try:
        a, b = gold[0], pred[0]
        if not all(isinstance(x, sympy.Expr) and x.is_number for x in (a, b)):
            return False
        x, y = sympy.N(a, 30), sympy.N(b, 30)
        big = max(abs(x), abs(y))
        return bool(big < 1e-6 and abs(x - y) > 1e-12 * big)
    except Exception:
        return False


def equivalent(gold, pred):
    return verify(gold, pred) and not tiny_mismatch(gold, pred)


def grade(gold, completion):
    pred = last_boxed(completion or "")
    if pred is None:
        return {"prediction": None, "correct": False}
    pred = pred.strip()
    return {"prediction": pred, "correct": bool(pred) and equivalent(parse_one(gold), parse_one(pred))}

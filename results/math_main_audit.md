# Grading audit of the MATH main run (4 December 2026)

CONFERENCE_PLAN.md, Part 2, Step B asks for an answer-equivalence checker and an audit of
200 graded answers before any verifier scores the pools, because a grading error looks exactly
like a wrong answer winning. This file records what was checked. No verifier was called and no
selector (plurality vote or otherwise) was computed on the main pools.

## The grader

`llm/math500_grader.py`, on math-verify 0.9.0: the answer is the content of the last `\boxed{}`,
compared with the gold answer by math-verify. The two corrections below came out of this audit.

## Targeted audit 1: frequent wrong answers

A systematic grading error hides where many samples give the same "wrong" answer. Every wrong
spelling given by at least 16 of a problem's 64 answers was listed (487 spellings, 417 problems);
the 119 where either side is not a plain number were read against the gold answer.

Found: **math-verify reads the row break with spacing `\\[2pt]` as the product 2·p·t** inside
the next matrix entry. Luna writes matrices that way, so 120 correct answers graded wrong:
`math_precalculus_355` (63 of 64) and `math_precalculus_518` (54). Fixed in the grader: such a
break is read as a plain row break before parsing. No pilot reply and no gold answer contains one.

The other 117 are genuinely wrong (different values, signs, open against half-open intervals,
"no solution" replies).

## Targeted audit 2: answers graded correct that do not look like the gold

All 176 correct spellings whose text differs from the gold beyond spacing, `\dfrac` and units
were read. Found: **math-verify calls −1/2004! and 1/2005! equal to 1/2004!**: at that size both
sides evaluate to 0. 27 answers to `math_intermediate_algebra_714` graded correct wrongly. Fixed
in the grader: when both sides are numbers below 1e-6 in size, a match must also hold at 30
significant digits. The other 175 are genuinely equivalent (for example 4(2/3)^5(3/5)^4 = 128/1875,
3√3630 = 33√30, products like 12·12·11 = 1584 written out).

## Random audit: 200 answers

`experiments/math_audit_sample.py` draws 200 of the 57,600 answers uniformly (seed 578) and
grades them: `data/math/main_luna/audit_sample.json`. Each extracted answer
was compared with the gold answer by Claude. **0 of 200 labels disagree**, so the
error rate on a random answer is below about 1.5% (95%, rule of three). Both random audits were read by Claude, not by a person, and are accepted as the audit
without a second reader (4 December 2026).

## Random audit: 100 merged groups

Spellings of the same value are merged into one candidate (548 candidates hold more than one
spelling). 100 of them, drawn uniformly (seed 578), were read: `data/math/main_luna/audit_merges.json`.
**1 merge is wrong** (two different expressions, about 1.67 and 0.76, in one group) and **2 are
borderline** ("c = 3 is excluded, so no solution exists" with "3"; "102" with "102_{62}"). All
three are groups of wrong answers, so no correct/wrong label changes. The threshold in the
analysis plan (`data/math/ANALYSIS_PLAN.md`) for fixing the merge rule is more than 5 of 100.

## Answers with no `\boxed{}`

103 of the 57,600 replies have no `\boxed{}` and are unparsed. They are not spread out: 52 are in
`math_intermediate_algebra_260` (a pick-the-letters question; most reply "B, C", which is correct),
46 in `math_prealgebra_296` (same kind; "ACF" is correct), 4 in `math_algebra_308`, 1 in
`math_precalculus_382`. Reading each unboxed reply as its answer instead would raise the correct
count by 52 and 19 answers in the first two problems and change nothing else. Mixed or not is the
same for all four pools under either rule. The rule (unparsed: score −1, never selected over a
parsed answer) is stated in `data/math/ANALYSIS_PLAN.md`.

## Timeouts

math-verify stops a comparison after 5 seconds and calls it unequal. Four comparisons time out,
all on `math_intermediate_algebra_729` (gold 2500, answers built from double factorials such as
`49!!`), all clearly wrong. No label depends on machine speed.

"""Load every saved answer pool and judge into one shape, for the k-axis experiments.

No model calls. A *cell* is one answer pool (one generator on one task) with the judges that
scored it. For each problem the pool is the list of saved answers in sample order, each an
(answer key, correct) pair; an unparsed answer has key None and is never selected.

A judge is a dict (pid, key) -> {call index: score 0-100} plus its number of calls. Integer
judges are rounded to the integer, exactly as experiments/story.py does, so one-call and k-call
ties match the paper. Continuous judges (a probability read from token log-probabilities) are
not rounded.

Cells (names are what --cells takes):
  mul_gemini     Gemini's multiplication answers (64 per problem): Gemini, GPT Luna, Jev (5 passes)
  mul_luna       GPT Luna's multiplication answers (128 per problem): GPT Luna (5), Jev (1)
  trivia_luna    GPT Luna's trivia answers (64): GPT Luna (5), Jev (1)
  math_pilot     MATH pilot, 60 MATH-500 problems: GPT Luna (5), GPT Terra (5)
  math_main      MATH main, 417 mixed pools: GPT Luna (5), GPT Terra (5), and any new judge
                 file data/math/main_luna/votes_<name>.jsonl or scores_<name>_yesno.jsonl
  math_repeat    MATH main, the 100 pools with a second batch: GPT Luna with 10 calls
  replication    every folder data/math/replication/<tag>/ that has answers.json and judge files

Judges listed as "shared" in a cell are evaluated on the problems all of them completed, as the
paper does. A judge found on disk later is evaluated on the problems it completed itself.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
MATH = ROOT / "data" / "math"
CALLS = 5
KNOWN_MATH_FILES = {"votes_gpt-6-luna.jsonl", "votes_gpt-6.1-terra.jsonl", "votes_gpt-6-luna_batch2.jsonl"}


@dataclass
class Judge:
    name: str
    votes: dict            # (pid, key) -> {call: score}
    calls: int
    continuous: bool = False
    shared: bool = True    # evaluated on the cell's shared problem set


@dataclass
class Cell:
    name: str
    label: str
    answers: dict          # pid -> [(key or None, correct 0/1)]
    judges: list = field(default_factory=list)


@dataclass
class Pool:
    """One problem's saved answers, grouped into distinct parsed answers."""
    pid: str
    keys: list             # distinct parsed answers, first-appearance order
    counts: np.ndarray     # (D,) copies of each in the full pool
    correct: np.ndarray    # (D,) 0/1
    draw_index: np.ndarray # (R,) distinct index of each saved answer, -1 if unparsed

    @property
    def size(self):
        return len(self.draw_index)

    @property
    def mixed(self):
        return bool(self.correct.any()) and not bool((self.correct.all() and (self.draw_index >= 0).all()))


def make_pool(pid, answers):
    index, keys, corr = {}, [], []
    draw = []
    for k, c in answers:
        if k is None:
            draw.append(-1)
            continue
        if k not in index:
            index[k] = len(keys)
            keys.append(k)
            corr.append(float(c))
        draw.append(index[k])
    draw = np.array(draw, int)
    counts = np.bincount(draw[draw >= 0], minlength=len(keys)).astype(float)
    return Pool(pid, keys, counts, np.array(corr, float), draw)


def call_matrix(judge: Judge, pool: Pool) -> np.ndarray:
    """(D, calls) score matrix; integer judges rounded as in experiments/story.py."""
    M = np.array([[judge.votes[(pool.pid, k)][j] for j in range(judge.calls)] for k in pool.keys], float)
    return M if judge.continuous else np.round(M)


def complete(judge: Judge, pool: Pool) -> bool:
    return all(all(j in judge.votes.get((pool.pid, k), {}) for j in range(judge.calls)) for k in pool.keys)


def fold_of(pid: str, folds: int = 2) -> int:
    return int(hashlib.sha1(pid.encode()).hexdigest()[:8], 16) % folds


# ---------------------------------------------------------------------------------------------
# File readers


def read_votes(path: Path, offset: int = 0) -> dict:
    from experiments.revision_checks import load_votes
    out = {}
    for key, d in load_votes(path).items():
        out[key] = {j + offset: v for j, v in d.items()}
    return out


def read_yesno(path: Path) -> dict:
    """scores_<name>_yesno.jsonl from experiments/kaxis/judge.py: one continuous score per candidate."""
    out = {}
    for line in path.read_text().splitlines():
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if "error" in r or r.get("yes_prob") is None:
            continue
        out[(r["pid"], r["key"])] = {0: 100.0 * float(r["yes_prob"])}
    return out


def calls_in(votes: dict) -> int:
    """The largest c such that most candidates have calls 0..c-1 (new judge files)."""
    if not votes:
        return 0
    sizes = [len(d) for d in votes.values()]
    return int(np.median(sizes))


def discover(folder: Path, skip=()) -> list:
    judges = []
    for path in sorted(folder.glob("votes_*.jsonl")):
        if path.name in skip:
            continue
        v = read_votes(path)
        judges.append(Judge(path.stem.removeprefix("votes_"), v, calls_in(v), shared=False))
    for path in sorted(folder.glob("scores_*_yesno.jsonl")):
        v = read_yesno(path)
        name = path.stem.removeprefix("scores_").removesuffix("_yesno") + " (yes/no probability)"
        judges.append(Judge(name, v, 1, continuous=True, shared=False))
    return [j for j in judges if j.calls > 0]


# ---------------------------------------------------------------------------------------------
# Cells


def _story():
    from experiments import story
    return story


def cell_mul_gemini():
    s = _story()
    full = ROOT / "data" / "full_mul"
    jev = s.jev_passes()
    return Cell("mul_gemini", "Multiplication, Gemini's answers", s.load_answers(), [
        Judge("Gemini", read_votes(full / "verifications_votes.jsonl"), CALLS),
        Judge("GPT Luna", read_votes(full / "votes_gpt-6-luna.jsonl"), CALLS),
        Judge("Jev", {k: dict(v) for k, v in jev.items()}, CALLS)])


def cell_gpt(task, tag, responses, label):
    s = _story()
    return Cell(f"{task}_luna" if task == "mul" else "trivia_luna", label, s.gpt_answers(task, tag, responses), [
        Judge("GPT Luna", read_votes(ROOT / "data" / tag / "votes_gpt-6-luna.jsonl"), CALLS),
        Judge("Jev", s.jev_single(ROOT / "data" / tag / "jev_scores_single.jsonl"), 1)])


def cell_math_pilot():
    s = _story()
    pilot = MATH / "pilot_luna_answer"
    return Cell("math_pilot", "MATH pilot (60 MATH-500 problems), GPT Luna's answers", s.math_answers(), [
        Judge("GPT Luna", read_votes(pilot / "votes_gpt-6-luna.jsonl"), CALLS),
        Judge("GPT Terra", read_votes(pilot / "votes_gpt-6.1-terra.jsonl"), CALLS)])


def cell_math_main():
    s = _story()
    main = MATH / "main_luna"
    judges = [Judge("GPT Luna", read_votes(main / "votes_gpt-6-luna.jsonl"), CALLS),
              Judge("GPT Terra", read_votes(main / "votes_gpt-6.1-terra.jsonl"), CALLS)]
    judges += discover(main, skip=KNOWN_MATH_FILES)
    return Cell("math_main", "MATH main (417 mixed pools), GPT Luna's answers", s.math_answers("main_luna"), judges)


def cell_math_repeat():
    s = _story()
    main = MATH / "main_luna"
    v = read_votes(main / "votes_gpt-6-luna.jsonl")
    v2 = read_votes(main / "votes_gpt-6-luna_batch2.jsonl", offset=CALLS)
    both = {k: {**v.get(k, {}), **d} for k, d in v2.items()}
    answers = s.math_answers("main_luna")
    pids = {p for p, _ in both}
    return Cell("math_repeat", "MATH main, 100 pools with a second batch of five GPT Luna calls",
                {p: a for p, a in answers.items() if p in pids}, [Judge("GPT Luna, 10 calls", both, 2 * CALLS)])


def cells_replication():
    out = []
    base = MATH / "replication"
    if not base.exists():
        return out
    for folder in sorted(p for p in base.iterdir() if p.is_dir() and (p / "answers.json").exists()):
        s = _story()
        saved = json.loads((folder / "answers.json").read_text())
        answers = {pid: [(c["key"], float(c["correct"])) for c in a["candidates"] for _ in range(c["count"])]
                   + [(None, 0.0)] * a["unparsed"] for pid, a in saved.items()}
        judges = discover(folder)
        for j in judges:
            j.shared = False
        out.append(Cell(f"replication:{folder.name}", f"Replication, {folder.name}", answers, judges))
    return out


LOADERS = {
    "mul_gemini": lambda: [cell_mul_gemini()],
    "mul_luna": lambda: [cell_gpt("mul", "gpt_luna_mul", 128, "Multiplication, GPT Luna's answers (128 per problem)")],
    "trivia_luna": lambda: [cell_gpt("trivia", "gpt_luna_trivia", 64, "Trivia, GPT Luna's answers")],
    "math_pilot": lambda: [cell_math_pilot()],
    "math_main": lambda: [cell_math_main()],
    "math_repeat": lambda: [cell_math_repeat()],
    "replication": cells_replication,
}
DEFAULT_CELLS = ["math_main", "math_repeat", "mul_gemini", "mul_luna", "trivia_luna", "math_pilot"]


def load_cells(names):
    out = []
    for n in names:
        if n not in LOADERS:
            raise SystemExit(f"unknown cell {n!r}; choose from {', '.join(LOADERS)}")
        out += LOADERS[n]()
    return out


def problem_sets(cell: Cell, which: str = "mixed"):
    """judge name -> list of Pool, on the problems that judge (and the shared judges) completed."""
    pools = {pid: make_pool(pid, a) for pid, a in cell.answers.items()}
    shared = [j for j in cell.judges if j.shared]
    base = [p for p in sorted(pools) if all(complete(j, pools[p]) for j in shared)]
    out = {}
    for j in cell.judges:
        ps = base if j.shared else [p for p in sorted(pools) if complete(j, pools[p])]
        ps = [pools[p] for p in ps]
        if which == "mixed":
            ps = [p for p in ps if p.mixed]
        out[j.name] = ps
    return out


def add_common_args(ap: argparse.ArgumentParser):
    ap.add_argument("--cells", nargs="+", default=DEFAULT_CELLS, help=f"answer pools to use (default: {' '.join(DEFAULT_CELLS)})")
    ap.add_argument("--set", default="mixed", choices=["mixed", "all"],
                    help="mixed pools only (default) or every complete problem")
    ap.add_argument("--judges", nargs="*", help="only these judges (names as printed)")
    ap.add_argument("--max-problems", type=int, help="first N problems per judge, for a quick check")
    ap.add_argument("--seed", type=int, default=0)

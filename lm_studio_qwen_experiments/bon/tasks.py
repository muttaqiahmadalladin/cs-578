"""Reproducible integer-answer tasks and a deliberately partial verifier."""

import math
import random
import re
from dataclasses import dataclass
from itertools import product


MODULUS = 30
FINAL_INSTRUCTION = "\nWrite only the integer on one line. Example format: 42"


@dataclass(frozen=True)
class Task:
    id: str
    family: str
    prompt: str
    answer: int
    residue: int
    bounds: tuple[int, int] | None
    estimate: float
    difficulty: str


def _inventory(rng, difficulty):
    row_range, cost_range, quantity_range, margin_range, max_fee = {
        "easy": ((1, 1), (3, 15), (1, 7), (-2, 8), 9),
        "medium": ((2, 3), (4, 30), (2, 15), (-4, 18), 15),
        "hard": ((3, 7), (5, 50), (2, 28), (-6, 30), 38),
    }[difficulty]
    rows = []
    for _ in range(rng.randint(*row_range)):
        cost = rng.randint(*cost_range)
        rows.append((rng.randint(*quantity_range), cost, cost + rng.randint(*margin_range), rng.randint(0, max_fee)))
    entries = "\n".join(f"{qty}, {cost}, {price}, {fee}" for qty, cost, price, fee in rows)
    prompt = (
        "A shop records rows as (quantity sold, cost per unit, sale price per unit, row fee). "
        "Each row contributes quantity times (sale price minus cost), minus the fee once. "
        f"What is the total profit in whole units?\n{entries}"
    )
    answer = sum(qty * (price - cost) - fee for qty, cost, price, fee in rows)
    residue = 0
    for qty, cost, price, fee in rows:
        residue = (residue + (qty % MODULUS) * ((price - cost) % MODULUS) - fee % MODULUS) % MODULUS
    estimate = sum(
        25 * round(qty / 5) * round((price - cost) / 5) - 10 * round(fee / 10)
        for qty, cost, price, fee in rows
    )
    return prompt, answer, residue, None, estimate


def _grid_paths(rng, difficulty):
    row_range, column_range, blocker_range = {
        "easy": ((2, 3), (2, 4), (0, 2)),
        "medium": ((3, 4), (3, 5), (1, 2)),
        "hard": ((4, 7), (4, 8), (1, 5)),
    }[difficulty]
    rows, columns = rng.randint(*row_range), rng.randint(*column_range)
    cells = list(product(range(1, rows + 1), range(1, columns + 1)))
    blocked = set(rng.sample(cells[1:-1], rng.randint(*blocker_range)))
    prompt = (
        f"A grid has {rows} rows and {columns} columns. Rows are numbered from top to bottom "
        "and columns from left to right, both starting at 1. Start at (row 1, column 1) "
        f"and end at (row {rows}, column {columns}). A move goes one cell down or right. "
        f"Blocked cells (row, column) are {sorted(blocked)}. How many paths avoid all blocked cells?"
    )

    def count_paths(row, column):
        if row > rows or column > columns or (row, column) in blocked:
            return 0
        if (row, column) == (rows, columns):
            return 1
        return count_paths(row + 1, column) + count_paths(row, column + 1)

    counts = [0] * (columns + 1)
    counts[1] = 1
    for row, column in cells:
        counts[column] = 0 if (row, column) in blocked else (counts[column] + counts[column - 1]) % MODULUS
    total_paths = math.comb(rows + columns - 2, rows - 1)
    # Approximate the events of crossing the individual blockers as independent.
    estimate = total_paths * math.prod(
        1 - math.comb(row + column - 2, row - 1)
        * math.comb(rows - row + columns - column, rows - row) / total_paths
        for row, column in sorted(blocked)
    )
    return prompt, count_paths(1, 1), counts[columns], (0, total_paths), estimate


def _bounded_coins(rng, difficulty):
    type_range, max_value, limit_range = {
        "easy": ((2, 3), 7, (1, 3)),
        "medium": ((3, 4), 11, (2, 4)),
        "hard": ((4, 6), 15, (2, 5)),
    }[difficulty]
    values = sorted(rng.sample(range(2, max_value + 1), rng.randint(*type_range)))
    limits = [rng.randint(*limit_range) for _ in values]
    if difficulty == "hard":
        target = rng.randint(15, 55)
    else:
        target = sum(value * rng.randint(0, limit) for value, limit in zip(values, limits)) or values[0]
    prompt = (
        f"There are coin types with (value, maximum count) pairs {list(zip(values, limits))}. "
        f"How many distinct selections have total value exactly {target}? You may use zero coins of a type. "
        "A selection is determined by how many coins of each type it contains. Order does not matter."
    )
    answer = sum(
        sum(value * count for value, count in zip(values, counts)) == target
        for counts in product(*(range(limit + 1) for limit in limits))
    )
    ways = [1] + [0] * target
    for value, limit in zip(values, limits):
        ways = [
            sum(ways[total - count * value] for count in range(min(limit, total // value) + 1)) % MODULUS
            for total in range(target + 1)
        ]
    selections = math.prod(limit + 1 for limit in limits)
    # Approximate the value of a uniformly drawn selection with a normal density.
    mean = sum(value * limit / 2 for value, limit in zip(values, limits))
    variance = sum(value**2 * limit * (limit + 2) / 12 for value, limit in zip(values, limits))
    deviation = math.sqrt(variance)
    standardized_target = (target - mean) / deviation
    density = math.exp(-0.5 * standardized_target**2) / (deviation * math.sqrt(2 * math.pi))
    estimate = selections * density
    return prompt, answer, ways[target], (0, selections), estimate


def _modular_updates(rng, difficulty):
    modulus_factor, step_range, max_multiplier, max_offset = {
        "easy": ((2, 3), (1, 1), 5, 10),
        "medium": ((2, 5), (2, 3), 8, 18),
        "hard": ((4, 16), (4, 9), 13, 32),
    }[difficulty]
    modulus = MODULUS * rng.randint(*modulus_factor)
    start = rng.randrange(modulus)
    updates = [
        (rng.randint(2, max_multiplier), rng.randint(-max_offset, max_offset))
        for _ in range(rng.randint(*step_range))
    ]
    prompt = (
        f"Start with x = {start}. Apply these (multiplier, offset) pairs in order: {updates}. "
        f"For each pair (a, b), replace x by the least nonnegative remainder of a*x + b upon division by {modulus}. "
        "What is x after the last pair?"
    )
    answer = start
    for multiplier, offset in updates:
        answer = (multiplier * answer + offset) % modulus
    residue = start % MODULUS
    for multiplier, offset in updates:
        residue = (multiplier * residue + offset) % MODULUS
    return prompt, answer, residue, (0, modulus - 1), (modulus - 1) / 2


FAMILIES = {
    "inventory": _inventory,
    "grid_paths": _grid_paths,
    "bounded_coins": _bounded_coins,
    "modular_updates": _modular_updates,
}


DIFFICULTIES = ("easy", "medium", "hard")


def make_tasks(count: int, seed: int, *, profile: str = "mixed") -> list[Task]:
    if count < 1:
        raise ValueError("count must be positive")
    if profile not in {"mixed", "hard"}:
        raise ValueError("profile must be mixed or hard")
    rng = random.Random(seed)
    families = list(FAMILIES)
    tasks = []
    seen = set()
    for index in range(count):
        if index % len(families) == 0:
            rng.shuffle(families)
        family = families[index % len(families)]
        difficulty_index = (index // len(families)) % len(DIFFICULTIES)
        difficulty = DIFFICULTIES[difficulty_index] if profile == "mixed" else "hard"
        for _ in range(4096):
            prompt, answer, residue, bounds, estimate = FAMILIES[family](rng, difficulty)
            if prompt not in seen:
                break
        else:
            raise ValueError(f"could not generate another unique {difficulty} {family} task")
        seen.add(prompt)
        tasks.append(Task(
            f"{family}-{index + 1:04}", family, prompt + FINAL_INSTRUCTION, answer, residue, bounds, estimate, difficulty
        ))
    return tasks


def parse_answer(text: str) -> int | None:
    lines = text.strip().splitlines()
    if not lines:
        return None
    final_line = lines[-1].strip(" `*$\t")
    labeled = re.fullmatch(r"FINAL:\s*(.+)", final_line, flags=re.IGNORECASE)
    if labeled:
        final_line = labeled[1].strip(" `*$\t")
    elif len(lines) != 1:
        return None
    boxed = re.fullmatch(r"\\boxed\{\s*([+-]?[0-9]{1,20})\s*\}", final_line)
    match = boxed or re.fullmatch(r"([+-]?[0-9]{1,20})", final_line)
    return int(match[1]) if match else None


def is_correct(task: Task, text: str) -> bool:
    return parse_answer(text) == task.answer


def verifier_score(task: Task, text: str) -> int:
    """Score necessary arithmetic conditions without using the exact answer."""
    return _modular_score(task, parse_answer(text))


def _modular_score(task: Task, answer: int | None) -> int:
    if answer is None:
        return 0
    if task.bounds and not task.bounds[0] <= answer <= task.bounds[1]:
        return 5
    # These checks only identify a congruence class, so wrong answers can tie at 100.
    return 5 + sum(
        weight for modulus, weight in ((2, 25), (3, 30), (5, 40))
        if (answer - task.residue) % modulus == 0
    )


def plausibility_score(task: Task, text: str) -> int:
    """Blend arithmetic checks with closeness to a rough estimate."""
    answer = parse_answer(text)
    arithmetic_score = _modular_score(task, answer)
    if arithmetic_score <= 5:
        return arithmetic_score
    scale = max(2, abs(task.estimate) / 4)
    closeness = 1 / (1 + abs(answer - task.estimate) / scale)
    return round(0.6 * arithmetic_score + 40 * closeness)


def _check():
    tasks = make_tasks(320, 42)
    assert tasks == make_tasks(320, 42)
    assert make_tasks(7, 42) == tasks[:7]
    assert len({task.prompt for task in tasks}) == 320
    assert all(sum(task.family == family for task in tasks) == 80 for family in FAMILIES)
    pairs = {(family, difficulty) for family in FAMILIES for difficulty in DIFFICULTIES}
    assert {(task.family, task.difficulty) for task in tasks[:12]} == pairs
    assert {(task.family, task.difficulty) for task in tasks[12:24]} == pairs
    assert [task.difficulty for task in tasks[:8]] == ["easy"] * 4 + ["medium"] * 4
    assert all(task.difficulty == "hard" for task in make_tasks(12, 42, profile="hard"))
    for task in tasks:
        reply = f"Some work.\nFINAL: {task.answer}"
        assert is_correct(task, reply)
        assert verifier_score(task, reply) == 100
        assert 60 <= plausibility_score(task, reply) <= 100
    task = next(task for task in tasks if task.family == "inventory")
    false_positive = f"FINAL: {task.answer + MODULUS}"
    assert not is_correct(task, false_positive) and verifier_score(task, false_positive) == 100
    task = next(task for task in tasks if task.family == "inventory" and task.estimate - task.answer > MODULUS)
    assert plausibility_score(task, str(task.answer + MODULUS)) > plausibility_score(task, str(task.answer))
    assert parse_answer("Reasoning.\n \\boxed{17}") is None
    assert parse_answer("Reasoning.\n**FINAL:** $\\boxed{-17}$\n") == -17
    assert parse_answer("7") == 7
    assert parse_answer("7 or 8") is None
    print("Task checks passed for 320 unique prompts.")


if __name__ == "__main__":
    _check()

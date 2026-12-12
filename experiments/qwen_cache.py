"""Replay cached Qwen outputs offline. Run with Python 3.10+ and NumPy.

python -B -m experiments.qwen_cache > results/qwen_cache.json

At N=64 compare uniform sampling of top draws (D), uniform sampling of top
integer values (V), and the earliest maximum by sample_index. Each heuristic
assigns a deterministic score to a parsed integer, so a repeated-call
comparison is unavailable. Archived invalid responses are incorrect with
score 0. Every problem has a valid response scoring at least 5.
"""
import argparse
from collections import Counter
from contextlib import closing
import csv
import json
from pathlib import Path
import sqlite3
import sys

import numpy as np


def summarize(rows):
    """Pointwise paired 95% percentile intervals. Use the same resamples for all metrics."""
    indices = np.random.default_rng(0).integers(0, len(rows), size=(4000, len(rows)))
    out = {'n': len(rows)}
    for name in rows[0]:
        values = np.array([row[name] for row in rows], dtype=float)
        interval = np.percentile(values[indices].mean(axis=1), [2.5, 97.5])
        out[name] = [round(float(z) * 100, 5) for z in (values.mean(), *interval)]
    out['top_tie_count'] = sum(r['top_tie'] for r in rows)
    out['first_correct_count'] = sum(r['first'] for r in rows)
    return out


def measures(task, texts, values, fn):
    scores = [fn(task, text) for text in texts]
    assert all(score == (0 if val is None else fn(task, str(val)))
               for val, score in zip(values, scores))
    top_score = max(scores)
    winners = [val for val, score in zip(values, scores) if score == top_score]
    assert top_score >= 5 and None not in winners
    counts = Counter(winners)
    draw = counts[task.answer] / len(winners)
    value = float(task.answer in counts) / len(counts)
    first = winners[0] == task.answer
    assert first == (values[scores.index(top_score)] == task.answer)
    if len(counts) == 1:
        assert draw == value == first
    return dict(D=draw, V=value, first=first, top_tie=len(counts) > 1,
                D_minus_V=draw-value, first_minus_D=first-draw)


def run(repo):
    directory = repo.resolve()/'lm_studio_qwen_experiments'
    sys.path.insert(0, str(directory))
    from bon.tasks import make_tasks, parse_answer, plausibility_score, verifier_score
    saved = directory/'results/qwen'
    models = dict(modular_control=verifier_score, plausibility=plausibility_score)
    rows = {name: [] for name in models}
    correct_counts, invalid, unique = [], [], []
    uri = (saved/'samples.sqlite3').as_uri() + '?mode=ro&immutable=1'
    with closing(sqlite3.connect(uri, uri=True)) as db:
        config = json.loads(db.execute('SELECT settings FROM run_config').fetchone()[0])
        assert db.execute('SELECT COUNT(*) FROM samples').fetchone() == (240*64,)
        assert db.execute('SELECT COUNT(*) FROM tasks').fetchone() == (240,)
        tasks = make_tasks(240, config['seed'], profile=config['task_profile'])
        for task in sorted(tasks, key=lambda t: t.id):
            meta = db.execute('SELECT family, prompt, answer FROM tasks WHERE id=?',
                              (task.id,)).fetchone()
            assert meta == (task.family, task.prompt, task.answer)
            records = db.execute('SELECT sample_index, response FROM samples WHERE '
                                 'task_id=? ORDER BY sample_index', (task.id,)).fetchall()
            assert [idx for idx, _ in records] == list(range(64))
            texts = [text for _, text in records]
            values = [parse_answer(text) for text in texts]
            invalid.append(values.count(None))
            unique.append(len(set(values) - {None}))
            correct_counts.append(values.count(task.answer))
            for name, fn in models.items():
                rows[name].append(measures(task, texts, values, fn))

    ans = dict(generator=config['model'], N=64, tasks=len(tasks),
               all_correct=correct_counts.count(64), all_wrong=correct_counts.count(0),
               interval='[estimate, 2.5th, 97.5th percentiles] in percent or percentage points. '
                        'Resample problems jointly 4,000 times with seed 0. Exploratory.',
               scope='Fixed heuristic scores on four generated integer task families. '
                     'Changing heuristics is not a repeated-rating experiment.')
    for group in ['all', 'mixed']:
        idx = [i for i, c in enumerate(correct_counts) if group == 'all' or 0 < c < 64]
        result = dict(n=len(idx), invalid_draws=sum(invalid[i] for i in idx),
                      unique_parsed_values_across_pools=sum(unique[i] for i in idx))
        for name in models:
            result[name] = summarize([rows[name][i] for i in idx])
            if group == 'all':
                with (saved/name/'curve.csv').open() as f:
                    reference = next(r for r in csv.DictReader(f) if int(r['n']) == 64)
                assert result[name]['first_correct_count'] == round(240*float(reference['accuracy']))
                assert sum(c > 0 for c in correct_counts) == round(240*float(reference['oracle_accuracy']))
        ans[group] = result
    assert (ans['all_wrong'], ans['all_correct'], ans['mixed']['n']) == (162, 2, 76)
    return ans


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repo', type=Path, nargs='?', default=Path.cwd())
    print(json.dumps(run(parser.parse_args().repo), indent=2))

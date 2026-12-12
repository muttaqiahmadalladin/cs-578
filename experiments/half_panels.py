"""Partial sharing control on the 100 MATH pools with two Luna batches.

Run from the repository root: python -m experiments.half_panels
Prints JSON. Uses local files only. Requires Python 3.10+ and NumPy.

A panel is a saved five-round rating vector. For each distinct answer, flip
a separate fair coin to designate its primary panel. Share it across all
copies (shared) or assign ceil(count/2) copies to it and the others to the
other panel (split). A singleton is identical in both policies. Neither
policy scores every occurrence separately when a count exceeds two.
The split uses more panels. This is a matched marginal-score comparison,
conditional on the recorded batches, not a matched-cost estimate.
"""
from collections import defaultdict
from hashlib import sha1
from itertools import product
import json
from pathlib import Path

import numpy as np

from experiments.tie_audit import load


def alternatives(count, pair, split):
    """Two equiprobable outcomes (highest score, copies at that score)."""
    x, y = pair
    if x == y:
        return ((x, count), (x, count))
    if not split or count == 1:
        return ((x, count), (y, count))
    return ((max(x, y), (count+1)//2), (max(x, y), count//2))


def expected_draw(counts, scores, split):
    """Exact average over independent panel choices. The first value is correct."""
    states = [alternatives(c, s, split) for c, s in zip(counts, scores)]
    total = 0.
    for target, correct in states[0]:
        # Subprobability distribution of the number of wrong draws at target.
        # Discard assignments with a higher score, which guarantee failure.
        prob = {0: 1.}
        for options in states[1:]:
            nxt = defaultdict(float)
            for score, copies in options:
                if score <= target:
                    shift = copies if score == target else 0
                    for n, mass in prob.items():
                        nxt[n+shift] += .5*mass
            prob = nxt
            if not prob:
                break
        total += .5*sum(mass*correct/(correct+n) for n, mass in prob.items())
    return total


def brute_force(counts, scores, split):
    """Small-pool check with explicit draws and all panel-choice patterns."""
    result = []
    for choices in product((0, 1), repeat=len(counts)):
        draws = []
        for i, (c, s, a) in enumerate(zip(counts, scores, choices)):
            for j in range(c):
                panel = 1-a if split and j < c//2 else a
                draws.append((s[panel], i == 0))
        top = max(z for z, _ in draws)
        result.append(np.mean([y for z, y in draws if z == top]))
    return np.mean(result)


def self_test():
    # Exhaust heights, ties and singleton/even/odd counts for three values.
    for counts in product((1, 2, 3), repeat=3):
        for vec in product((0, 1), repeat=6):
            scores = list(zip(vec[::2], vec[1::2]))
            for split in (False, True):
                exact = expected_draw(counts, scores, split)
                assert abs(exact-brute_force(counts, scores, split)) < 1e-12
            if max(counts) == 1:
                assert expected_draw(counts, scores, False) == expected_draw(counts, scores, True)


def row(counts, panels):
    sums = [[sum(s) for s in pair] for pair in panels]
    passes = [[[s[j] for s in pair] for pair in panels] for j in range(5)]
    result = {}
    for name, split in [('shared', False), ('split', True)]:
        one = np.mean([expected_draw(counts, t, split) for t in passes])
        five = expected_draw(counts, sums, split)
        result[name+'_one'] = one
        result[name+'_five'] = five
        result[name+'_change'] = five-one
    for key in ('one', 'five', 'change'):
        result['shared_minus_split_'+key] = result['shared_'+key]-result['split_'+key]
    return result


def run():
    folder = Path('data/math/main_luna')
    source = json.loads((folder/'answers.json').read_text())
    ratings = [load(folder/f'votes_gpt-6-luna{suffix}.jsonl') for suffix in ('', '_batch2')]
    pids = sorted({p for p, k in ratings[1]})
    mixed = [p for p, a in source.items()
             if 0 < sum(v['count'] for v in a['candidates'] if v['correct']) < 64]
    assert len(mixed) == 417 and len(pids) == 100
    assert sorted(sorted(mixed, key=lambda s: sha1(s.encode()).hexdigest())[:100]) == pids
    rows = []
    single = double = invalid = 0
    for p in pids:
        items = sorted(source[p]['candidates'], key=lambda v: not v['correct'])
        assert sum(v['correct'] for v in items) == 1
        # Unparsed draws score -1, below all parsed values. On mixed full
        # pools there is at least one parsed correct value, so they cannot win.
        counts = [v['count'] for v in items]
        assert sum(counts)+source[p]['unparsed'] == 64
        panels = [[[s[p, v['key']][j] for j in range(5)] for s in ratings] for v in items]
        single += len(counts)
        double += len(counts)+sum(c > 1 for c in counts)
        invalid += source[p]['unparsed']
        rows.append(row(counts, panels))
    assert single == len(ratings[1]) == 1010
    idx = np.random.default_rng(0).integers(0, len(pids), (4000, len(pids)))
    result = dict(problems=len(rows), draws_per_problem=64, unparsed=invalid,
                  shared_panels_per_problem=single/len(rows),
                  split_panels_per_problem=double/len(rows),
                  notes=('Exploratory. Estimate, lower and upper 95% pointwise paired '
                         'percentile bounds in percent or percentage points. Bootstrap '
                         '4000 problem resamples, seed 0. Change means five minus one. '
                         'Interaction is shared change minus split change.'))
    for key in rows[0]:
        v = 100*np.array([r[key] for r in rows])
        result[key] = np.round([v.mean(), *np.percentile(v[idx].mean(1), [2.5, 97.5])], 6).tolist()
    return result


if __name__ == '__main__':
    self_test()
    print(json.dumps(run(), indent=2))

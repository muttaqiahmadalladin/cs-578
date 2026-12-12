"""Offline tie-policy audit for the CS 578 Best-of-N paper.

Run with Python 3.10+ and NumPy from the cs-578 repository root, or pass
the path of the repository as the first argument. Reads the saved MATH
candidate groups and scores, then reuses llm.tasks to grade arithmetic
and trivia locally. Does not run a MATH grader or call any model.

draw and distinct denote the two uniform tie rules. delta means five calls
minus the mean single-pass result. weight_delta = draw_delta - distinct_delta.
interaction means the endpoint delta minus the delta at eight candidates.
weighted scores a value by count times score. top_plurality chooses the
highest count within the top tier. Both break remaining ties uniformly over
distinct answers. Shuffled scores refer to the exchangeable permutation null.
No intervals in this script are adjusted for multiple comparisons.
All contrasts are in percentage points. The additional analyses are
exploratory. Intervals use the paper's paired problem bootstrap.
"""
from collections import Counter, defaultdict
from math import comb
from pathlib import Path
import json
import re
import sys

import numpy as np


def load(path):
    votes = defaultdict(dict)
    for line in path.read_text().splitlines():
        r = json.loads(line)
        if "error" in r:
            continue
        nums = re.findall(r"-?\d+", re.sub(r"(?<=\d)[,_ ](?=\d)", "", r["response"]))
        if nums:
            votes[r["pid"], r["key"]][int(r["id"].rsplit("_k", 1)[1])] = min(100, max(0, int(nums[-1])))
    return votes


GPT_JUDGES = ('gpt-6-luna', 'gpt-6.1-terra')
CLAUDE_JUDGES = ('claude-sonnet-5-5', 'claude-haiku-5-5')


def judge_models(folder):
    """The two GPT judges, then every Claude judge whose five ratings cover each candidate of the mixed pools."""
    pools = json.loads((folder / 'answers.json').read_text())
    need = [(pid, c['key']) for pid, pool in pools.items() for c in pool['candidates']
            if 0 < sum(c['count'] for c in pool['candidates'] if c['correct']) < 64]
    out = [m for m in GPT_JUDGES if (folder / f'votes_{m}.jsonl').exists()]
    for m in CLAUDE_JUDGES:
        if (folder / f'votes_{m}.jsonl').exists():
            v = load(folder / f'votes_{m}.jsonl')
            if all(len(v.get(k, ())) == 5 for k in need):
                out.append(m)
    return tuple(out)


def accuracy(counts, scores, n):
    """Return exact probabilities with ties uniform over draws or distinct values.

    Index zero is the sole correct answer class. To win, the sample must
    include that class and no higher-scored class. Lower-scored draws are
    unrestricted. Count subsets by size and number of distinct tied rivals.
    """
    m = sum(counts)
    c = counts[0]
    low = sum(v for v, s in zip(counts, scores) if s < scores[0])
    tied = [v for v, s in zip(counts[1:], scores[1:]) if s == scores[0]]
    t = c + sum(tied)
    if low + t < n:
        return 0., 0.
    if n == m:
        return c / t, 1 / (1 + len(tied))
    draw = (comb(low + t, n) - comb(low, n)) * (c / t) / comb(m, n)
    if not tied:
        return draw, draw
    # Map (selected copies so far, distinct tied rivals present) to subset count.
    dp = {(i, 0): comb(c, i) for i in range(1, min(c, n)+1)}
    for rival in tied:
        new = dict(dp)
        for (i, j), ways in dp.items():
            for b in range(1, min(n-i, rival)+1):
                k = (i+b, j+1)
                new[k] = new.get(k, 0) + ways * comb(rival, b)
        dp = new
    distinct = sum(w * comb(low, n-i) / (j+1) for (i, j), w in dp.items()) / comb(m, n)
    return draw, distinct


def shuffled_curve(counts):
    """Expected draw-weighted accuracy for a uniform random h-way top tie.

    Randomly assigning the complete five-score vectors to distinct answers
    preserves their joint distribution, tie sizes, and changes across passes.
    At each fixed h this makes every h-subset equally likely to be the top set.
    Compute exact expectations over these permutations without simulation.
    """
    c = counts[0]
    dp = {(1, c): 1}
    for count in counts[1:]:
        new = dict(dp)
        for (h, mass), ways in dp.items():
            k = (h+1, mass+count)
            new[k] = new.get(k, 0) + ways
        dp = new
    a = defaultdict(float)
    for (h, mass), ways in dp.items():
        a[h] += (ways / comb(len(counts), h)) * (c / mass)
    assert abs(a[1] - 1/len(counts)) < 1e-10
    assert abs(a[len(counts)] - c/sum(counts)) < 1e-10
    return a


def evaluate(counts, calls, unparsed=0):
    """The first five columns are passes. The sixth is the sum of all five."""
    assert len(counts) == len(calls) and all(len(v) == 5 for v in calls)
    s = np.array(calls, dtype=int)
    v = np.array(counts)
    total = s.sum(1)
    q = {}
    for n in (8, sum(counts) + unparsed):
        for k, cols in [(1, s.T), (5, [total])]:
            pairs = [accuracy(counts + [unparsed], col.tolist() + [-1], n) for col in cols]
            q[f'draw{k}_{n}'], q[f'distinct{k}_{n}'] = np.mean(pairs, axis=0)
        for rule in ('draw', 'distinct'):
            q[f'{rule}_delta_{n}'] = q[f'{rule}5_{n}'] - q[f'{rule}1_{n}']
        q[f'weight_delta_{n}'] = q[f'draw_delta_{n}'] - q[f'distinct_delta_{n}']
    m = sum(counts) + unparsed
    for rule in ('draw', 'distinct', 'weight'):
        q[rule + '_interaction'] = q[f'{rule}_delta_{m}'] - q[f'{rule}_delta_8']
    def top(col):
        return col == max(col)
    def best(col):
        w = top(col)
        return float(w[0]) / w.sum()
    h_curve = shuffled_curve(counts)
    q['shuffled1'] = np.mean([h_curve[top(col).sum()] for col in s.T])
    q['shuffled5'] = h_curve[top(total).sum()]
    q['shuffled_delta'] = q['shuffled5'] - q['shuffled1']
    q['delta_vs_shuffled'] = q[f'draw_delta_{m}'] - q['shuffled_delta']
    q['plurality'] = best(v)
    q['any_pass_tie'] = float(any(top(col).sum() > 1 for col in s.T))
    q['outside_fraction'] = np.mean([v[top(total) & ~top(col)].sum()/v[top(total)].sum() for col in s.T])
    # Average over all five choices of a single pass. Only break that pass's
    # top ties with the remaining scores, allowing no lower-tier entrants.
    within = []
    for col in s.T:
        w = top(col)
        w = w & (total == total[w].max())
        within.append(w[0] * v[0] / v[w].sum())
    q['only_refine'] = np.mean(within)
    q['refine_minus_one'] = q['only_refine'] - q[f'draw1_{m}']
    q['five_minus_refine'] = q[f'draw5_{m}'] - q['only_refine']
    for k, cols in [(1, s.T), (5, [total])]:
        q[f'tie{k}'] = np.mean([top(col).sum() > 1 for col in cols])
        q[f'top_plurality{k}'] = np.mean([best(v * top(col)) for col in cols])
        q[f'weighted{k}'] = np.mean([best(v * col) for col in cols])
        q[f'top_plurality{k}_vs_draw'] = q[f'top_plurality{k}'] - q[f'draw{k}_{m}']
        q[f'weighted{k}_vs_draw'] = q[f'weighted{k}'] - q[f'draw{k}_{m}']
        q[f'weighted{k}_vs_vote'] = q[f'weighted{k}'] - q['plurality']
        q[f'top_plurality{k}_vs_vote'] = q[f'top_plurality{k}'] - q['plurality']
        q[f'weight_benefit{k}'] = q[f'draw{k}_{m}'] - q[f'distinct{k}_{m}']
    return q


def report(rows, keys=None):
    rng = np.random.default_rng(0)
    samples = rng.integers(0, len(rows), (4000, len(rows)))
    print(f"{'Metric':28} {'Estimate':>8} {'Low':>8} {'High':>8}  (%, or points)")
    for key in keys or rows[0]:
        x = np.array([r[key] for r in rows]) * 100
        lo, hi = np.percentile(x[samples].mean(1), [2.5, 97.5])
        print(f'{key:28} {x.mean():8.2f} {lo:8.2f} {hi:8.2f}')


def cross_checks(root):
    """Repeat the contrast on the paper's other five-pass datasets.

    Use the repository's task definitions to reconstruct original question
    sets and answer keys. No provider or client code is invoked.
    """
    sys.path.insert(0, str(root.resolve()))
    from llm.tasks import Multiplication, Trivia

    for tag, task, m in [('full_mul', Multiplication(34), 64),
                         ('gpt_luna_mul', Multiplication(25, strata=(4, 5)), 128),
                         ('gpt_luna_trivia', Trivia(25), 64)]:
        f = root / 'data' / tag
        generations = defaultdict(dict)
        for line in (f / 'generations.jsonl').read_text().splitlines():
            r = json.loads(line)
            if 'error' not in r:
                generations[r['pid']][int(r['id'].rsplit('_r', 1)[1])] = r['response']
        judges = {'Luna': load(f / 'votes_gpt-6-luna.jsonl')}
        if tag == 'full_mul':
            judges['Gemini'] = load(f / 'verifications_votes.jsonl')
            jev = defaultdict(dict)
            for j, suffix in enumerate(['', '_v1', '_v2', '_v3', '_v4']):
                for line in (f / f'jev_scores_single{suffix}.jsonl').read_text().splitlines():
                    r = json.loads(line)
                    for key, score in r['scores'].items():
                        jev[r['pid'], key][j] = round(100 * float(score))
            judges['Jev'] = jev
        rows = {name: [] for name in judges}
        for p in sorted(task.problems(), key=lambda r: r['pid']):
            pid = p['pid']
            g = generations[pid]
            if not all(i in g for i in range(m)):
                continue
            pairs = task.grade([(p, g[i]) for i in range(m)])
            right = {key for key, correct in pairs if correct}
            assert len(right) <= 1
            counts = Counter(key for key, correct in pairs)
            bad = counts.pop(None, 0)
            keys = sorted(counts, key=lambda key: key not in right)
            if not all(all(j in v[pid, key] for j in range(5)) for key in keys for v in judges.values()):
                continue
            for name, v in judges.items():
                if not right:
                    # Every selection accuracy is zero. We report only accuracies
                    # and contrasts on these datasets, never their tie rates.
                    rows[name].append(defaultdict(float))
                else:
                    calls = [[v[pid, key][i] for i in range(5)] for key in keys]
                    rows[name].append(evaluate([counts[k] for k in keys], calls, bad))
        for name, data in rows.items():
            print(f'\n{tag}, {name}, {len(data)} pools, N={m}')
            assert len(data) == {'full_mul': 85, 'gpt_luna_mul': 50, 'gpt_luna_trivia': 100}[tag]
            report(data, (f'draw1_{m}', f'draw5_{m}', f'draw_delta_{m}', f'distinct_delta_{m}',
                          f'weight_delta_{m}', 'draw_interaction', 'distinct_interaction',
                          'weight_interaction', 'plurality', 'weighted5', 'weighted5_vs_draw',
                          'top_plurality1', 'top_plurality5', 'refine_minus_one', 'five_minus_refine',
                          'shuffled_delta', 'delta_vs_shuffled'))


def self_test():
    """Compare both exact estimators to brute force for small pools."""
    from itertools import combinations, product
    for counts in ([2, 3, 1], [1, 2, 2, 2], [3, 2, 1, 1]):
        ix = [j for j, c in enumerate(counts) for _ in range(c)]
        for s in product(range(3), repeat=len(counts)):
            for n in range(1, len(ix)+1):
                pairs = []
                for draw in combinations(ix, n):
                    high = max(s[j] for j in draw)
                    winners = [j for j in draw if s[j] == high]
                    pairs.append((winners.count(0)/len(winners), int(0 in winners)/len(set(winners))))
                assert np.allclose(accuracy(counts, list(s), n), np.mean(pairs, axis=0), atol=1e-12, rtol=0)
    for counts in product(range(1, 5), repeat=5):
        curve = shuffled_curve(counts)
        for h in range(1, 6):
            brute = np.mean([counts[0]/sum(counts[j] for j in pool) if 0 in pool else 0.
                             for pool in combinations(range(5), h)])
            assert abs(curve[h] - brute) < 1e-12
            if h > 1 and counts[0] == max(counts):
                assert curve[h] >= curve[h-1] - 1e-12
            if h > 1 and counts[0] == min(counts):
                assert curve[h] <= curve[h-1] + 1e-12
    print('Passed exact subset, permutation and tie-breaking checks.')


def main(root):
    folder = root / 'data/math/main_luna'
    pools = json.loads((folder / 'answers.json').read_text())
    models = judge_models(folder)
    scores = {m: load(folder / f'votes_{m}.jsonl') for m in models}
    rows = {m: [] for m in models}
    base = Counter()
    simple = []
    repeated = load(folder / 'votes_gpt-6-luna_batch2.jsonl')
    repeated_pids = {p for p, key in repeated}
    batch1, batch2 = [], []
    for pid, pool in sorted(pools.items()):
        candidates = sorted(pool['candidates'], key=lambda c: not c['correct'])
        assert sum(c['count'] for c in candidates) + pool['unparsed'] == 64
        assert sum(c['correct'] for c in candidates) <= 1
        num_good = sum(c['count'] for c in candidates if c['correct'])
        base[num_good] += 1
        if num_good in (0, 64):
            continue
        if not pool['unparsed'] and all(len(c['spellings']) == 1 for c in candidates):
            simple.append(len(rows[models[0]]))
        for model in models:
            calls = [[scores[model][pid, c['key']][i] for i in range(5)] for c in candidates]
            rows[model].append(evaluate([c['count'] for c in candidates], calls, pool['unparsed']))
        if pid in repeated_pids:
            batch1.append(rows[models[0]][-1])
            calls = [[repeated[pid, c['key']][i] for i in range(5)] for c in candidates]
            batch2.append(evaluate([c['count'] for c in candidates], calls, pool['unparsed']))
    assert len(batch1) == len(batch2) == 100
    assert (len(pools), base[0], base[64], len(simple)) == (900, 284, 199, 293)
    print(f'{len(pools)} pools, {base[0]} all wrong, {base[64]} all correct')
    for m, data in rows.items():
        print(f'\n{m}, {len(data)} mixed pools')
        report(data)
        print(f'\nSensitivity analysis, {len(simple)} mixed pools without merging or unparsed answers')
        report([data[i] for i in simple], ('draw_delta_64', 'distinct_delta_64', 'weight_delta_64', 'weight_interaction'))
        print('\nAll pools including constant outcomes')
        keys = ('draw1_64', 'draw5_64', 'draw_delta_64', 'plurality', 'weighted5', 'top_plurality1')
        extra = [{k: float(k != 'draw_delta_64') for k in keys}]*base[64] + [dict.fromkeys(keys, 0.)]*base[0]
        report(data + extra, keys)
    for i, batch in enumerate((batch1, batch2), 1):
        print(f'\nLuna, same 100 MATH problems, batch {i}')
        report(batch, ('draw_delta_64','distinct_delta_64','weight_delta_64','shuffled_delta',
                       'delta_vs_shuffled','draw_interaction','distinct_interaction','weight_interaction'))
    print('\nTerra minus Luna, paired by problem')
    report([{k: b[k]-a[k] for k in a} for a, b in zip(rows[models[0]], rows[models[1]])],
           ('draw_delta_64', 'distinct_delta_64', 'weight_delta_64', 'draw_interaction', 'distinct_interaction', 'weight_interaction'))


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    self_test()
    root = Path(sys.argv[1] if len(sys.argv) > 1 else '.')
    main(root)
    cross_checks(root)


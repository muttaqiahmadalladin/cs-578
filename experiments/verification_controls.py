"""Matched expected call budgets, transition accounting, and grouping sensitivity.

Run from the repository root with NumPy. Uses the saved ratings without new calls.
"""
from itertools import combinations
import json
from pathlib import Path

import numpy as np

from experiments.tie_audit import judge_models, load
from experiments.tied_budget import ci, folder


def measures(s, c):
    top = s == s.max()
    draw = float(c[0]/c[top].sum()) if top[0] else 0.
    value = float(top[0])/top.sum()
    state = 'below' if not top[0] else ('sole' if top.sum()==1 else 'tied')
    return draw, value, state


def pool_result(s, c):
    d = len(c)
    assert s.shape == (d,5)
    means = {}
    for k in range(1,6):
        for rounds in combinations(range(5), k):
            means[rounds] = measures(s[:, rounds].sum(axis=1), c)
    draw, value, final = means[tuple(range(5))]
    sums = s.sum(axis=1)
    stats = []
    for first in range(5):
        initial, v1, state = means[first,]
        top = s[:, first] == s[:, first].max()
        h = int(top.sum())
        extra = 4*h if h>1 else 0
        # Same cost in expectation conditional on this first pass. Keep all values eligible.
        q, r = divmod(extra, d)
        broad = 0.
        for j, probability in [(q, 1-r/d), (q+1, r/d)]:
            if not probability:
                continue
            scores = [row[0] for rounds,row in means.items() if first in rounds and len(rounds)==1+j]
            broad += probability * np.mean(scores)
        assert 0 <= q <= 4 and (q<4 or r==0)
        assert abs((1-r/d)*q*d + (r/d)*(q+1)*d - extra) < 1e-10
        refined = measures(np.where(top, sums, -1), c)[0]
        if h in (1, d):
            assert abs(broad-refined) < 1e-12
        record = dict(one=initial, five=draw, refine=refined, broad=broad, calls=d+extra,
                      broad_minus_refine=broad-refined, broad_minus_one=broad-initial,
                      full_minus_broad=draw-broad, delta=draw-initial, delta_v=value-v1,
                      delta_b=draw-value-initial+v1, tie=float(h>1), partial=float(1<h<d),
                      gain=max(draw-initial,0), loss=max(initial-draw,0))
        for start in ['sole','tied','below']:
            for end in ['sole','tied','below']:
                key = start+'_'+end
                match = float((state, final) == (start,end))
                record['mass_'+key] = match
                record['effect_'+key] = match*(draw-initial)
        stats.append(record)
    out = {k:float(np.mean([v[k] for v in stats])) for k in stats[0]}
    assert abs(sum(v for k,v in out.items() if k.startswith('effect_'))-out['delta']) < 1e-12
    assert abs(sum(v for k,v in out.items() if k.startswith('mass_'))-1) < 1e-12
    for k in range(1,6):
        out[f'fixed{k}'] = float(np.mean([e[0] for rounds,e in means.items() if len(rounds)==k]))
        out[f'calls{k}'] = k*d
        out[f'fixed{k}_minus_refine'] = out[f'fixed{k}']-out['refine']
    return out


def run(model, excluded):
    scores = load(folder/f'votes_{model}.jsonl')
    pools = json.loads((folder/'answers.json').read_text())
    rows = {}
    for pid, pool in sorted(pools.items()):
        groups = sorted(pool['candidates'],key=lambda c:not c['correct'])
        if not groups or not groups[0]['correct'] or groups[0]['count']==64:
            continue
        counts = np.array([c['count'] for c in groups])
        s = np.array([[scores[pid,c['key']][i] for i in range(5)] for c in groups])
        rows[pid] = pool_result(s, counts)
    assert len(rows)==417 and excluded <= rows.keys()
    def aggregate(pids, keys):
        return {k:ci([rows[pid][k] for pid in pids]) for k in keys}
    all_pools = aggregate(rows, next(iter(rows.values())).keys())
    same = [pid for pid in rows if pid not in excluded]
    common = aggregate(same, ['one','five','delta','delta_v','delta_b','broad_minus_refine'])
    base = sum(rows[p]['delta'] for p in same)
    bound = [(base+sign*len(excluded))/len(rows) for sign in [-1,1]]
    prior = json.loads(Path('results/tied_budget.json').read_text())[model]['overall']
    for k, old in [('one','draw1'),('five','draw5'),('refine','refine'),('calls','calls_refine')]:
        assert np.allclose(all_pools[k],prior[old],rtol=0,atol=1.1e-5)
    return dict(all=all_pools, identical_groups=len(same), common=common,
                worst_case_delta=[round(b,7) for b in bound])


if __name__=='__main__':
    audit = json.loads(Path('results/grouping_check.json').read_text())
    excluded = set(audit['changed']) | set(audit['unresolved'])
    result = {m:run(m, excluded) for m in judge_models(folder)}
    Path('results/verification_controls.json').write_text(json.dumps(result,indent=2)+'\n')
    for name,row in result.items():
        print(name, row['common'], row['worst_case_delta'])
        for key, est in row['all'].items():
            print(key, *[round(x*100,2) for x in est])

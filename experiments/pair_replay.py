"""Exploratory two-value replay, using the introduction's fixed 9:1 ratio.

In each mixed problem sample a parsed wrong draw. Compare its value with
the correct value using the same stored ratings. Average over wrong draws
exactly and resample questions, never individual pairs. The raw top-two
control chooses the strings before consulting labels or score availability.
"""
from collections import Counter
import json

import numpy as np
from experiments.cross_judges import DATA, gen, jev, pools, summary, available
from experiments.math_main import last_boxed
from experiments.tie_audit import load
from llm.tasks import Multiplication


def two(p, counts, right, votes):
    bad = sorted(set(counts)-{right})
    w = np.array([counts[b] for b in bad])
    fraction = counts[right]/(counts[right]+w)
    s = np.array([[votes[p,k][i] for i in range(5)] for k in [right]+bad])
    def values(z):
        diff = z[0]-z[1:]
        win,tie = (diff>0), (diff==0)
        return np.array([np.average(x,weights=w) for x in
                         [win+.5*tie,tie,win+.9*tie,win+fraction*tie]])
    delta = values(s.sum(1))-np.mean([values(col) for col in s.T], axis=0)
    assert abs(delta[2]-delta[0]-.4*delta[1])<1e-12
    return dict(zip(('ranking','tie','fixed_90','observed_pair_share'),delta))


def compare(pairs, judges):
    return {'problems':len(pairs),'pairs':sum(len(c)-1 for c,r in pairs.values()),
            **{m:summary([two(p,*pairs[p],scores) for p in sorted(pairs)])
               for m,scores in judges.items()}}


def math():
    f=DATA/'math/main_luna'
    judges={m:load(f/f'votes_{name}.jsonl') for m,name in
            [('Luna','gpt-6-luna'),('Terra','gpt-6.1-terra')]}
    archive=json.loads((f/'answers.json').read_text())
    draws=gen(f)
    pairs,top={},{}
    eligible=mixed=0
    for p,pool in sorted(archive.items()):
        groups=pool['candidates']
        count={t['key']:t['count'] for t in groups}
        right=[t['key'] for t in groups if t['correct']]
        if right and len(count)>1:
            assert len(right)==1
            pairs[p]=(count,right[0])
        raw=[last_boxed(draws[p][i]) for i in range(64)]
        if None in raw:
            continue
        strings=Counter(' '.join(x.split()) for x in raw)
        if len(strings)<2:
            continue
        eligible+=1
        keys=sorted(strings,key=lambda v:(-strings[v],v))[:2]
        good={s for t in groups if t['correct'] for s in t['spellings']}
        selected=good.intersection(keys)
        if len(selected)==1:
            mixed+=1
            if all(available(p,[(k,None) for k in keys],v,5) for v in judges.values()):
                top[p]=({k:strings[k] for k in keys},next(iter(selected)))
    assert (len(pairs),eligible,mixed,len(top))==(417,737,247,246)
    return {'grouped':compare(pairs,judges),'top_two_strings':compare(top,judges),
            'top_two_eligible':eligible,'top_two_opposite_labels':mixed}


def arithmetic():
    f=DATA/'full_mul'
    judges={'Gemini':load(f/'verifications_votes.jsonl'),'Luna':load(f/'votes_gpt-6-luna.jsonl'),
            'Jev':jev([[f/f'jev_scores_single{suffix}.jsonl']
                       for suffix in ('','_v1','_v2','_v3','_v4')])}
    pairs={}
    for p,g in pools(f,Multiplication(34),64).items():
        if not all(available(p,g,v,5) for v in judges.values()):
            continue
        right={k for k,c in g if c}
        count=Counter(k for k,c in g if k is not None)
        if right and len(count)>1:
            pairs[p]=(count,next(iter(right)))
    assert len(pairs)==66
    return compare(pairs,judges)


if __name__=='__main__':
    results={'note':'Five minus one, pp. Pointwise paired 95% intervals from 4000 whole-problem resamples. Fixed 90% is imposed on every pair. Neither pair construction estimates full-pool selection.',
             'math':math(),'multiplication':arithmetic()}
    (DATA.parent/'results/pair_replay.json').write_text(json.dumps(results,indent=2)+'\n')

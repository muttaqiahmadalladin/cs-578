"""Paired verification comparisons, stable first maximum and single-pass controls.

Run python -m experiments.cross_judges from the project root with NumPy.
Inputs are archived model responses. No calls to external services.
Each mean gives one vote per problem. The first maximum uses numeric draw
index, not response order, file order, or a list sorted by correctness.
"""
import json
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

from experiments.math_main import last_boxed
from experiments.tie_audit import load
from llm.tasks import Multiplication, Trivia

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'


def gen(folder):
    rows = defaultdict(dict)
    for line in (folder/'generations.jsonl').read_text().splitlines():
        r = json.loads(line)
        if 'error' not in r:
            rows[r['pid']][int(r['id'].rsplit('_r', 1)[1])] = r['response']
    return rows


def pools(folder, task, n):
    rows = gen(folder)
    out = {}
    for q in sorted(task.problems(), key=lambda q: q['pid']):
        p = q['pid']
        if all(i in rows[p] for i in range(n)):
            out[p] = task.grade([(q, rows[p][i]) for i in range(n)])
    return out


def jev(paths):
    votes = defaultdict(dict)
    for j, files in enumerate(paths):
        for path in files:
            for line in path.read_text().splitlines():
                r = json.loads(line)
                assert r['model'] == 'jev-1.14.0'
                for k, score in r['scores'].items():
                    assert abs(100*score-round(100*score)) < 1e-8
                    votes[r['pid'], k].setdefault(j, round(100*score))
    return votes


def available(p, pairs, votes, n):
    return all(set(range(n)) <= votes.get((p,k), {}).keys()
               for k in {k for k,_ in pairs if k is not None})


def metric(p, pairs, votes, n, curve=False):
    # Evaluate on draws directly. This also supports multiple correct values.
    indices, rev = np.unique([k if k is not None else '' for k,_ in pairs],
                             return_inverse=True)
    s = np.array([[votes[p,k][j] if k else -1 for j in range(n)] for k in indices])
    y = np.array([int(c) for _,c in pairs])
    def values(col):
        winners = np.flatnonzero(col[rev] == col.max())
        d = y[winners].mean()
        _, first = np.unique(rev[winners], return_index=True)
        v = y[winners[first]].mean()
        return np.array([d, v, d-v, y[winners[0]], len(first)>1], dtype=float)
    names = ['D','V','B','first','tie']
    base = np.mean([values(col) for col in s.T], axis=0)
    stats = dict(zip(names,base))
    if curve:
        for k in range(1,6):
            mid = np.mean([values(s[:,idx].sum(axis=1))
                           for idx in combinations(range(n),k)],axis=0)
            stats.update({f"k{k}_{nm}":v for nm,v in zip(names,mid)})
    if n==5:
        full = values(s.sum(axis=1))
        delta = full-base
        assert abs(delta[0]-delta[1]-delta[2])<1e-12
        stats.update({'delta_'+k:x for k,x in zip(names,delta)})
        stats.update({'five_'+k:x for k,x in zip(names,full)})
        stats['delta_first_minus_draw'] = delta[3]-delta[0]
    return stats


def summary(rows):
    n = len(rows)
    ix = np.random.default_rng(0).integers(0,n,(4000,n))
    out = {}
    for k in rows[0]:
        x = np.array([row[k] for row in rows]) * 100
        out[k] = np.round([x.mean(),*np.percentile(x[ix].mean(1),[2.5,97.5])],5).tolist()
    return out


def compare(a, judges, n, curve=False):
    ids = sorted(a)
    result = {'n':len(a),'mixed':sum(0<sum(y for k,y in g)<len(g) for g in a.values()),
              'single_draw_pct':round(100*np.mean([np.mean([y for k,y in g]) for g in a.values()]),5)}
    data = {}
    for model,ratings in judges.items():
        assert all(available(p,a[p],ratings,n) for p in ids)
        data[model] = [metric(p,a[p],ratings,n,curve) for p in ids]
        result[model] = summary(data[model])
    if n==5:
        for m,l in combinations(judges,2):
            result[m+'_minus_'+l] = summary([
                {k:r[k]-s[k] for k in r if k.startswith('delta_')}
                for r,s in zip(data[m],data[l])])
    return result


def gemini():
    f = DATA/'full_mul'
    a = pools(f,Multiplication(34),64)
    ratings = {'Gemini':load(f/'verifications_votes.jsonl'),
               'Luna':load(f/'votes_gpt-6-luna.jsonl'),
               'Jev':jev([[f/f'jev_scores_single{suffix}.jsonl']
                          for suffix in ('','_v1','_v2','_v3','_v4')])}
    shared = {p:g for p,g in a.items() if all(available(p,g,v,5) for v in ratings.values())}
    extra = {p:g for p,g in a.items() if p not in shared}
    assert len(a)==96 and len(shared)==85 and all(p.startswith('mul7_') for p in extra)
    rest = {k:v for k,v in ratings.items() if k!='Gemini'}
    return {'shared':compare(shared,ratings,5,curve=True),
            'all_complete_generations':compare(a,rest,5),
            'without_complete_Gemini_scores':compare(extra,rest,5)}


def single_pass():
    tables = {}
    for task,gen_task in [('mul',Multiplication(25,strata=(4,5))),('trivia',Trivia(25))]:
        votes = jev([[DATA/f'gpt_luna_{task}'/'jev_scores_single.jsonl',
                      DATA/'transfer'/f'jev_scores_{task}.jsonl']])
        for name in ['luna','terra','sol_low']:
            n = 128 if (task,name)==('mul','luna') else 64
            a = pools(DATA/f'gpt_{name}_{task}',gen_task,n)
            assert len(a)==(50 if task=='mul' else 100)
            tables[task+'_'+name] = dict(draws=n,**compare(a,{'Jev':votes},1))
    probe = defaultdict(list)
    votes = {}
    for r in json.loads((DATA/'math_probe'/'rows.json').read_text()):
        p,k = r['pid'],r['y']
        assert k and votes.setdefault((p,k),{0:r['score']})[0]==r['score']
        probe[p].append((k,r['correct']))
    assert set(json.loads((DATA/'math/pilot_pids.json').read_text())) <= probe.keys()
    assert len(probe)==200 and len(votes)==258 and all(len(g)==3 for g in probe.values())
    # Only D and V are used for the probe, which uses stored row order.
    result = compare(probe,{'Gemini':votes},1)
    del result['Gemini']['first']
    tables['gemini_math500_probe'] = dict(draws=3,**result)
    return tables


def math_order():
    f = DATA/'math'/'main_luna'
    g = gen(f)
    a = {}
    for p,pool in json.loads((f/'answers.json').read_text()).items():
        candidates = pool['candidates']
        if not 0<sum(t['count'] for t in candidates if t['correct'])<64:
            continue
        spell = {s:(t['key'],t['correct']) for t in candidates for s in t['spellings']}
        parsed = [last_boxed(g[p][i]) for i in range(64)]
        a[p] = [(None,False) if r is None else spell[' '.join(r.split())] for r in parsed]
        assert Counter(k for k,_ in a[p]) == Counter({t['key']:t['count'] for t in candidates})+Counter({None:pool['unparsed']})
    assert len(a)==417
    return compare(a,{'Luna':load(f/'votes_gpt-6-luna.jsonl'),
                      'Terra':load(f/'votes_gpt-6.1-terra.jsonl')},5)


if __name__=='__main__':
    out = dict(note='Exploratory. Each triple is [mean, lower, upper] in percent or percentage points. Joint resampling by problem with seed 0, 4000 percentile bootstrap draws, pointwise 95%. D, V, B, first and tie are one-pass means. Changes are five minus one. Single-pass checks have no budget change.',
               arithmetic=gemini(),single_pass=single_pass(),math=math_order())
    # Cross-check the two estimators against independent archived analyses.
    story = json.loads((ROOT/'results'/'story.json').read_text())
    for name in ['luna','terra','sol_low']:
        for task in ['mul','trivia']:
            tag = ('Multiplication' if task=='mul' else 'Trivia')+', GPT '+name.split('_')[0].title()+"'s answers"
            old = story[tag]['sets']['all']['judges']['Jev']['one call']['ties_over_distinct_minus_drawn']
            assert abs(out['single_pass'][task+'_'+name]['Jev']['B'][0]+100*old['mean']) < .006
    for study,expected in [(out['arithmetic']['shared'],{'Luna':-3.51,'Gemini':22.74,'Jev':.11}),
                           (out['math'],{'Luna':-3.49,'Terra':7.33})]:
        for m,delta in expected.items():
            assert abs(study[m]['delta_D'][0]-delta)<.006
    (ROOT/'results/cross_judges.json').write_text(json.dumps(out,indent=2)+'\n')
    for tag,block in out['arithmetic'].items():
        print(tag,block['n'],block['mixed'],block['single_draw_pct'])
        for m in ['Gemini','Luna','Jev','Gemini_minus_Luna']:
            if m in block:
                print(m,*(block[m][k] for k in ['delta_D','delta_V','delta_B','delta_first']))
    print('probe',out['single_pass']['gemini_math500_probe'])

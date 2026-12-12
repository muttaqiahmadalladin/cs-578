"""Additional offline experiments. Run from the repository root with python -m experiments.tied_budget.
Uses the same fixed five ratings per answer as the paper. No network or model calls.
"""
from pathlib import Path
from itertools import combinations
import hashlib
import json
import numpy as np
from experiments.tie_audit import accuracy, judge_models, load, shuffled_curve

folder = Path('data/math/main_luna')
def ci(x):
    x = np.asarray(x)
    b = np.random.default_rng(0).integers(0,len(x),size=(4000,len(x)))
    return [round(float(z),5) for z in (x.mean(),*np.percentile(x[b].mean(1),[2.5,97.5]))]

def row(a,pid,scores,support):
    candidates=sorted(a['candidates'],key=lambda c:not c['correct'])
    assert sum(c['correct'] for c in candidates)==1
    counts=[c['count'] for c in candidates]
    v=np.array(counts)
    s=np.array([[scores[pid,c['key']][i] for i in range(5)] for c in candidates])
    summed=s.sum(axis=1)
    curve=shuffled_curve(counts)
    d=len(counts)
    def top_acc(x):
        top=x==x.max()
        return float(top[0])/top.sum()
    out={'calls1':d, 'calls5':5*d, 'plurality':top_acc(v), 'level':a['level'], 'base':v[0]/64}
    obs=[]
    for single in s.T:
        top=single==single.max()
        win=top & (summed==summed[top].max())
        obs.append([d+(4*top.sum() if top.sum()>1 else 0),v[win][0]/v[win].sum() if win[0] else 0.,
                    top_acc(top*v),top_acc(single*v)])
    for name,x in zip(['calls_refine','refine','topvote1','weighted1'],np.mean(obs,axis=0)):
        out[name]=x
    out['weighted5']=top_acc(v*summed)
    out['topvote5']=top_acc(v*(summed==summed.max()))
    for k in range(1,6):
        z=[]
        for idx in combinations(range(5),k):
            col=s[:,idx].sum(axis=1)
            h=int((col==max(col)).sum())
            z.append([*accuracy(counts+[a['unparsed']],col.tolist()+[-1],64),
                      *accuracy(counts+[a['unparsed']],col.tolist()+[-1],8),curve[h],float(h>1),h])
        for name,x in zip(['draw','values','eight','eight_values','null','ties','size'],np.mean(z,axis=0)):
            out[name+str(k)]=x
    for mult in [1,5]:
        for n in [1,2,4,8,16,32,64]:
            out[f'curve{mult}_{n}']=np.mean([accuracy(counts+[a['unparsed']],col.tolist()+[-1],n)[0]
                                          for col in (s.T if mult==1 else [summed])])
    for grid in ('ten','support'):
        if grid=='ten':
            rounded=np.rint(summed/50)*10
        else:
            rounded=support[np.abs(summed[:,None]-support[None,:]*5).argmin(1)]
        out[grid]=accuracy(counts,rounded.tolist(),sum(counts))[0]
    for field in ('draw','values','null'):
        out[field+'_change']=out[field+'5']-out[field+'1']
    out['weight_change']=out['draw_change']-out['values_change']
    out['refine_vs5']=out['refine']-out['draw5']
    out['refine_vs1']=out['refine']-out['draw1']
    out['topvote1_vs5']=out['topvote1']-out['draw5']
    out['ten_vs5']=out['ten']-out['draw5']
    out['support_vs5']=out['support']-out['draw5']
    out['extra_spared']=out['calls5']-out['calls_refine']
    out['interaction']=out['draw_change']-out['eight5']+out['eight1']
    out['alignment']=out['draw_change']-out['null_change']
    out['count_group']=('most' if v[0]>=max(v) else 'least' if v[0]<=min(v) else 'middle')
    return out

def evaluate(model):
    votes=load(folder / f'votes_{model}.jsonl')
    a=json.loads((folder/'answers.json').read_text())
    pids=sorted(p for p in a if 0<sum(c['count'] for c in a[p]['candidates'] if c['correct'])<64)
    support=np.array(sorted({s for j in votes.values() for s in j.values()}))
    rows=[row(a[p],p,votes,support) for p in pids]
    assert len(rows)==417 and sum(x['calls5'] for x in rows)==17725
    fields=['draw_change','values_change','weight_change','interaction','null_change','alignment']
    def summarize(sub,keys):
        return dict(n=len(sub),**{k:ci([r[k] for r in sub]) for k in keys})
    out={'overall':summarize(rows,[k for k in rows[0] if k not in ('count_group','level')])}
    for name in ['least','middle','most']:
        out[name]=summarize([r for r in rows if r['count_group']==name], fields)
    for level in (3,4,5):
        out[str(level)]=summarize([r for r in rows if r['level']==level],fields)
    out['interior']=summarize([r for r in rows if .05<=r['base']<=.95],fields)
    # Exploratory split reuses the existing 100-problem repeatability subset as a calibration set.
    cal=set(sorted(pids,key=lambda p:hashlib.sha1(p.encode()).hexdigest())[:100])
    methods=['plurality','draw1','topvote1','weighted1','refine','draw5','topvote5','weighted5']
    for group in ['calibration','remaining']:
        sub=[r for p,r in zip(pids,rows) if (p in cal)==(group=='calibration')]
        out[group]=summarize(sub,methods)
        if group=='calibration':
            chosen=max(methods,key=lambda m:out[group][m][0])
            out['chosen']=chosen
        else:
            out['comparison']={m:ci([r[chosen]-r[m] for r in sub]) for m in methods}
    return out

if __name__=='__main__':
    res={j:evaluate(j) for j in judge_models(folder)}
    Path('results/tied_budget.json').write_text(json.dumps(res,indent=2,default=float)+'\n')


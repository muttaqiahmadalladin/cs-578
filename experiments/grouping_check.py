"""Would a single first-match clustering pass preserve the scored MATH pools?

Run with math-verify 0.9.0. Reuse the archived first-match decisions for
wrong/wrong pairs. This checks agreement, not the new partition after the
first discrepancy. It never assigns scores to an unobserved representative.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from importlib.metadata import version
import json
import logging
from pathlib import Path

from llm.math500_grader import last_boxed, parse_one, equivalent

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/math/main_luna'


class TimeoutFlag(logging.Handler):
    """Mark the current problem as unresolved if a new comparison times out."""
    hit = False

    def emit(self, record):
        if 'timeout' in record.getMessage().lower():
            self.hit = True


@lru_cache(None)
def parsed(string):
    try:
        return parse_one(string)
    except Exception:
        return []


def same(x, y):
    a, b = parsed(x), parsed(y)
    try:
        return bool(a) and bool(b) and (equivalent(a, b) or equivalent(b, a))
    except Exception:
        return False  # Same policy as llm/merge_math500.py.


def agrees(counts, pool):
    bykey = {key: c for c in pool['candidates'] for key in c['spellings']}
    assert dict(counts) == {k: c['spellings'][k] for k, c in bykey.items()}
    assert all(c['count'] == sum(c['spellings'].values()) for c in pool['candidates'])
    leaders = []
    for x, _ in counts.most_common():
        old = bykey[x]
        chosen = x
        for rep in leaders:
            # Until the first discrepancy, the wrong representatives are in
            # their original order. Every queried wrong/wrong comparison is
            # therefore known: false until the first archived match.
            if old['correct'] or bykey[rep]['correct']:
                equal = same(x, rep)
            else:
                equal = old['key'] == rep
            if equal:
                chosen = rep
                break
        if chosen != old['key']:
            return False
        if chosen == x:
            leaders.append(x)
    return True


def main():
    assert version('math-verify') == '0.9.0'
    data = json.loads((DATA/'answers.json').read_text())
    raw = (DATA/'generations.jsonl').read_text().splitlines()
    records = {r['id']: r for r in map(json.loads, raw) if 'error' not in r}
    assert len(records) == 57600
    counts = defaultdict(Counter)
    for _, r in sorted(records.items()):
        value = last_boxed(r['response'] or '')
        if value is not None:
            counts[r['pid']][' '.join(value.split())] += 1
    flag = TimeoutFlag()
    logging.getLogger().addHandler(flag)
    failed, timed_out = [], []
    total = 0
    for pid, pool in sorted(data.items()):
        assert sum(counts[pid].values()) + pool['unparsed'] == 64
        if 0 < sum(c['count'] for c in pool['candidates'] if c['correct']) < 64:
            total += 1
            flag.hit = False
            ok = agrees(counts[pid], pool)
            if flag.hit:
                timed_out.append(pid)
            elif not ok:
                failed.append(pid)
    assert total == 417
    result = dict(pools=total, identical=total-len(failed)-len(timed_out),
                  changed=failed, unresolved=timed_out)
    print(result)
    (ROOT/'results/grouping_check.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__ == '__main__':
    main()

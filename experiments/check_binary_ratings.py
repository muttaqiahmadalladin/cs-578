"""Exact binary-rating checks for the score-asymmetric extension.

Run from the repository root with python -m experiments.check_binary_ratings.
No data, model calls or dependencies outside the standard library.
"""
from fractions import Fraction as F
from math import comb
from collections import defaultdict


def convolve(dist, probabilities):
    nxt = defaultdict(F)
    for k, mass in dist.items():
        for offset, prob in zip((-1, 0, 1), probabilities):
            nxt[k+offset] += prob*mass
    assert sum(nxt.values()) == 1
    return nxt


def measures(dist):
    tie = dist[0]
    return sum(p for i,p in dist.items() if i>0) + tie/2, tie


def test_grid():
    half = F(1,2)
    count = 0
    for a in range(2,20):
        for b in range(1,a):
            p,q = F(a,20), F(b,20)
            u,v = p*(1-q), q*(1-p)
            w = 1-u-v
            assert w*w >= 4*u*v and u-v == p-q
            dist = {0:F(1)}
            prev = None
            for k in range(13):
                newer = convolve(dist,(v,w,u))
                rank, tau = measures(dist)
                after, tau_next = measures(newer)
                rho = tau_next/tau
                assert 0 < rho < 1 and (prev is None or prev < rho)
                assert after-rank == (p-q)*tau/2
                assert u*newer[-1] == v*newer[1]
                # Independently sum the probability of equal binomial totals.
                assert tau == sum(comb(k,j)**2 * (p*q)**j * ((1-p)*(1-q))**(k-j)
                                  for j in range(k+1))
                if a+b==20:
                    assert rho == F(2*(2*k+1),k+1)*p*(1-p)
                if k:
                    for r in [F(1,10), F(1,2), F(3,5), F(4,5), F(9,10)]:
                        d1 = rank+(r-half)*tau
                        d2 = after+(r-half)*tau_next
                        assert d2-d1 == tau*((p-q)/2-(r-half)*(1-rho))
                        assert (d2<d1) == (r>half+(p-q)/(2*(1-rho)))
                        count+=1
                dist,prev = newer,rho
    return count


def check_dependence():
    # (1,0) and (0,1) occur with probabilities .54 and .44,
    # and (0,0) and (1,1) each with probability .01.
    dist = {0:F(1)}
    rank,draw=[],[]
    for k in range(5):
        dist = convolve(dist,(F(44,100),F(2,100),F(54,100)))
        value, tie = measures(dist)
        rank.append(value)
        draw.append(value+F(2,5)*tie)
    assert all(x<y for x,y in zip(rank,rank[1:]))
    assert draw[0]<draw[1]>draw[2]<draw[3]>draw[4]
    return [float(v) for v in rank], [float(v) for v in draw]


if __name__ == "__main__":
    n=test_grid()
    assert n==10260
    print(n,'exact score/share/budget comparisons passed')
    print('Dependent-score example, value and draw',check_dependence())

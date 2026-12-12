"""Exhaustive small-case checks of the top-set theorem and binary-score threshold."""
from fractions import Fraction as F
from itertools import combinations, product
from math import comb


def check_deletion(counts, y):
    d = len(counts)
    mass = sum(counts)
    rate = F(sum(c*t for c, t in zip(counts, y)), mass)
    mean_after = sum((mass*rate-c*t)/(mass-c) for c,t in zip(counts,y))/d
    terms = [F(a*b*(a-b)*(ya-yb), (mass-a)*(mass-b))
             for (a,ya),(b,yb) in combinations(zip(counts,y), 2)]
    assert rate-mean_after == sum(terms)/(d*mass)
    if min(terms) >= 0:
        assert rate >= mean_after
    if max(terms) <= 0:
        assert rate <= mean_after


def score(k, p, r):
    # Convolve the two independent score distributions directly.
    def prob(i, q):
        return comb(k,i)*q**i*(1-q)**(k-i)
    return sum(prob(i,p)*prob(j,1-p)*(r if i == j else int(i>j))
               for i,j in product(range(k+1), repeat=2))


if __name__ == '__main__':
    for d in range(2,6):
        for counts in product(range(1,4),repeat=d):
            for y in product(range(2),repeat=d):
                check_deletion(counts,y)
    half = F(1,2)
    for p,r,k in product([F(11,20),F(3,5),F(3,4)], [F(1,10),half,F(9,10)], range(1,9)):
        tie = comb(2*k,k)*(p*(1-p))**k
        ratio = F(2*(2*k+1),k+1)*p*(1-p)
        assert score(k+1,p,r)-score(k,p,r) == tie*((p-half)-(r-half)*(1-ratio))
    print("All exact checks passed.")
    for k in [1,5]:
        print(k, *(float(score(k,F(11,20),r)) for r in [half,F(9,10)]))

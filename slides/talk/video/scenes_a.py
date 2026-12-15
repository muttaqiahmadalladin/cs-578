"""Slides 1 to 12."""
from lib import *
ANS = ["408", "408", "398", "408", "408", "418", "408", "408", "398", "408"]
NINE = [INK] * 9 + [GOLD]

class S01(Slide):
    N, PAPER = 1, "#111111"
    def construct(s):
        W, CR = "#FFFFFF", "#F4F0E6"
        s.begin(); s.at(0, 0, .3); u = line(.889, 4.985, 6.1, 4.985, SAND, 2); s.draw(u, t=1.6)
        s.at(0, 1, .2); u2 = line(.889, 3.1, 5.25, 3.1, SAND, 4); s.draw(u2, t=.9)
        s.at(1, 0); q = tx("One question", 7.9, .95, 16, SAND, at="c"); s.pop(q)
        s.at(1, 1); ps = papers(5.75, 1.35, [CR] * 5, "", .4, .54, .08); s.pop(*ps, lag=.3, t=1.2, shift=.2 * DOWN)
        s.mid(.42); a = arrow(8.2, 1.62, 8.62, 1.62, SAND); j = box(8.72, 1.25, 1.4, .74, SAND); jt = tx("Judge", 9.42, 1.62, 18, W, weight=BOLD, at="c"); s.draw(a, j, jt)
        s.mid(.78); a2 = arrow(9.42, 2.05, 9.42, 2.5, SAND); best = paper(9.22, 2.58, "", GOLD, .4, .54); s.draw(a2, t=.3); s.pop(best, t=.4)
        s.at(1, 2, .35); m = VGroup(*[tx(str(i), 8.82 + .3 * i - .3, 1.02, 16, SAND, weight=BOLD, at="c") for i in range(1, 6)]); s.out(q, t=.2); s.pop(*m, lag=.5, t=1.6)
        s.at(1, 3); qm = tx("Always better?", 5.75, 2.85, 26, W, slant=ITALIC); s.pop(qm)
        s.at(2, 0); no = tx("No.", 5.75, 2.85, 34, SAND, slant=ITALIC); s.p(FadeOut(qm), FadeIn(no), t=.5)
        s.at(2, 1, .25); s.out(ps, a, j, jt, a2, best, m, no)
        l, r = paper(6.5, 1.1, "90", CR, 1.0, 1.3, 30), paper(8.7, 1.1, "90", GOLD, 1.0, 1.3, 30); s.mid(.5); s.pop(l, t=.4); s.pop(r, t=.4)
        eq = tx("=", 8.1, 1.75, 44, SAND, at="c"); s.pop(eq, t=.4); lab = tx("two answers, the same score", 8.1, 2.8, 18, W, at="c"); s.pop(lab)
        s.at(3, 0); s.out(l, r, eq, lab)
        cl = VGroup(*[student(6.0 + .62 * (i % 5), 1.75 + .85 * (i // 5), .5, CR) for i in range(10)]); te = student(9.6, 1.6, .85, GOLD); s.pop(*cl, te, lag=.15, t=1.8)
        c1, c2 = tx("ten students", 7.24, 3.4, 16, W, at="c"), tx("one teacher", 9.6, 3.4, 16, W, at="c"); s.pop(c1, c2)

class S02(Slide):
    N = 2
    def construct(s):
        A, J, B = s.hide(.8, 1.95, 6.1, 1.65), s.hide(6.9, 1.95, 3.28, 1.75), s.hide(10.18, 1.95, 3.15, 1.2)
        D = [s.hide(.8, 4.18 + .66 * i, 12.2, .58) for i in range(3)]
        s.begin(); s.at(0, 1)
        st = VGroup(*[student(1.139 + .6 * i, 5.2, .5) for i in range(10)]); s.pop(*st, lag=.15, t=1.5)
        te = student(12.1, 5.15, .85, GOLD); s.pop(te)
        s.at(1, 0); bd = box(8.6, 4.0, 2.9, .8, INK, INK); q = tx("17 × 24 = ?", 10.05, 4.4, 24, "#FFFFFF", at="c"); s.p(FadeIn(bd), t=.3); s.p(Write(q), t=1.3)
        s.at(1, 1); ps = papers(.889, 2.2, [INK] * 10, ANS, size=12)
        src = VGroup(*[ps[i].copy().scale(.5).move_to(P(1.139 + .6 * i, 4.8)) for i in range(10)]); s.p(LaggedStart(*[ReplacementTransform(a, b) for a, b in zip(src, ps)], lag_ratio=.12), t=2.4)
        s.at(1, 2, .2); sc = {"408": "91", "398": "40", "418": "25"}; ss = VGroup(*[tx(sc[a], 1.139 + .6 * i, 3.1, 14, PEN, HAND, BOLD, at="c") for i, a in enumerate(ANS)]); s.pop(*ss, lag=.08, t=1.3)
        s.at(1, 3); best = ps[0].copy(); g = paper(11.139, 2.13, "408", GOLD, .62, .8, 15); s.p(Indicate(ps[0], color=GOLD, scale_factor=1.25), t=.6); s.p(Transform(best, g), t=1.0)
        pr = pen("to the principal", 11.45, 3.2, 15, at="c"); s.pop(pr)
        s.at(2, 0); s.out(bd, q, ss, te, best, pr)
        mb = box(2.2, 5.62, 3.3, .75, GOLD, "#FFFFFF"); mt = tx("one AI model, asked 10 times", 3.85, 6.0, 14, INK, weight=BOLD, at="c"); s.p(ReplacementTransform(st, mb), FadeIn(mt), t=1.0)
        s.at(2, 1); s.show(A, t=.3); s.mid(.45); s.show(D[0])
        s.at(2, 2, .2); rs = VGroup(*[ring(.889 + .6 * i - .06, 2.12, .62, .82) for i in (0, 1, 3)]); s.draw(*rs, lag=.4, t=1.3)
        s.at(3, 0); s.out(rs, mb, mt); s.show(J); s.at(3, 1); s.show(D[1]); s.at(3, 2, .3); u = line(9.55, 5.3, 10.6, 5.3); s.draw(u)
        s.at(4, 0); s.out(u, t=.3); s.show(D[2]); s.at(4, 1); n = pen("N = 10", 4.0, 3.2, 20); s.pop(n)
        s.at(4, 2, .3); r2 = ring(7.65, 1.95, 2.6, 1.1); s.draw(r2); s.mid(.7); s.out(r2, t=.2); s.show(B, t=.4); r3 = ring(10.98, 2.0, .95, 1.05, GOLD); s.draw(r3)

class S03(Slide):
    N = 3
    def construct(s):
        H = s.hide(.8, 1.93, 8, .37); C = [s.hide(.889 + 1.35 * i - .2, 2.5, 1.35, 1.55) for i in range(3)]
        A, D, M, Q = s.hide(4.75, 2.5, 2.75, 1.55), s.hide(7.6, 2.45, 5.6, .9), s.hide(7.6, 3.36, 5.6, .45), s.hide(.8, 4.6, 12.2, .95)
        s.begin(); s.at(0, 0, .6); y = pen("often", 7.25, .97, 22); s.pop(y)
        s.at(1, 0); s.out(y, t=.2); p = paper(2.0, 2.4, "398", INK, 1.2, 1.55, 32); lab = tx("a wrong answer: 17 × 24 is 408", 2.6, 4.3, 16, GREY, at="c"); s.pop(p); s.pop(lab)
        s.mid(.35); a = arrow(3.5, 3.15, 4.6, 3.15); sc = tx("95", 5.3, 3.15, 54, GOLD, slant=ITALIC, at="c"); s.draw(a, t=.4); s.pop(sc); x = cross(6.15, 3.15, .4); s.draw(x, t=.4)
        s.at(1, 1); s.out(sc, x, a); s.at(1, 2, .1)
        a1, a2 = arrow(3.5, 2.95, 4.7, 2.6), arrow(3.5, 3.4, 4.7, 3.8); n1, n2 = tx("90", 5.4, 2.55, 48, GOLD, slant=ITALIC, at="c"), tx("70", 5.4, 3.85, 48, GOLD, slant=ITALIC, at="c")
        s.draw(a1, t=.4); s.pop(n1, t=.4); s.mid(.6); s.draw(a2, t=.4); s.pop(n2, t=.4); z = pen("same paper, same judge", 6.2, 3.2, 18); s.pop(z)
        s.at(2, 0); s.out(p, lab, a1, a2, n1, n2, z); s.at(2, 1); s.show(H, t=.4)
        lo = VGroup(*[arrow(1.389 + 1.35 * i, 2.75, 1.389 + 1.35 * i, 3.3) for i in range(3)]); s.draw(*lo, lag=.6, t=1.6)
        s.at(2, 2); s.show(D); s.at(2, 3, .18); s.out(lo, t=.2)
        for i, f in enumerate((.3, .42, .54)): s.mid(f); s.show(C[i], t=.3)
        s.mid(.75); s.show(A); s.at(2, 4); s.show(M); u = line(7.85, 3.78, 11.6, 3.78); s.draw(u)
        s.at(3, 0); s.out(u, t=.2); g = pen("5 calls  >  1 call ?", 9.6, 5.95, 22, at="c"); s.pop(g); s.at(3, 1); s.show(Q); s.at(3, 2, .35); u = line(6.95, 5.38, 11.2, 5.38); s.draw(u, t=1.2)
        s.at(4, 0); no = pen("not always", 9.6, 5.95, 24, BAD, at="c"); s.p(FadeOut(g), FadeIn(no), t=.5)
        s.at(4, 1); t2 = VGroup(paper(1.1, 5.7, "90", INK, .6, .78, 16), paper(1.95, 5.7, "90", GOLD, .6, .78, 16)); s.pop(*t2, lag=.4, t=.8); w = pen("a tie", 2.85, 6.1, 20); s.pop(w)

def rowx(i): return .889 + .76 * i + (.4 if i == 9 else 0)
class S04(Slide):
    N = 4
    def construct(s):
        L, R = s.hide(.8, 1.93, 12.2, .45), s.hide(.8, 2.5, 8.3, 1.0); L1, L2 = s.hide(.8, 3.48, 6.6, .45), s.hide(7.9, 3.48, 4.5, .45); H1, H2 = s.hide(.8, 4.28, 6.8, .46), s.hide(.8, 4.75, 6.9, 1.1)
        s.begin(); s.at(0, 0); a, b = paper(3.6, 2.6, "408", INK, 1.1, 1.42, 28), paper(6.2, 2.6, "398", GOLD, 1.1, 1.42, 28); s.pop(a, b, lag=.4, t=.9)
        s.mid(.6); e1, e2 = tx("90", 4.15, 4.6, 44, INK, slant=ITALIC, at="c"), tx("90", 6.75, 4.6, 44, GOLD, slant=ITALIC, at="c"); s.pop(e1, e2)
        s.at(0, 1); w = pen("tie", 5.45, 4.6, 26, at="c"); s.pop(w); r = ring(3.4, 4.1, 4.1, 1.0); s.draw(r)
        s.at(1, 0); s.out(a, b, e1, e2, w, r); s.at(1, 1)
        M = VGroup(*[paper(rowx(i), 2.6, "408" if i < 9 else "398", INK if i < 9 else GOLD, .62, .8, 14) for i in range(10)]); s.pop(*M[:9], lag=.2, t=2.0, shift=.2 * DOWN); s.show(L1)
        s.at(1, 2); s.pop(M[9], shift=.2 * DOWN); s.show(L2)
        s.at(2, 0); j = box(4.9, 5.2, 1.9, .75, GOLD, "#FFFFFF"); jt = tx("Judge", 5.85, 5.57, 20, weight=BOLD, at="c"); s.draw(j, jt)
        s.at(2, 1, .2); c1 = CurvedArrow(P(3.6, 4.0), P(4.85, 5.4), angle=.5, color=PEN, stroke_width=5, tip_length=.2); c2 = CurvedArrow(P(8.44, 4.0), P(6.85, 5.4), angle=-.5, color=PEN, stroke_width=5, tip_length=.2)
        s.draw(c1, t=.7); s.draw(c2, t=.7); s.mid(.65); u = line(.889, 2.5, 7.59, 2.5); s.draw(u)
        s.at(2, 2); k = pen("2 answers to grade", 5.85, 6.25, 18, at="c"); s.pop(k)
        s.at(3, 0); n1, n2 = pen("90", 3.6, 5.1, 26, at="c"), pen("90", 8.2, 5.1, 26, at="c"); s.show(L); s.pop(n1, n2)
        s.at(3, 1); r = ring(.75, 2.4, 8.2, 1.2); s.draw(r, t=.8); s.at(3, 2); s.remove(R); s.p(FadeOut(M), FadeOut(u), t=.6)
        s.at(4, 0); s.out(c1, c2, j, jt, n1, n2, k, r, t=.4); s.show(H1, t=.4)
        ht = hat(9.6, 5.0, 2.4, 1.45); s.pop(ht, t=.4); s.mid(.5); cp = [paper(rowx(i), 2.6, "90", INK if i < 9 else GOLD, .62, .8, 15) for i in range(10)]; s.add(*cp)
        s.p(LaggedStart(*[c.animate.scale(.35).move_to(P(10.8, 5.12)) for c in cp], lag_ratio=.12), t=2.2); s.remove(*cp)
        s.at(4, 1, .2); d = paper(10.5, 5.0, "90", INK, .62, .8, 15).scale(.35); s.bring_to_back(d); s.p(d.animate.scale(1 / .35).move_to(P(10.8, 4.35)), t=.9)
        s.at(5, 0); q = pen("right?", 11.4, 4.35, 20); s.pop(q); s.at(5, 1); T = VGroup(*[tick(rowx(i) + .31, 2.42) for i in range(9)], cross(rowx(9) + .31, 2.42)); s.draw(*T, lag=.5, t=1.7)
        s.at(5, 2); s.show(H2); u = line(.889, 5.8, 6.8, 5.8, GOOD); s.draw(u); s.p(FadeOut(q), FadeIn(tick(11.5, 4.35, .35)), t=.4)

class S05(Slide):
    N = 5
    def construct(s):
        L, R, Q = s.hide(.8, 1.9, 5.82, 2.95), s.hide(6.7, 1.9, 5.95, 2.95), s.hide(.8, 5.0, 12.2, .72)
        Li, Ri = s.hide(1.1, 3.36, 5.2, 1.28, "#FFFFFF"), s.hide(7.0, 3.36, 5.2, 1.28, "#FFFFFF"); s.remove(Li, Ri)
        s.begin(); ht = hat(9.9, 5.1, 2.2, 1.3); s.pop(ht, t=.4); cp = papers(3.6, 2.6, NINE, "90", .5, .66, .1); s.pop(*cp, lag=.08, t=.9)
        s.at(0, 1); s.p(LaggedStart(*[c.animate.scale(.35).move_to(P(11.0, 5.2)) for c in cp], lag_ratio=.1), t=1.6); s.remove(*cp); n = pen("10 tickets in the hat", 9.6, 5.75, 18, at="r"); s.pop(n)
        s.at(1, 0); s.out(n); s.at(1, 1); s.add(Li); s.bring_to_back(Li); s.show(L)
        s.at(1, 2); sl = VGroup(paper(1.139, 2.58, "90", INK), paper(1.779, 2.58, "90", GOLD)); s.add(sl); s.p(*[c.animate.scale(.5).move_to(P(11.0, 5.2)) for c in sl], t=.9); s.remove(*sl, sl); n = pen("2 slips in the hat", 9.6, 5.75, 18, at="r"); s.pop(n, t=.4)
        s.at(1, 3, .1); d = paper(10.75, 4.95, "90", GOLD).scale(.4); s.add(d); s.bring_to_front(ht); s.p(d.animate.scale(2.5).move_to(P(11.0, 4.45)), t=.5); s.mid(.4); s.show(Li); r = ring(1.0, 3.35, 3.65, .55); s.draw(r)
        s.at(2, 0); s.out(n, d, ht, r); s.add(Ri); s.bring_to_back(Ri); s.show(R)
        s.at(2, 1, .3); s.show(Ri); r1 = ring(6.9, 3.35, 3.65, .55, GOOD); s.draw(r1); s.at(2, 2, .3); r2 = ring(1.0, 3.35, 3.65, .55, BAD); s.draw(r2)
        s.at(2, 3, .25); nn = VGroup(*[pen(str(i + 1), 7.249 + .48 * i, 5.35, 18, at="c") for i in range(9)]); ar = VGroup(*[box(6.985 + .48 * i, 2.55, .46, .72, PEN, None, 4, .03) for i in range(9)])
        s.p(LaggedStart(*[AnimationGroup(Create(a), FadeIn(b)) for a, b in zip(ar, nn)], lag_ratio=.35), t=3.0); k = pen("nine tickets for the right answer", 9.2, 5.85, 17, at="c"); s.pop(k)
        s.at(3, 0); s.out(nn, ar, k, r1, r2); s.at(3, 1, .1); s.show(Q)
        s.at(3, 2); b1 = box(1.15, 5.95, 5.4, .24, INK, INK, 0, .02); b2 = box(1.15, 6.3, .6, .24, GOLD, GOLD, 0, .02)
        t1, t2 = tx("9 papers", 6.7, 6.07, 15, weight=BOLD), tx("1 paper", 1.9, 6.42, 15, GOLD, weight=BOLD); s.p(GrowFromEdge(b1, LEFT), GrowFromEdge(b2, LEFT), t=1.0); s.pop(t1, t2, t=.4)
        s.at(3, 3); v = pen("a hidden vote", 9.6, 6.2, 22, at="c"); s.pop(v); s.at(4, 1); u = line(8.2, 6.5, 11.0, 6.5); s.draw(u)

class S06(Slide):
    N = 6
    def construct(s):
        L, R, Q = s.hide(.8, 1.9, 5.82, 3.0), s.hide(6.7, 1.9, 5.95, 3.0), s.hide(.8, 5.05, 12.2, .85)
        s.begin(); s.at(0, 1); a, b = paper(4.6, 2.5, "90", INK, 1.0, 1.3, 28), paper(6.9, 2.5, "90", GOLD, 1.0, 1.3, 28); eq = tx("=", 6.25, 3.15, 36, at="c"); s.pop(a, b, eq, t=.5)
        s.mid(.55); x = line(5.9, 3.6, 6.6, 2.7, BAD, 7); s.draw(x, t=.4)
        s.at(1, 0); s.out(a, b, eq, x); s.show(L); s.at(1, 1); r = ring(1.0, 2.48, 5.1, .88); s.draw(r)
        s.at(1, 2); s.out(r, t=.3); A, B = paper(8.0, 2.3, "90", INK, 1.0, 1.3, 28), paper(10.2, 2.3, "90", GOLD, 1.0, 1.3, 28); s.pop(A, B); g = pen("grade both again, and average", 9.6, 4.1, 17, at="c"); s.pop(g)
        s.at(1, 4, .25); A2, B2 = paper(8.0, 2.3, "88", INK, 1.0, 1.3, 28), paper(10.2, 2.3, "91", GOLD, 1.0, 1.3, 28); s.p(FadeOut(A), FadeIn(A2), t=.4); s.mid(.7); s.p(FadeOut(B), FadeIn(B2), t=.4)
        s.at(1, 5); m = pen("made-up numbers", 9.6, 4.55, 15, GREY, at="c"); s.pop(m)
        s.at(2, 0); Ri = s.hide(7.0, 3.36, 5.35, 1.35, "#FFFFFF"); s.bring_to_front(R, A2, B2, g, m); s.p(*[FadeOut(q) for q in (A2, B2, g, m, R)], t=.6)
        s.at(2, 1); r = ring(7.6, 2.46, .68, .9, GOLD); s.draw(r); s.at(2, 2, .25); st = line(1.1, 2.92, 5.45, 2.92, BAD, 6); s.draw(st, t=.9); w = pen("nine papers, no say", 3.5, 5.25, 17, BAD, at="c"); s.pop(w)
        s.at(3, 0); s.out(w, r, st); s.at(3, 1, .45); V = VGroup(*[tick(7.6 + .6 * i, 5.4, .32) for i in range(4)], cross(10.0, 5.4, .3)); s.draw(*V, lag=.6, t=1.8); vt = pen("right 4 times in 5", 8.8, 5.95, 16, at="c"); s.pop(vt)
        s.at(3, 3); s.show(Ri); sl = scale_line(1.2, 6.25, 5.2, 50, 100, 10); s.pop(sl, t=.4)
        d8 = dot(sl.X(80), 6.25, .09, BAD); l8 = pen("judge 80%", sl.X(80), 5.93, 14, BAD, at="c"); s.pop(d8, l8)
        s.at(3, 4, .3); d9 = dot(sl.X(90), 6.25, .09, GOOD); l9 = pen("hat 90%", sl.X(90) + .25, 5.6, 14, GOOD, at="c"); s.pop(d9, l9); rr = ring(1.0, 3.35, 3.7, .55, GOOD); s.draw(rr)
        s.at(4, 0, .5); s.out(V, vt, rr, t=.3); ca = arrow(sl.X(90) - .1, 6.12, sl.X(80) + .12, 6.12, BAD, 5, .16); s.draw(ca)
        s.at(4, 1); s.p(FadeOut(l8), FadeOut(l9), FadeOut(ca), t=.25); s.show(Q); z = line(sl.X(90), 6.25, sl.X(100), 6.25, GOOD, 12); s.mid(.6); s.draw(z); zt = pen("the judge must be here", sl.X(100) + .35, 6.25, 16, GOOD); s.pop(zt)

class S07(Slide):
    N = 7
    def construct(s):
        L = s.hide(.8, 1.93, 12.2, .45); G = [s.hide(.8, 2.48, 3.85, 1.2), s.hide(4.65, 2.48, 1.6, 1.2), s.hide(6.25, 2.48, 2.9, 1.2)]
        C = [s.hide(.8, 3.72, 3.05, 1.72), s.hide(3.85, 3.72, 4.28, 1.72), VGroup(s.hide(8.13, 3.72, 4.6, 1.72), s.hide(7.78, 3.72, .4, 1.1))]; B = s.hide(.8, 5.55, 12.2, .68)
        s.begin(); z = papers(3.4, 2.9, [INK] * 6 + [GOLD] * 2 + [SAND] * 2, "90", .5, .66, .1); s.pop(*z, lag=.06, t=.8); s.at(0, 1); r = line(.889, 1.85, 5.35, 1.85); rp = ring(3.2, 2.7, 3.95, 1.08, GOOD); rt = pen("popular, and right", 5.15, 4.1, 20, GOOD, at="c"); s.draw(r, rp); s.pop(rt); s.at(0, 2); t = pen("Theorem 1", 10.8, .95, 20, at="c"); s.pop(t); s.at(1, 0); s.out(r, rp, rt, z, t=.3); s.show(L)
        s.at(1, 1); s.show(G[0]); s.at(1, 2); s.show(G[1]); s.mid(.6); s.show(G[2]); s.at(1, 3, .1); j = box(9.7, 2.5, 2.4, .72, GOLD, "#FFFFFF"); jt = tx("Judge: a guess", 10.9, 2.86, 17, weight=BOLD, at="c"); s.draw(j, jt)
        s.at(2, 0); r = ring(.6, 2.35, 7.2, 1.0); s.draw(r, t=.9); s.mid(.45); k = ring(.75, 2.4, 3.75, .9, GOOD); s.draw(k); s.mid(.8); s.show(C[0])
        s.at(3, 0); s.out(r, k)
        def pair(x, a, b, n, m): return VGroup(papers(x, 5.65, [a] * n, "", .22, .3, .05), papers(x + n * .27 + .16, 5.65, [b] * m, "", .22, .3, .05))
        X = (.95, 4.95, 8.95); pr = [pair(X[0], INK, GOLD, 6, 2), pair(X[1], INK, SAND, 6, 2), pair(X[2], GOLD, SAND, 2, 2)]; s.mid(.5); s.pop(*pr, lag=.4, t=1.4)
        s.at(3, 1); f = [tx(q, x, 6.25, 16, c, weight=BOLD) for q, x, c in (("6 of 8 = 75%", X[0], INK), ("6 of 8 = 75%", X[1], INK), ("0 of 4 = 0%", X[2], BAD))]; rs = [ring(X[i] - .12, 5.53, 2.55, .55, GOOD) for i in (0, 1)]; s.draw(*rs, lag=.4, t=1.0)
        s.at(3, 2); s.pop(f[0], f[1]); s.at(3, 3); s.pop(f[2]); s.at(3, 4); s.show(C[1])
        s.at(4, 0); s.out(*pr, *f, *rs); s.mid(.55); s.show(C[2])
        s.at(5, 0); N = [ring(x, 3.75, 2.0, .9) for x in (.75, 4.7, 8.65)]
        for i, g in enumerate((.02, .2, .38)): s.mid(g); s.draw(N[i], t=.35)
        s.mid(.62); w = pen("each step loses", 11.1, 3.85, 17, BAD); w.move_to(P(11.75, 4.2)); s.pop(w)
        s.at(6, 0, .12); s.out(*N, w); s.show(B); s.mid(.8); u = line(7.92, 6.17, 11.4, 6.17, GOOD); s.draw(u)
        s.at(7, 0); s.out(u); s.p(Indicate(t, color=PEN), t=.8); s.at(7, 1, .05); r1 = box(.75, 3.75, 11.6, 1.65, BAD, None, 4); s.draw(r1, t=.9); s.mid(.6); r2 = box(.75, 5.55, 11.6, .62, GOOD, None, 4); s.draw(r2, t=.9)

class S08(Slide):
    N = 8
    def construct(s):
        C = [s.hide(.82 + 2.95 * k, 1.9, 2.94, 2.2) for k in range(4)]; B1, B1b, B2, B2b = s.hide(.8, 4.42, 4.985, .52), s.hide(5.785, 4.42, 7.2, .52), s.hide(.8, 4.98, 4.6, .56), s.hide(5.4, 4.98, 7.6, .56)
        s.begin(); i1 = pen("the idea", 4.2, 3.4, 26, GOOD, at="c"); i2 = tick(5.35, 3.4, .36); s.pop(i1, i2); s.at(0, 1, .3); i3 = arrow(5.9, 3.4, 7.2, 3.4); i4 = pen("real models?", 8.8, 3.4, 26, at="c"); s.draw(i3, i4)
        s.at(1, 0); s.out(i1, i2, i3, i4, t=.3); s.show(C[0])
        D = grid(900, 45, 1.0, 4.45, .185, .105, .036, INK); order = np.random.default_rng(578).permutation(900)
        s.p(LaggedStart(*[FadeIn(VGroup(*D[45 * r:45 * r + 45])) for r in range(20)], lag_ratio=.15), t=2.0)
        s.at(1, 1); s.show(C[1]); Z = VGroup(*[papers(9.75, 4.42 + .27 * r, [INK] * 8, "", .2, .22, .08) for r in range(8)]); s.pop(*Z, lag=.15, t=1.5)
        s.at(1, 2); z = pen("64 students", 10.85, 6.72, 15, at="c"); s.pop(z)
        s.at(2, 0); s.out(Z, z, t=.3); R, W, M = (VGroup(*[D[i] for i in order[a:b]]) for a, b in ((0, 199), (199, 483), (483, 900)))
        a = pen("199: all 64 right", 9.65, 4.8, 17, GOOD); b = pen("284: all 64 wrong", 9.65, 5.3, 17, BAD); s.p(R.animate.set_color(GOOD), FadeIn(a), t=.7); s.mid(.55); s.p(W.animate.set_color(BAD), FadeIn(b), t=.7)
        s.at(2, 1); s.p(R.animate.set_color("#E4E1DB"), W.animate.set_color("#E4E1DB"), t=.9)
        s.at(2, 2); s.p(M.animate.set_color(GOLD), t=.6); s.show(C[2]); c = pen("417: some of each", 9.65, 5.8, 17, GOLD); s.pop(c); s.at(2, 3); r = ring(6.6, 1.85, 2.0, 1.1); s.draw(r)
        s.at(3, 0); s.out(D, a, b, c, r); s.show(C[3]); s.at(3, 1, .35); s.show(B1); s.at(3, 2); s.show(B1b); s.at(3, 3, .2); u = line(7.85, 4.93, 11.45, 4.93); s.draw(u)
        s.at(4, 1); s.out(u, t=.2); s.show(B2); s.at(4, 2); s.show(B2b)
        s.at(4, 3); ps = papers(1.1, 5.8, [INK, INK, GOLD, INK, SAND], "", .42, .55, .08); s.pop(ps); o = pen("1 call", 4.5, 6.08, 19); v = pen("against the average of 5 calls", 5.7, 6.08, 19); s.mid(.45); s.pop(o); s.mid(.65); s.pop(v)

J7 = [("Luna", 0), ("Terra", 0), ("Terra thinking", 0), ("Sol thinking", 0), ("Gemini", 1), ("Luna", 1), ("Jev", 1)]
class S09(Slide):
    N = 9
    def construct(s):
        V = [r["vote one"]["mean"] for r in SIM["tie_rules"]]; assert [round(v, 1) for v in V] == [9.7, 6.2, 2.4, 1.4, 18.3, 10.4, 3.5], V
        ch = Chart(s, (.789, 1.9, 8.3, 4.6), (.10, .13, .88, .68), 7, 0, 20, 5, 45); ch.cover(); F = s.hide(.6, 1.88, 8.6, 4.75)
        I = [s.hide(9.25, 1.93, 3.95, 1.6), s.hide(9.25, 3.55, 3.95, 1.1), s.hide(9.25, 4.7, 3.95, 1.1)]
        s.begin(); z = papers(3.6, 2.7, NINE, "90", .5, .66, .1); s.pop(*z, lag=.06, t=.8); s.at(0, 1); q = pen("a hidden vote?", 6.55, 4.0, 24, at="c"); s.pop(q); s.at(0, 2); y = pen("yes, for every judge we tested", 6.55, 4.75, 22, GOOD, at="c"); s.pop(y); s.at(1, 0); s.out(y, t=.3); s.at(1, 1, .1); y = pen("a story, until we measure it", 6.55, 4.75, 22, GREY, at="c"); s.pop(y); s.at(1, 2); s.out(z, q, y, t=.3); s.show(I[0]); h = tx("The same scores, two ways to break the tie", 4.9, 2.2, 17, GREY, at="c"); s.pop(h)
        s.at(1, 3); a = papers(1.2, 2.75, NINE, "90", .42, .56, .07, 11); at = tx("Draw a paper: copies count", 6.3, 3.03, 15, weight=BOLD); s.pop(*a, lag=.06, t=.9); s.pop(at)
        s.at(1, 4); b = papers(1.2, 4.0, [INK, GOLD], "90", .42, .56, .07, 11); bt = tx("Draw a slip: one ticket each", 6.3, 4.28, 15, weight=BOLD); s.pop(b, bt)
        s.at(1, 5, .45); g = DoubleArrow(P(7.6, 3.2), P(7.6, 4.1), buff=0, color=PEN, stroke_width=5, tip_length=.17); gt = pen("the gap is the hidden vote", 4.9, 5.2, 20, at="c"); s.draw(g); s.pop(gt)
        s.at(2, 0); s.out(h, a, at, b, bt, g, gt, F, t=.5); s.mid(.4); ch.grow((0, 0, V[0], INK)); s.show(I[1]); s.at(2, 1); n = pen("1 point = 1 problem in 100", 4.9, 2.75, 17); s.pop(n); s.at(2, 2); s.out(n, t=.2); ch.grow((1, 0, V[1], INK)); s.at(2, 3, .2); ch.grow((2, 0, V[2], INK), (3, 0, V[3], INK))
        s.at(3, 0); r = ring(4.8, 1.95, 3.1, .42, GOLD); s.draw(r); s.at(3, 1, .1); ch.grow(*[(i, 0, V[i], GOLD) for i in (4, 5, 6)], t=1.2)
        s.at(4, 0); s.out(r, t=.2); s.show(I[2]); z = line(ch.x, ch.Y(0), ch.x + ch.w, ch.Y(0), GOOD, 6); s.draw(z, t=1.0); s.at(4, 1); s.pop(pen("real", 12.0, 5.95, 22, GOOD, at="c"))

T4 = [("GPT Luna", "GPT Luna"), ("GPT Terra", "GPT Terra"), ("Terra thinking", "gpt-6.1-terra_effort-low"), ("Sol thinking", "gpt-6.2-sol_effort-low")]
class S10(Slide):
    N = 10
    def construct(s):
        TIE = [(83.3, 40.8), (58.1, 20.1), (13.5, 3.8), (8.7, 3.8)]
        ch = Chart(s, (.789, 1.9, 7.6, 4.6), (.12, .13, .85, .70), 4, 0, 100, 25, 70, -8, 2); ch.cover(True); F = s.hide(.6, 1.88, 7.85, 4.75)
        I = [s.hide(8.6, 1.85, 4.6, 1.8), s.hide(8.6, 3.9, 4.4, 1.15), s.hide(8.6, 5.22, 4.4, 1.0)]
        s.begin(); z = VGroup(paper(3.3, 2.7, "100", INK, .85, 1.1, 20), paper(4.6, 2.7, "100", GOLD, .85, 1.1, 20)); s.pop(*z, lag=.3, t=.8); h = np.array(SIM["score bins"]["GPT Luna"]); tot = int(h.sum()); sh = h / tot
        X = lambda v: 1.5 + 6.2 * v / 100; s.at(0, 1); s.out(z, t=.3); ax = line(1.2, 5.5, 8.0, 5.5, GREY, 3); s.draw(ax, t=.4); e = [tx(str(v), X(v), 5.78, 16, at="c") for v in (0, 100)]; s.pop(*e)
        s.at(1, 0); m = [tx(str(v), X(v), 5.78, 14, GREY, at="c") for v in range(10, 100, 10)]; s.pop(*m, lag=.1, t=1.2); cap = tx(f"Every score GPT Luna gave on these problems ({tot:,} scores)", 4.6, 6.2, 14, GREY, at="c"); s.pop(cap)
        s.at(1, 1); R = [Rectangle(width=.42 * K, height=max(5 * q, .012) * K, stroke_width=0, fill_color=GOLD if i in (0, 10) else INK, fill_opacity=1).move_to(P(X(10 * i), 5.48), aligned_edge=DOWN) for i, q in enumerate(sh)]; s.p(*[GrowFromEdge(r, DOWN) for r in R], t=1.2); s.mid(.5); s.show(I[0])
        s.at(1, 2, .25); w = [pen("“zero”", X(0) + .75, 3.6, 18, at="c"), pen("“perfect”", X(100) - .95, 2.9, 18, at="c")]; s.pop(w[1]); s.pop(w[0])
        s.at(2, 0); s.out(ax, *e, *m, cap, *R, *w, t=.4); s.out(F, t=.3); s.show(I[2])
        s.at(2, 1); ch.grow((0, 0, TIE[0][0], INK)); s.at(2, 2); ch.grow((0, 1, TIE[0][1], SAND)); s.show(I[1]); s.at(2, 3); ch.grow((1, 0, TIE[1][0], INK), (1, 1, TIE[1][1], SAND)); s.at(2, 4); ch.grow(*[(i, j, TIE[i][j], (INK, SAND)[j]) for i in (2, 3) for j in (0, 1)])
        s.at(3, 1, .3); A = [arrow(ch.X(i, 1) + ch.bw / 2, ch.Y(TIE[i][0]), ch.X(i, 1) + ch.bw / 2, ch.Y(TIE[i][1]) - .32, BAD) for i in (0, 1)]; s.draw(*A, lag=.4, t=1.0)
        s.at(3, 2); s.pop(pen("each broken tie: less vote", 6.35, 3.2, 17, BAD, at="c"))

class S11(Slide):
    N = 11
    def construct(s):
        V = [34.20, 30.72, 37.37, 43.88]; ch = Chart(s, (.789, 1.9, 7.6, 4.6), (.12, .08, .85, .74), 4, 0, 50, 10, 60); ch.cover()
        I = [s.hide(8.6, 1.85, 4.5, 1.1), s.hide(8.6, 2.97, 4.5, .64), s.hide(8.6, 3.62, 4.5, .4), s.hide(8.6, 4.22, 4.5, 1.1), s.hide(8.6, 5.42, 4.5, .95)]
        s.begin(); s.at(1, 0); F = s.hide(.6, 1.85, 7.85, 4.75); s.remove(F); s.p(FadeIn(F), t=.3); z = pen("can it beat the vote?", 4.6, 3.6, 24, at="c"); s.pop(z)
        s.at(1, 1, .35); s.out(z, t=.3); t = tx("How often is the right answer scored above a wrong one?", 4.6, 2.9, 15, GREY, at="c"); sl = scale_line(1.4, 4.0, 6.4, 40, 100, 10); s.pop(t, sl)
        s.at(1, 2); c = dot(sl.X(50), 4.0, .09, GREY); cl = pen("coin flip", sl.X(50) - .1, 4.65, 16, GREY, at="c"); l = dot(sl.X(52), 4.0, .09, BAD); ll = pen("Luna 52%", sl.X(52) + .3, 3.6, 17, BAD, at="c"); s.pop(c, cl); s.pop(l, ll)
        s.at(2, 0); s.out(t, sl, c, cl, l, ll, F); ch.grow((0, 0, V[0], INK)); s.at(2, 1); ch.grow((1, 0, V[1], GOLD)); s.at(2, 2); a = ring(ch.X(1) + ch.bw / 2 - .4, ch.Y(V[1]) - .35, .8, .36, BAD); s.draw(a, t=.4); s.show(I[0], I[1]); s.mid(.6); c5 = pen("5 times the cost", ch.X(1) + ch.bw / 2, 2.78, 16, BAD, at="c"); s.pop(c5)
        s.at(2, 3); s.show(I[2]); s.mid(.75); u = line(8.75, 4.02, 12.1, 4.02); s.draw(u)
        s.at(3, 0); s.out(a, c5, u); s.at(3, 1); s.show(I[3]); s.at(3, 2); ch.grow((2, 0, V[2], SAND)); s.at(3, 3); ch.grow((3, 0, V[3], SAND))
        s.at(3, 4); d = VGroup(DashedLine(P(ch.X(0) + ch.bw, ch.Y(V[0])), P(ch.X(1) + .08, ch.Y(V[0])), color=PEN, stroke_width=4), DashedLine(P(ch.X(1) + ch.bw - .08, ch.Y(V[0])), P(ch.x + ch.w, ch.Y(V[0])), color=PEN, stroke_width=4)); s.draw(d, t=1.2); s.at(3, 5); a = ring(ch.X(1) + ch.bw / 2 - .4, ch.Y(V[1]) - .35, .8, .36, BAD); s.draw(a)
        s.at(4, 0, .15); s.show(I[4]); s.at(4, 1); s.pop(pen("weak judge, or self-grading? cannot tell", 3.9, 6.35, 17, at="c"))

class S12(Slide):
    N = 12
    def construct(s):
        L, R = s.hide(.8, 1.9, 5.5, 2.05), s.hide(6.42, 1.9, 6.6, 2.05); Q1, Q2 = s.hide(.8, 4.4, 12.2, .74), s.hide(.8, 5.15, 12.2, .55)
        F = s.hide(6.25, 1.9, .25, 2.1); s.begin(); s.at(0, 0); z1 = pen("the lost vote?", 3.9, 3.4, 26, at="c"); s.mid(.2); s.pop(z1); z2 = pen("or worse scores?", 8.9, 3.4, 26, at="c"); s.mid(.55); s.pop(z2); s.at(0, 1, .3); z3 = ring(2.2, 2.95, 3.4, .95, GOOD); s.draw(z3); s.at(1, 0); s.out(z1, z2, z3)
        X = [2.0 + 1.9 * i for i in range(5)]; A = [paper(x, 2.5, w, INK if i == 1 else GOLD, .95, 1.2, 24) for i, (x, w) in enumerate(zip(X, "ABCDE"))]; s.pop(*A, lag=.15, t=1.0); tk = tick(X[1] + .47, 2.28, .28); s.draw(tk)
        sc = ["100", "100", "0", "90", "0"]; C = [VGroup(box(x + .07, 4.0, .8, .48, PEN, "#FFFFFF"), tx(w, x + .47, 4.24, 17, PEN, weight=BOLD, at="c")) for x, w in zip(X, sc)]; s.pop(*C, lag=.1, t=.8)
        s.at(1, 1, .25)
        for perm in ([3, 0, 4, 2, 1], [2, 4, 1, 0, 3], [1, 3, 0, 4, 2]): s.p(*[c.animate(path_arc=.9).move_to(P(X[perm[i]] + .47, 4.24)) for i, c in enumerate(C)], t=1.15)
        s.at(1, 2); w = pen("now the scores know nothing", 6.3, 5.1, 20, at="c"); s.pop(w); s.at(1, 3); w2 = pen("5 calls can only break ties", 6.3, 5.65, 20, at="c"); s.pop(w2)
        s.at(2, 0); s.out(*A, tk, *C, w, w2); s.show(L); s.at(2, 1); s.show(F, R, t=.6); s.mid(.6); s.show(Q1)
        x = lambda v: 6.2 + .75 * v; g = VGroup(line(x(-3), 6.3, x(5), 6.3, RULE, 3), line(x(0), 6.12, x(0), 6.48, GREY, 3), tx("0", x(0), 6.65, 13, GREY, at="c")); iv = VGroup(line(x(-1.40), 6.3, x(3.77), 6.3, PEN, 7), dot(x(1.17), 6.3, .08, PEN)); gl = tx("measured minus shuffled:", .95, 6.2, 13, GREY); gl2 = tx("+1.17, interval −1.40 to 3.77", .95, 6.45, 13, GREY); s.pop(g, gl, gl2, t=.4); s.draw(iv[0], t=.6); s.pop(iv[1], t=.3)
        s.at(3, 0); s.show(Q2)

"""Slides 13 to 23."""
from lib import *
from scenes_a import NINE, ANS
TR = {(r["task"], r["judge"]): r for r in SIM["tie_rules"]}
MJ = ["GPT Luna", "GPT Terra", "gpt-6.1-terra_effort-low", "gpt-6.2-sol_effort-low"]
PL = TR["math_main", "GPT Luna"]["plurality"]

class S13(Slide):
    N = 13
    def construct(s):
        V = [(TR["math_main", j]["draw"]["one"], TR["math_main", j]["draw"]["all"]) for j in MJ]
        ch = Chart(s, (.789, 1.9, 7.9, 4.6), (.12, .13, .85, .70), 4, 0, 100, 25, 70, -8, 2); ch.cover(True)
        H = s.hide(8.95, 1.93, 4.1, .4); R = [s.hide(8.95, 2.42 + .62 * k, 4.1, .6) for k in range(4)]; N = s.hide(8.95, 5.12, 4.2, 1.0)
        M = s.hide(1.78, 3.99, 1.75, .25)
        def both(i): ch.grow((i, 0, V[i][0], INK), t=.7); ch.grow((i, 1, V[i][1], SAND), t=.7)
        s.begin(); both(0); s.show(H, R[0]); s.at(1, 0, .25); s.show(M, t=.2); ch.grow((1, 0, V[1][0], INK)); s.mid(.75); ch.grow((1, 1, V[1][1], SAND)); s.at(1, 1); s.show(R[1]); s.at(1, 2); both(2); s.show(R[2], t=.3); s.at(1, 3); both(3); s.show(R[3], t=.3)
        s.at(2, 0); y = ch.Y(PL); d = line(ch.x, y, ch.x + ch.w, y, PEN, 6); s.draw(d, t=1.4)
        s.at(2, 1); r = cross(ch.x + ch.slot * .5, 6.28, .26); s.draw(r); s.at(2, 2); a = VGroup(*[tick(ch.x + ch.slot * (i + .5), 6.28, .3) for i in (1, 2, 3)]); s.draw(*a, lag=.3, t=1.0); s.show(N)
        s.at(3, 1); w = pen("their judgment", 11.0, 6.2, 17, GOOD, at="c"); s.pop(w); s.at(3, 2, .4); w2 = pen("is worth more than the vote", 11.0, 6.55, 15, GOOD, at="c"); s.pop(w2)
        s.at(4, 1, .05); s.out(w, w2); n = pen("Always? No.", 11.0, 6.25, 19, BAD, at="c"); s.pop(n); s.at(4, 2); s.pop(pen("For judges above the vote? Yes.", 11.0, 6.6, 14, GOOD, at="c"))

class S14(Slide):
    N = 14
    def construct(s):
        BR = {(r["judge"], r["correct answer is"]): r for r in SIM["by rank"]}; G = ["most", "middle", "least"]; V = [[BR[j, g]["change vote"]["mean"] for j in MJ] for g in G]; n = [BR[MJ[0], g]["problems"] for g in G]; assert n == [184, 159, 74], n
        ch = Chart(s, (.789, 1.9, 8.3, 4.6), (.10, .13, .88, .66), 3, -15, 10, 5, 40, -5, 4); ch.cover(); F = s.hide(.6, 1.85, 8.6, 4.8)
        I = [s.hide(9.25, 1.93, 4.0, 1.3), s.hide(9.25, 3.25, 4.0, 1.3), s.hide(9.25, 4.57, 4.0, .95), s.hide(9.25, 5.58, 4.0, .95)]
        COL = [INK, GOLD, SAND, GREY]
        s.begin(); s.at(0, 0, .45); a = pen("popular right answer: losing the vote hurts", 4.9, 2.9, 18, BAD, at="c"); s.pop(a); s.mid(.78); b = pen("rare right answer: it helps", 4.9, 3.5, 18, GOOD, at="c"); s.pop(b)
        s.at(1, 0); s.out(a, b, t=.3); D = grid(417, 35, 1.5, 2.3, .2, .16, .045, INK); s.p(FadeIn(D), t=.5)
        cols = [(1.2, n[0], INK), (4.0, n[1], SAND), (6.9, n[2], GOLD)]; idx = np.random.default_rng(1).permutation(417); parts = np.split(idx, [184, 343])
        def move(k, t=1.2):
            x, m, c = cols[k]; s.p(*[D[i].animate.move_to(P(x + .13 * (q % 14), 4.6 + .12 * (q // 14))).set_color(c) for q, i in enumerate(parts[k])], t=t)
        L = [tx("184: most popular", 1.2, 6.45, 14, weight=BOLD), tx("159: in between", 4.0, 6.45, 14, weight=BOLD), tx("74: least popular", 6.9, 6.45, 14, GOLD, weight=BOLD)]
        s.at(1, 1); move(0); s.pop(L[0], t=.3); s.at(1, 2); move(2); s.pop(L[2], t=.3); s.at(1, 3); move(1, 1.0); s.pop(L[1], t=.3)
        s.at(2, 0, .3); s.out(D, *L); s.out(F); C = lambda g: [(g, j, V[g][j], COL[j]) for j in range(4)]
        s.at(2, 1); ch.grow(*C(0), t=1.3); s.show(I[0]); s.at(2, 2); r = ring(ch.X(0, 0) - .08, ch.Y(0) - .12, ch.bw + .16, ch.Y(V[0][0]) - ch.Y(0) + .5); s.draw(r)
        s.at(2, 3); s.out(r, t=.2); ch.grow(*C(2), t=1.3); s.show(I[1]); s.at(2, 4); r = ring(ch.X(2, 0) - .08, ch.Y(V[2][0]) - .38, ch.bw + .16, ch.Y(0) - ch.Y(V[2][0]) + .5); s.draw(r); s.at(2, 5); s.out(r, t=.2); ch.grow(*C(1)); s.show(I[2])
        s.at(3, 1, .25); w = pen("popular: suffers", 3.55, 4.75, 16, BAD, at="l"); s.pop(w); s.mid(.7); w2 = pen("rare: gets a chance", 6.1, 4.45, 16, GOOD); s.pop(w2); s.at(4, 0, .2); s.show(I[3]); u = line(9.35, 6.42, 12.4, 6.42); s.draw(u)

class S15(Slide):
    N = 15
    def construct(s):
        X = lambda v: .789 + 7.9 * .11 + 7.9 * .70 * (v - .4) / .6; Y = lambda v: 1.9 + 4.6 * .13 + 4.6 * .66 * (40 - v) / 60
        g, jv = TR["mul_gemini", "Gemini"], TR["mul_gemini", "Jev"]; gx, gy, jx, jy = X(g["AUROC one"]), Y(g["draw"]["change"]["mean"]), X(jv["AUROC one"]), Y(jv["draw"]["change"]["mean"])
        F = s.hide(.6, 1.85, 8.34, 4.8); I = [s.hide(8.95, 1.93, 4.2, .9), s.hide(8.95, 2.85, 4.2, 1.15), s.hide(8.95, 4.05, 4.2, 1.15), s.hide(8.95, 5.25, 4.2, 1.2)]
        s.begin(); s.at(0, 0); z = pen("a skilled judge  =  more calls help?", 6.4, 3.3, 24, at="c"); s.pop(z); s.mid(.82); z2 = pen("No.", 6.4, 4.1, 28, BAD, at="c"); s.pop(z2); s.at(1, 0); s.out(z, z2, t=.3); s.at(1, 1); a, b = paper(2.6, 2.1, "408", INK, .85, 1.1, 22), paper(5.4, 2.1, "398", GOLD, .85, 1.1, 22); s.pop(a, t=.4); s.mid(.45); s.pop(b, t=.4); la, lb = tx("right", 3.02, 3.42, 15, GREY, at="c"), tx("wrong", 5.82, 3.42, 15, GREY, at="c"); s.pop(la, lb, t=.3)
        s.at(1, 2); q = pen("which one scores higher?", 4.42, 4.0, 18, at="c"); s.pop(q); sl = scale_line(1.4, 5.2, 6.2, 40, 100, 10); s.pop(sl)
        s.at(1, 3); M = []
        def mark(v, w, c, dy): d, t = dot(sl.X(v), 5.2, .09, c), pen(w, sl.X(v), 5.2 + dy, 15, c, at="c"); M.extend([d, t]); s.pop(d, t, t=.4)
        mark(50, "coin", GREY, .62); s.at(1, 4); mark(52, "Luna", BAD, -.35); s.mid(.65); mark(74, "Terra", GOOD, -.35)
        s.at(2, 0); s.out(a, b, la, lb, q, sl, *M, t=.4); s.wipe(F, t=1.0); h = arrow(1.9, 5.9, 7.1, 5.9); h.move_to(P(4.5, 6.45)); s.draw(h, t=.8); s.show(I[3])
        s.at(2, 1); v = arrow(8.5, 5.3, 8.5, 2.6); s.draw(v, t=.8); s.at(2, 2); s.out(h, v, t=.3)
        s.at(3, 0, .55); r1 = ring(jx - .13, jy - .13, .26, .26); s.draw(r1, t=.4); r2 = ring(gx - .13, gy - .13, .26, .26); s.draw(r2, t=.4); s.at(3, 1); ln = DashedLine(P(gx, gy + .14), P(jx, jy - .14), color=PEN, stroke_width=4); s.draw(ln); s.show(I[0]); s.at(3, 2); e = pen("+0.15", jx + .75, jy + .02, 16); s.pop(e); s.at(3, 3); e2 = pen("+29.3", gx + .95, gy + .02, 16); s.pop(e2); s.show(I[1]); s.at(3, 4, .3); s.show(I[2])
        s.at(4, 1); s.out(e, e2, t=.2); t = tx("One call against a majority vote", 6.85, 3.02, 13, GREY, at="c"); s.pop(t)
        s.at(4, 2); p = g["plurality"]; w1 = tx(f"Gemini {g['draw']['one']:.1f}% > {p:.1f}%", 6.85, 3.35, 15, GOOD, weight=BOLD, at="c"); w2 = tx(f"Jev {jv['draw']['one']:.1f}% < {p:.1f}%", 6.85, 3.66, 15, BAD, weight=BOLD, at="c"); s.pop(w1, t=.4); s.mid(.55); s.pop(w2, t=.4)

class S16(Slide):
    N = 16
    def construct(s):
        T, L, R, B = s.hide(.8, 1.93, 12.2, .46), s.hide(.8, 2.5, 5.82, 3.0), s.hide(6.7, 2.5, 5.95, 3.0), s.hide(.8, 5.6, 12.2, .78)
        s.begin(); a = VGroup(*papers(3.6, 2.9, NINE, "90", .5, .66, .1)); s.pop(*a, lag=.06, t=.8); w = pen("the vote: an accident", 6.55, 4.1, 20, GREY, at="c"); s.pop(w); s.at(0, 2); w2 = pen("the count rule: on purpose", 6.55, 4.65, 20, at="c"); s.pop(w2)
        s.at(1, 0); s.out(a, w, w2); s.at(1, 1); s.show(L); x = line(1.1, 5.2, 5.0, 2.8, BAD, 7); s.mid(.6); s.draw(x, t=.4); s.at(1, 2); s.show(T); u = line(4.6, 2.4, 11.9, 2.4); s.draw(u, t=1.2)
        s.at(2, 0); s.out(x, u); Li = s.hide(1.1, 3.98, 5.3, 1.3); s.remove(Li); s.at(2, 1); r = ring(1.0, 3.08, 4.75, .9); s.draw(r, t=1.0); s.at(2, 2, .4); s.out(r, t=.2); r = ring(1.0, 3.95, 3.7, .58); s.draw(r)
        s.at(2, 3); Ri = s.hide(7.0, 3.98, 5.35, 1.4, "#FFFFFF"); s.bring_to_front(R); s.out(r, R, t=.4); s.mid(.35); nn = VGroup(*[pen(str(i + 1), 7.249 + .48 * i, 4.2, 18, at="c") for i in range(9)]); one = pen("1", 7.249 + .48 * 9, 4.2, 18, GOLD, at="c"); s.pop(*nn, lag=.4, t=1.8); s.pop(one, t=.3); r = ring(6.9, 3.06, 4.55, .95, GOOD); s.draw(r)
        s.at(2, 4); s.out(nn, one, t=.2); s.show(Ri)
        s.at(3, 0); s.out(r, t=.2); s.at(3, 1); q = papers(1.1, 5.75, [GOLD] * 7 + [INK] * 3, "90", .42, .56, .07, 11); s.pop(*q, lag=.05, t=.7); k = pen("popular but wrong: the count rule picks wrong", 6.3, 6.03, 16, BAD); s.pop(k)
        s.at(3, 2); s.out(q, k); ok = pen("popular and right: it helps", 6.5, 6.03, 18, GOOD, at="c"); s.pop(ok); s.at(4, 0); s.out(ok); s.at(4, 1); s.show(B); z = pen("0 extra calls", 9.6, 5.98, 22, at="c"); s.pop(z)

class S17(Slide):
    N = 17
    def construct(s):
        K7 = [("math_main", j) for j in MJ] + [("mul_gemini", j) for j in ("Gemini", "GPT Luna", "Jev")]; V = [TR[k]["count minus draw, one"]["mean"] for k in K7]; assert [round(v, 1) for v in V] == [3.7, 3.3, .7, .3, 14.1, 5.2, 2.0], V
        ch = Chart(s, (.789, 1.9, 8.3, 4.6), (.10, .13, .88, .68), 7, 0, 16, 4, 45); ch.cover(); I = [s.hide(9.25, 1.93, 4, .97), s.hide(9.25, 2.9, 4, 1.25), s.hide(9.25, 4.15, 4, 1.5), s.hide(9.25, 5.7, 4, .75)]
        s.begin(); s.at(0, 1, .25); U = VGroup(*[arrow(ch.x + ch.slot * (i + .5), 4.9, ch.x + ch.slot * (i + .5), 4.2, GOOD if i != 3 else GREY, 7) for i in range(7)]); s.draw(*U, lag=.2, t=1.5); s.mid(.7); w = pen("7 of 7 went up, 6 clearly", 5.0, 3.4, 20, GOOD, at="c"); s.pop(w)
        s.at(1, 0); s.out(U, w); ch.grow((0, 0, V[0], INK)); s.show(I[0]); s.at(1, 1); r = ring(ch.X(0) - .1, ch.Y(V[0]) - .42, ch.bw + .2, .45); s.draw(r); f = pen("free", ch.X(0) + ch.bw / 2, ch.Y(V[0]) - .65, 17, at="c"); s.pop(f); s.at(1, 2); s.out(r, f, t=.2); ch.grow((1, 0, V[1], INK))
        s.at(2, 0); ch.grow((4, 0, V[4], GOLD), t=1.2); s.show(I[1]); s.at(2, 2); ch.grow((5, 0, V[5], GOLD)); ch.grow((6, 0, V[6], GOLD)); s.at(3, 0); ch.grow((2, 0, V[2], INK), (3, 0, V[3], INK)); s.show(I[2])
        s.at(3, 1); r = ring(ch.X(3) - .12, ch.Y(V[3]) - .42, ch.bw + .24, .62, GREY); s.draw(r); n = pen("no claim here", ch.X(3) + ch.bw - .02, 4.6, 16, GREY, at="r"); s.pop(n); s.at(4, 0); s.out(r, n); s.show(I[3]); s.at(4, 1); s.pop(pen("cheapest fix in this talk", 3.6, 3.0, 19, GOOD, at="c"))

class S18(Slide):
    N = 18
    def construct(s):
        t = TR["math_main", "GPT Luna"]; V = [t["draw"]["one"], t["draw"]["all"], t["count"]["one"], t["count"]["all"]]
        ch = Chart(s, (.789, 1.9, 7.6, 4.6), (.12, .08, .85, .70), 4, 0, 50, 10, 60); ch.cover(); y = ch.Y(PL); S = s.hide(ch.x - .02, y - .34, ch.w + .04, .37)
        I = [s.hide(8.6, 1.85, 4.5, 1.1), s.hide(8.6, 2.95, 4.5, .78), s.hide(8.6, 3.88, 4.5, 1.2), s.hide(8.6, 5.22, 4.5, 1.1)]
        s.begin(); s.at(0, 1, .2); z = pen("count rule: a rescue?", 4.9, 3.6, 24, at="c"); s.pop(z); s.mid(.85); z2 = pen("No.", 4.9, 4.35, 28, BAD, at="c"); s.pop(z2); s.at(1, 0); s.out(z, z2); s.at(1, 1); ch.grow((2, 0, V[2], INK)); s.at(1, 2); ch.grow((3, 0, V[3], GOLD)); s.at(1, 3); s.show(I[0], I[1]); mx = ch.X(3) + ch.bw / 2; a = ring(mx - .4, ch.Y(V[3]) - .35, .8, .36, BAD); s.draw(a, t=.4); s.mid(.5); ch.grow((0, 0, V[0], INK), (1, 0, V[1], SAND))
        s.at(2, 0, .2); s.show(I[2]); s.at(2, 1); tl = tx("Problems with a tie at the top: 83% with one call, 41% with five", 4.7, 6.33, 13, GREY, at="c"); s.pop(tl)
        s.at(3, 0); s.out(S); d = line(ch.x, y, ch.x + ch.w, y, PEN, 5); s.draw(d, t=1.0)
        s.at(4, 0, .3); s.show(I[3]); s.at(4, 1); k = tick(12.75, 5.45, .28); s.draw(k); s.at(4, 2); c = cross(12.75, 5.85, .24); s.draw(c); s.at(4, 4); s.out(tl, t=.2); s.pop(pen("stop using this judge", 4.7, 6.38, 18, BAD, at="c"))

class S19(Slide):
    N = 19
    def construct(s):
        A, Q, Y, N, B = s.hide(.8, 2.4, 3.46, 1.75), s.hide(4.26, 2.4, 4.52, 1.75), s.hide(8.78, 2.0, 4.4, 1.28), s.hide(8.78, 3.28, 4.4, 1.35), s.hide(.8, 5.1, 12.2, .8)
        s.begin(); jb = box(5.5, 2.6, 2.2, .95, GOLD, "#FFFFFF"); jt = tx("Judge", 6.6, 3.07, 26, weight=BOLD, at="c"); s.pop(jb, jt); s.at(0, 1); gq = pen("good enough?", 6.6, 4.1, 24, at="c"); s.pop(gq); s.at(0, 2); s.out(jb, jt, gq, t=.3); v = pen("your judge    against    a majority vote", 6.4, 3.3, 24, at="c"); s.pop(v)
        s.at(1, 0); s.out(v); s.at(1, 1); s.show(A); D = grid(100, 20, .98, 4.4, .165, .14, .04, INK); s.p(LaggedStart(*[FadeIn(d) for d in D], lag_ratio=.02), t=1.2)
        s.at(1, 3); a = VGroup(pen("1. majority vote: how often right?", 5.1, 4.75, 17)); s.pop(a); s.at(1, 4); nj = pen("(no judge needed)", 9.6, 4.75, 14, GREY); s.pop(nj); s.at(1, 5); b = pen("2. judge, one call, count rule: how often right?", 5.1, 5.25, 17); s.pop(b); s.mid(.6); s.show(Q)
        s.at(2, 0, .15); s.show(Y); s.at(2, 1, .1); s.show(N); s.at(3, 0); s.out(a, nj, b, D); s.show(B)
        s.at(3, 1); ps = papers(1.2, 6.05, [INK, INK, GOLD, INK, SAND, INK], "", .34, .44, .07); s.pop(*ps, lag=.1, t=.8); w = pen("one small pile first, five rounds later", 3.95, 6.28, 17); s.mid(.35); s.pop(w)

class S20(Slide):
    N = 20
    def construct(s):
        C = [s.hide(.82 + 2.95 * k, 1.9, 2.94, 3.1) for k in range(4)]; B1, B2 = s.hide(.8, 5.07, 12.2, .5), s.hide(.8, 5.6, 12.2, .6)
        s.begin(); s.at(0, 1); w = pen("weak judge: out      good judges: in", 6.6, 3.2, 24, at="c"); s.pop(w); s.at(1, 0); s.out(w)
        D = grid(417, 35, 3.1, 2.25, .2, .16, .05, INK); s.p(FadeIn(D), t=.5); rng = np.random.default_rng(0); s.at(1, 1, .1)
        pick = set(rng.permutation(417)[:100].tolist()); s.p(*[D[i].animate.set_color(GOLD) for i in pick], t=.7); a = pen("100: check", 1.0, 2.8, 18, GOLD); b = pen("317: score", 1.0, 3.5, 18, INK); s.pop(a, t=.3); s.mid(.6); s.pop(b, t=.3); s.show(B1, t=.4)
        s.at(1, 2)
        for _ in range(5):
            new = set(rng.permutation(417)[:100].tolist()); s.p(*[D[i].animate.set_color(GOLD if i in new else INK) for i in (pick | new)], t=.4); pick = new
        x2 = pen("× 2,000", 10.5, 3.1, 22); s.pop(x2, t=.3)
        s.at(2, 0); s.out(D, a, b, x2); s.show(C[0]); r = box(1.0, 3.24, 2.35, .64, BAD, None, 4); s.draw(r); s.at(2, 1); s.out(r, t=.2); r = ring(.88, 2.4, 2.3, .95); s.draw(r); s.at(2, 2, .5); s.out(r, t=.2); u = line(2.35, 4.46, 2.95, 4.46, BAD); s.draw(u); s.at(2, 3); g = pen("about 13 points saved", 4.1, 3.3, 22, GOOD); s.pop(g)
        s.at(3, 0); s.out(g, u); s.show(*C[1:]); T = VGroup(*[tick(6.35 + 2.95 * k, 2.28, .26) for k in range(3)]); s.draw(*T, lag=.4, t=1.2)
        s.at(3, 1, .5); R = VGroup(*[ring(3.83 + 2.95 * k, 2.4, 2.3, .95, GOOD) for k in range(3)]); s.draw(*R, lag=.5, t=1.6); s.at(4, 0, .15); s.out(R, t=.3); s.show(B2); s.at(4, 1); s.at(4, 2); u = line(8.75, 6.05, 11.95, 6.05); s.draw(u)

class S21(Slide):
    N = 21
    def construct(s):
        ys, hs = [1.98, 2.53, 3.43, 3.98, 4.88], [.35, .7, .35, .7, .35]; C = [s.hide(.8, y - .07, 12.3, h + .16) for y, h in zip(ys, hs)]
        s.begin(); s.at(0, 1); z = pen("five limits", 6.4, 3.6, 28, at="c"); s.pop(z); s.at(1, 0, .02); s.out(z, t=.3); s.show(C[0]); s.at(1, 1); w = pen("one case, not a law", 9.3, 2.15, 16); s.pop(w)
        s.at(2, 0, .1); s.show(C[1]); SW = {r["N"]: r["change"] for r in SIM["sweep"] if r["judge"] == "GPT Luna" and r["rule"] == "draw"}; Ns = (4, 8, 16, 32, 64)
        Y = lambda v: 5.62 + .115 * -v + .0; X = lambda i: 3.9 + 1.3 * i; ax = line(3.3, Y(0), 9.8, Y(0), GREY, 2.5); lb = tx("Change for Luna,", .95, 5.75, 13, GREY); lb2 = tx("by samples per problem", .95, 5.98, 13, GREY)
        tk = [tx(str(n), X(i), Y(0) - .5, 13, GREY, at="c") for i, n in enumerate(Ns)]; s.pop(ax, lb, lb2, *tk)
        def pt(i): m = SW[Ns[i]]["mean"]; r = Rectangle(width=.5 * K, height=max(abs(m) * .115, .02) * K, stroke_width=0, fill_color=BAD if m < -1 else GREY, fill_opacity=1).move_to(P(X(i), Y(0)), aligned_edge=UP if m < 0 else DOWN); return VGroup(r, tx(f"{m:+.1f}".replace("-", "−"), X(i), Y(m) + (.17 if m < 0 else -.15), 14, BAD if m < -1 else GREY, weight=BOLD, at="c"))
        G = [pt(i) for i in range(5)]; s.at(2, 1); s.pop(G[0], G[1], t=.4); s.at(2, 3); s.pop(G[2], G[3], G[4], lag=.6, t=2.2)
        s.at(2, 4); z = pen("20 comparisons", 10.1, 5.6, 17); s.pop(z); s.at(2, 5, .4); z2 = pen("borderline", 10.1, 6.05, 19, BAD); s.pop(z2)
        s.at(3, 0, .1); s.out(ax, lb, lb2, *tk, *G, z, z2, w); s.show(C[2]); s.at(3, 1); D = grid(900, 75, 1.0, 5.45, .145, .09, .03, "#DAD6CE"); sel = np.random.default_rng(2).permutation(900)[:417]
        for i in sel: D[i].set_color(GOLD)
        s.p(FadeIn(D), t=.6); s.at(4, 0, .1); s.out(D); s.show(C[3]); s.at(4, 1); E = [tick(1.3 + 3.9 * i, 5.8, .2, PEN) for i in range(3)]; T = [pen(q, 1.6 + 3.9 * i, 5.8, 16) for i, q in enumerate(("short answers", "one answer-writer", "closed models"))]
        s.draw(E[0], T[0]); s.at(4, 2); s.draw(E[1], T[1]); s.at(4, 3); s.draw(E[2], T[2]); s.at(5, 0, .1); s.out(*E, *T); s.show(C[4]); s.mid(.5)
        a1, a2 = arrow(2.0, 6.4, 3.2, 5.6, GOOD, 7), arrow(6.6, 5.6, 7.8, 6.4, BAD, 7); t1, t2 = pen("ranks better", 3.4, 6.0, 17, GOOD), pen("picks worse", 8.0, 6.0, 17, BAD); s.draw(a1, t1); s.mid(.8); s.draw(a2, t2); s.at(5, 1); s.pop(pen("proof yes, data not yet", 10.0, 6.0, 15))

class S22(Slide):
    N = 22
    def construct(s):
        ys, hs = [1.98, 2.669, 3.358, 4.436], [.389, .389, .778, .389]; C = [s.hide(.8, y - .1, 12.3, h + .22) for y, h in zip(ys, hs)]
        s.begin(); s.at(1, 0, .08); s.show(C[0]); p = papers(1.2, 5.4, NINE, "90", .5, .66, .1); s.pop(*p, lag=.05, t=.7); r = ring(1.0, 5.2, 6.35, 1.05); s.mid(.45); s.draw(r); k = pen("tied? how often?", 7.7, 5.73, 18); s.pop(k)
        s.at(2, 0, .08); s.out(r, k); s.show(C[1]); s.at(2, 1); r = ring(1.0, 5.2, 5.65, 1.05, GOOD); s.draw(r); k = pen("take the nine", 7.7, 5.73, 18, GOOD); s.pop(k); s.at(2, 2); k2 = pen("0 extra calls", 10.1, 5.73, 18); s.pop(k2)
        s.at(3, 0, .08); s.out(p, r, k, k2); s.show(C[2]); s.at(3, 1); D = grid(100, 25, 1.2, 5.4, .16, .16, .045, INK); s.p(FadeIn(D), t=.5); s.mid(.4); k = pen("judge, 1 call   or   majority vote?", 5.7, 5.65, 19); s.pop(k)
        s.at(4, 0, .08); s.out(D, k); s.show(C[3]); s.mid(.35); a = arrow(1.2, 5.75, 2.2, 5.75, GOOD, 7); t = pen("judge wins: 5 calls", 2.4, 5.75, 19, GOOD); s.draw(a, t); s.at(4, 1); b = arrow(6.9, 5.75, 7.9, 5.75, BAD, 7); t2 = pen("vote wins: no judge", 8.1, 5.75, 19, BAD); s.draw(b, t2)

class S23(Slide):
    N = 23
    def construct(s):
        C = [s.hide(.8, 1.92 + .9 * i, 12.3, .75) for i in range(3)]; Pp, T, E = s.hide(.8, 4.72, 5.6, .8), s.hide(6.4, 4.72, 6.6, .8), s.hide(.8, 5.85, 6, .55)
        s.begin(); s.at(1, 0); s.show(C[0]); s.at(1, 1, .1); cp = papers(1.2, 3.1, NINE, "90", .5, .66, .1); s.pop(*cp, lag=.05, t=.7); ht = hat(9.6, 3.6, 2.2, 1.35); s.pop(ht, t=.4); s.mid(.5); s.p(LaggedStart(*[c.animate.scale(.35).move_to(P(10.7, 3.72)) for c in cp], lag_ratio=.1), t=1.5); s.remove(*cp, cp)
        d = paper(10.4, 3.5, "90", INK, .6, .78, 15).scale(.35); s.add(d); s.bring_to_front(ht); s.p(d.animate.scale(1 / .35).move_to(P(10.7, 2.95)), t=.6); k = tick(11.35, 2.95, .32); s.pop(k, t=.3)
        s.at(2, 0); s.out(d, k, ht, t=.4); s.show(C[1]); s.at(3, 0); s.show(C[2]); s.at(3, 1); a = pen("weakest judge −3.5", 1.2, 5.1, 19, BAD); s.mid(.3); s.pop(a); b = pen("three better judges +2.8 to +7.3", 5.2, 5.1, 19, GOOD); s.mid(.65); s.pop(b)
        s.at(4, 0); s.out(a, b); s.show(Pp); s.at(4, 1); r = ring(1.0, 4.7, 4.5, .85); s.draw(r); s.mid(.4); r2 = ring(5.72, 4.7, .75, .85, GOLD); s.draw(r2, t=.4); s.at(4, 2, .5); s.out(r, r2, t=.3); s.show(T)
        s.at(5, 0); s.show(E); s.pop(tx("Narration: a synthetic voice (Kokoro).", 12.4, 6.03, 12, GREY, at="r"), tx("Animation: Manim, drawn over our slides.", 12.4, 6.27, 12, GREY, at="r")); s.to(s.cur[0] + s.cur[1] + 2.0)

"""Manim drawn over the real slides. Every position is in slide inches (13.333 x 7.5), as in make_v4.py."""
import json
import numpy as np
from PIL import Image
from manim import *
import manimpango
from narr import NARR, HERE
from tts import key
K = 16 / 15
BGC, INK, GOLD, SAND, GREY, RULE, GRID = "#FDFCFA", "#1A1A1A", "#8E6F3E", "#CFB991", "#55555A", "#DEDBD4", "#ECE9E3"
PEN, GOOD, BAD = "#1F5FA8", "#2A7A4B", "#B5372B"
FONT, HAND = "Libre Franklin", "Segoe Print"
GAP, PGAP, TAIL = 0.45, 1.45, 1.6
config.background_color = BGC
config.frame_rate = 30
for _f in (HERE / "fonts").glob("*.ttf"): manimpango.register_font(str(_f))
SIM = json.loads((HERE / "sim.json").read_text())
def P(x, y): return np.array([x * K - 64 / 9, 4 - y * K, 0.0])

_CAP = {}
def tx(words, x, y, size=18, color=INK, font=FONT, weight=NORMAL, slant=NORMAL, at="l"):
    """Text of `size` points. (x, y) is the left end, centre or right end of its middle line."""
    if (font, weight) not in _CAP: _CAP[font, weight] = Text("H", font=font, font_size=96, weight=weight).height / 96
    cap = 0.742 if font == FONT else 0.80
    m = Text(words, font=font, font_size=96, weight=weight, slant=slant, color=color)
    m.scale(size / 72 * K * cap / (_CAP[font, weight] * 96))
    m.move_to(P(x, y), aligned_edge={"l": LEFT, "c": ORIGIN, "r": RIGHT}[at])
    return m
def pen(words, x, y, size=18, color=PEN, at="l"): return tx(words, x, y, size, color, HAND, BOLD, at=at)
def paper(x, y, word="", fill=INK, w=0.5, h=0.66, size=13, color=None):
    f = min(w, h) / 6
    body = Polygon(P(x, y), P(x + w, y), P(x + w, y + h - f), P(x + w - f, y + h), P(x, y + h), stroke_width=0, fill_color=fill, fill_opacity=1)
    fold = Polygon(P(x + w, y + h - f), P(x + w - .8 * f, y + h - .8 * f), P(x + w - f, y + h), stroke_width=0,
                   fill_color=interpolate_color(ManimColor(fill), ManimColor("#000000"), .35), fill_opacity=1)
    g = VGroup(body, fold)
    if word: g.add(tx(word, x + w / 2, y + h / 2, size, color or (INK if fill in (SAND, "#F4F0E6") else "#FFFFFF"), weight=BOLD, at="c"))
    return g
def papers(x, y, fills, words="", w=0.5, h=0.66, gap=0.1, size=13):
    words = [words] * len(fills) if isinstance(words, str) else words
    return VGroup(*[paper(x + i * (w + gap), y, t, f, w, h, size) for i, (f, t) in enumerate(zip(fills, words))])
def box(x, y, w, h, color=INK, fill=None, sw=3, r=0.06):
    b = RoundedRectangle(width=w * K, height=h * K, corner_radius=r, stroke_color=color, stroke_width=sw).move_to(P(x + w / 2, y + h / 2))
    return b.set_fill(fill, 1) if fill else b
def ring(x, y, w, h, color=PEN, sw=4): return Ellipse(width=w * K, height=h * K, color=color, stroke_width=sw).rotate(0.03).move_to(P(x + w / 2, y + h / 2))
def line(x1, y1, x2, y2, color=PEN, sw=4): return Line(P(x1, y1), P(x2, y2), color=color, stroke_width=sw)
def arrow(x1, y1, x2, y2, color=PEN, sw=5, tip=0.2): return Arrow(P(x1, y1), P(x2, y2), buff=0, color=color, stroke_width=sw, tip_length=tip, max_tip_length_to_length_ratio=.5, max_stroke_width_to_length_ratio=20)
def tick(x, y, s=0.22, color=GOOD, sw=6): return VMobject(color=color, stroke_width=sw).set_points_as_corners([P(x - s / 2, y), P(x - s / 8, y + s / 2.4), P(x + s / 2, y - s / 2)])
def cross(x, y, s=0.2, color=BAD, sw=6): return VGroup(line(x - s / 2, y - s / 2, x + s / 2, y + s / 2, color, sw), line(x - s / 2, y + s / 2, x + s / 2, y - s / 2, color, sw))
def dot(x, y, r=0.035, color=INK): return Dot(P(x, y), radius=r * K, color=color)
def grid(n, cols, x, y, px, py, r=0.035, color=INK): return VGroup(*[dot(x + (i % cols) * px, y + (i // cols) * py, r, color) for i in range(n)])
def student(x, y, s=0.4, color=INK):
    return VGroup(Circle(radius=s * .2 * K, color=color, fill_color=color, fill_opacity=1, stroke_width=0).move_to(P(x, y)),
                  ArcBetweenPoints(P(x + s * .36, y + s * .78), P(x - s * .36, y + s * .78), angle=PI, color=color, fill_color=color, fill_opacity=1, stroke_width=0))
def hat(x, y, w=1.7, h=1.15):
    """Top-left corner of the brim box; the opening is at the top."""
    body = Polygon(P(x + .18 * w, y + .12), P(x + .82 * w, y + .12), P(x + .74 * w, y + h), P(x + .26 * w, y + h), stroke_width=0, fill_color=INK, fill_opacity=1)
    band = Polygon(P(x + .195 * w, y + .28), P(x + .805 * w, y + .28), P(x + .785 * w, y + .48), P(x + .215 * w, y + .48), stroke_width=0, fill_color=GOLD, fill_opacity=1)
    brim = Ellipse(width=w * K, height=.3 * K, stroke_width=0, fill_color=INK, fill_opacity=1).move_to(P(x + w / 2, y + .14))
    hole = Ellipse(width=.6 * w * K, height=.13 * K, stroke_width=0, fill_color="#55555A", fill_opacity=1).move_to(P(x + w / 2, y + .13))
    return VGroup(body, band, brim, hole)
def scale_line(x, y, w, lo, hi, step, fmt="{}%", size=13):
    g = VGroup(line(x, y, x + w, y, GREY, 3))
    for v in range(lo, hi + 1, step):
        xx = x + w * (v - lo) / (hi - lo); g.add(line(xx, y - .06, xx, y + .06, GREY, 3), tx(fmt.format(v), xx, y + .22, size, GREY, at="c"))
    g.X = lambda v: x + w * (v - lo) / (hi - lo)
    return g

class Slide(Scene):
    N, PAPER = 0, BGC
    def setup(self):
        dur = json.loads((HERE / "audio/durations.json").read_text())
        self.seq = [(b, k, s, dur[key(s)]) for b, ss in enumerate(NARR[self.N]) for k, s in enumerate(ss)]
        self.i, self.cursor, self.log, self.cur = 0, 0.45, [], None
        c = self.renderer.camera
        im = Image.open(HERE / f"slides/s{self.N:02d}.png").convert("RGBA").resize((c.pixel_width, c.pixel_height), Image.LANCZOS)
        c.background = np.array(im, dtype=c.pixel_array_dtype)
        self.veil = Rectangle(width=14.3, height=8.1, stroke_width=0, fill_color=self.PAPER, fill_opacity=1).set_z_index(50)
    # ---- time
    def now(self): return self.renderer.time
    def to(self, t):
        if t - self.now() > 1 / 30: self.wait(t - self.now())
    def _place(self, start):
        b, k, s, d = self.seq[self.i]; self.cur = (start, d)
        self.log.append(dict(beat=b, k=k, start=round(start, 4), dur=d, key=key(s), text=s)); self.i += 1
        nxt = self.seq[self.i][0] if self.i < len(self.seq) else b
        self.cursor = start + d + (PGAP if nxt != b else GAP)
    def at(self, b, k=0, f=0.0):
        """Wait for sentence k of paragraph b; f is how far into the sentence."""
        assert any(q[:2] == (b, k) for q in self.seq), (self.N, b, k)
        while self.i < len(self.seq) and self.seq[self.i][:2] <= (b, k): self._place(max(self.cursor, 0) if self.seq[self.i][:2] < (b, k) else max(self.cursor, self.now()))
        L = self.log[-1]; assert (L["beat"], L["k"]) == (b, k), (self.N, b, k)
        self.to(L["start"] + f * L["dur"])
    def mid(self, f): self.to(self.cur[0] + f * self.cur[1])
    def p(self, *a, t=0.6, **kw): self.play(*a, run_time=t, **kw)
    def begin(self): self.add(self.veil); self.p(FadeOut(self.veil), t=0.4)
    def tear_down(self):
        while self.i < len(self.seq): self._place(max(self.cursor, self.now()) if self.i == len(self.log) and not self.log else self.cursor)
        self.to(self.cursor - GAP + TAIL)
        (HERE / "timeline").mkdir(exist_ok=True)
        (HERE / f"timeline/{self.N:02d}.json").write_text(json.dumps(dict(total=self.now(), clips=self.log), indent=1))
        super().tear_down()
    # ---- hide and show parts of the slide
    def hide(self, x, y, w, h, fill=None):
        r = Rectangle(width=w * K, height=h * K, stroke_width=0, fill_color=fill or self.PAPER, fill_opacity=1).move_to(P(x + w / 2, y + h / 2)); self.add(r); return r
    def show(self, *covers, t=0.5): self.p(*[FadeOut(c) for c in covers], t=t)
    def wipe(self, c, t=0.9):
        """Reveal from left to right."""
        e = c.copy().stretch(0.001, 0, about_edge=RIGHT); self.p(Transform(c, e), t=t); self.remove(c)
    def out(self, *m, t=0.4): self.p(*[FadeOut(x) for x in m], t=t)
    def draw(self, *m, t=0.6, lag=0.0): self.p(LaggedStart(*[Create(x) if not isinstance(x, Text) else FadeIn(x) for x in m], lag_ratio=lag) if lag else AnimationGroup(*[Create(x) if not isinstance(x, Text) else FadeIn(x) for x in m]), t=t)
    def pop(self, *m, t=0.5, lag=0.0, shift=None):
        a = [FadeIn(x, shift=shift) if shift is not None else FadeIn(x, scale=0.7) for x in m]
        self.p(LaggedStart(*a, lag_ratio=lag) if lag else AnimationGroup(*a), t=t)

class Chart:
    """The inner plot of a column chart on the slide, with a cover for each group of bars."""
    def __init__(s, sc, frame, bx, ncat, lo, hi, unit, gap, overlap=-8, nser=1):
        fx, fy, fw, fh = frame; s.sc, s.n, s.lo, s.hi, s.unit, s.nser = sc, ncat, lo, hi, unit, nser
        s.x, s.y, s.w, s.h = fx + fw * bx[0], fy + fh * bx[1], fw * bx[2], fh * bx[3]
        s.slot = s.w / ncat; s.o = overlap / 100; s.g = gap / 100
        s.bw = s.slot / (nser - (nser - 1) * s.o + s.g); s.c = {}
    def Y(s, v): return s.y + s.h * (s.hi - v) / (s.hi - s.lo)
    def X(s, i, j=0): return s.x + s.slot * i + s.bw * (s.g / 2 + j * (1 - s.o))      # left edge of bar j of group i
    def cover(s, split=False):
        top, bot = s.y - .25, (s.Y(0) - .012 if s.lo == 0 else s.y + s.h + .03)
        for i in range(s.n):
            for j in (range(s.nser) if split else [0]):
                m = s.nser if split else 1; x0, w = s.x + s.slot * (i + j / m), s.slot / m
                r = Rectangle(width=w * K + .003, height=(bot - top) * K, stroke_width=0, fill_color=BGC, fill_opacity=1).move_to(P(x0 + w / 2, (top + bot) / 2))
                ls = [line(x0, s.Y(v), x0 + w, s.Y(v), RULE if v == 0 else GRID, 1.1) for v in np.arange(s.lo, s.hi + 1e-9, s.unit) if not (v == 0 and s.lo == 0)]
                s.c[i, j] = VGroup(r, *ls); s.sc.add(s.c[i, j])
    def grow(s, *bars, key=None, t=0.8):
        """bars: (group, series, value, colour). Grow them, then uncover the slide's own bars."""
        R, A = [], []
        for i, j, v, c in bars:
            a, b = sorted((s.Y(v), s.Y(0))); r = Rectangle(width=s.bw * K, height=max(b - a, .01) * K, stroke_width=0, fill_color=c, fill_opacity=1).move_to(P(s.X(i, j) + s.bw / 2, (a + b) / 2))
            z = r.copy().stretch(0.002, 1, about_edge=DOWN if v >= 0 else UP); s.sc.add(z); R.append(z); A.append(Transform(z, r))
        s.sc.p(*A, t=t)
        ks = {k for k in (key if key is not None else [(i, j if (i, 1) in s.c else 0) for i, j, _, _ in bars])}
        s.sc.p(*[FadeOut(s.c[k]) for k in ks], t=0.25); s.sc.remove(*R)

import csv, json, math, pathlib, sys

REPO = pathlib.Path(sys.argv[1])
OUT = pathlib.Path(sys.argv[2])  # .../deck/project/slides
OUT.mkdir(parents=True, exist_ok=True)

full = json.load(open(REPO / "results/llm_full_mul.json"))
syn = json.load(open(REPO / "results/synthetic.json"))["matched_metrics"]
pilot = json.load(open(REPO / "results/llm_pilot.json"))
def qwen(v):
    rows = list(csv.DictReader(open(REPO / f"lm_studio_qwen_experiments/results/qwen/{v}/curve.csv")))
    return [float(r["accuracy"]) for r in rows], [float(r["oracle_accuracy"]) for r in rows]

INK, ORANGE, BLUE, GRID = "#14213D", "#E07A2F", "#1F4E9C", "#D5D2C8"

def chart(Ns, series, W, H, ylo, yhi, yticks, label_w=230, band=None, end_labels=True):
    """series: list of (values, color, dashed, label). Returns html for a pinned chart div."""
    YL = 80
    pad = 24
    n = len(Ns)
    xs = [pad + i * (W - 2 * pad) / (n - 1) for i in range(n)]
    def y(v): return (H - 12) - (v - ylo) / (yhi - ylo) * (H - 24)
    parts = []
    for t in yticks:
        parts.append(f'<line x1="0" y1="{y(t):.1f}" x2="{W}" y2="{y(t):.1f}" stroke="{GRID}" stroke-width="2"/>')
    if band:
        lo, hi, col = band
        pts = [f"{xs[i]:.1f},{y(hi[i]):.1f}" for i in range(n)] + [f"{xs[i]:.1f},{y(lo[i]):.1f}" for i in reversed(range(n))]
        parts.append(f'<polygon points="{" ".join(pts)}" fill="{col}" opacity="0.35"/>')
    for vals, col, dashed, lab in series:
        pts = " ".join(f"{xs[i]:.1f},{y(v):.1f}" for i, v in enumerate(vals))
        dash = ' stroke-dasharray="18 10"' if dashed else ""
        parts.append(f'<polyline fill="none" stroke="{col}" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"{dash} points="{pts}"/>')
        for i, v in enumerate(vals):
            parts.append(f'<circle cx="{xs[i]:.1f}" cy="{y(v):.1f}" r="7" fill="{col}"/>')
    alt = "; ".join(f"{lab}: " + ", ".join(f"N={N} {v:.3f}" for N, v in zip(Ns, vals)) for vals, _, _, lab in series)
    svg = f'<svg aria-label="Accuracy against N. {alt}" width="{W}" height="{H}" viewBox="0 0 {W} {H}">' + "".join(parts) + "</svg>"
    html = [f'<div class="chart2" style="width:{YL + W + (label_w + 16 if end_labels else 0)}px; height:{H + 44}px">',
            f'<div class="plot" style="left:{YL}px; top:0px; width:{W}px; height:{H}px">{svg}</div>']
    for t in yticks:
        html.append(f'<p class="yt" style="left:0px; top:{y(t) - 16:.0f}px">{t:.2f}</p>'.replace("0.00", "0").replace("1.00", "1.0"))
    for i, N in enumerate(Ns):
        html.append(f'<p class="xt" style="left:{YL + xs[i] - 40:.0f}px; top:{H + 6}px">{N}</p>')
    if end_labels:
        ends = sorted([(y(vals[-1]), lab, col, vals[-1]) for vals, col, _, lab in series])
        placed = []
        for yy, lab, col, v in ends:
            yy = max(yy, placed[-1] + 36) if placed else yy
            placed.append(yy)
            html.append(f'<p class="el" style="left:{YL + W + 16}px; top:{yy - 16:.0f}px; width:{label_w}px; color:{col if col != "#9DB4DE" else INK}">{lab} {v:.2f}</p>')
    html.append("</div>")
    return "\n".join(html)

N7 = [1, 2, 4, 8, 16, 32, 64]
slides = {}

# T1. Theory: large N samples the top of the score distribution
eps = 0.02
reach = [1 - (1 - eps) ** n for n in N7]
slides["t-model"] = f'''<section id="t-model">
<p class="eyebrow">THEORY · ONE PROMPT, N INDEPENDENT ANSWERS</p>
<h2>Large N picks from the verifier’s top scores</h2>
<div class="row">
<div class="col">
<p class="lead">Score levels s<sub>1</sub> &lt; … &lt; s<sub>K</sub>. m<sub>j</sub> = P(correct | score s<sub>j</sub>), F<sub>j</sub> = P(score ≤ s<sub>j</sub>).</p>
<p class="callout">A(N) = Σ<sub>j</sub> m<sub>j</sub> (F<sub>j</sub><sup>N</sup> − F<sub>j−1</sub><sup>N</sup>)</p>
<ul class="list">
<li>A(1) is the generator’s base accuracy.</li>
<li>As N → ∞, A(N) → m<sub>K</sub>, correctness at the top score level.</li>
<li>m rising with score: A(N) only rises. m dipping at the top: A(N) rises, peaks once, then falls.</li>
</ul>
</div>
<div class="mini">
<h3>Chance the top 2% of scores is in the sample</h3>
{chart(N7, [(reach, ORANGE, False, "1 − 0.98^N")], 640, 420, 0.0, 1.0, [0.0, 0.25, 0.5, 0.75, 1.0], end_labels=False)}
<p class="note">1 − 0.98<sup>N</sup>: 2% at N = 1, 15% at 8, 73% at 64</p>
</div>
</div>
<aside>Increment: A(N+1) − A(N) = Σ_{{j&lt;K}} (m_{{j+1}} − m_j) F_j^N (1 − F_j). Its sign changes in N are at most the sign changes of m_{{j+1}} − m_j (Descartes rule for sums of exponentials), checked on 2000 random verifiers; the written proof is still to do.</aside>
</section>'''

# T2. Theory: why global metrics miss it
hz = json.load(open(REPO / "results/synthetic.json"))["horizon"]
rows = "".join(f'<tr><td>{float(e)*100:g}%</td><td>{v["ece_shift"]:.3f}</td><td>{v["loss_at_N64"]:.2f}</td></tr>' for e, v in hz.items())
slides["t-metrics"] = f'''<section id="t-metrics" class="alt">
<p class="eyebrow">THEORY · WHY THE USUAL METRICS MISS IT</p>
<h2>Global metrics can’t see the top tail</h2>
<div class="row">
<div class="col">
<p class="lead">Lower P(correct) by 0.6 on the top ε of scores:</p>
<table>
<tr><th>ε (share of scores)</th><th>ECE change</th><th>Best-of-N loss at N = 64</th></tr>
{rows}
</table>
<p class="note2">Loss = δ(1 − (1 − ε)<sup>N</sup>): invisible while N ≪ 1/ε, fully paid once N ≫ 1/ε.</p>
</div>
<div class="col">
<div class="card"><h3>AUROC</h3><p class="txt">P(a random correct answer outscores a random wrong one). N = 2 is one such comparison, so A(2) = π² + 2π(1 − π)·AUROC. Beyond N = 2 it does not fix A(N).</p></div>
<div class="card"><h3>Brier and ECE</h3><p class="txt">Averages weighted by how often each score occurs. A flaw on 1% of scores moves them about 1%, but at large N that 1% decides the pick.</p></div>
</div>
</div>
</section>'''

# 1. Synthetic matched metrics
tf = [syn["A_tail_flawed"][str(n)] for n in N7]
mo = [syn["A_monotone"][str(n)] for n in N7]
m1, m2 = syn["tail_flawed"], syn["monotone"]
slides["r-synth"] = f'''<section id="r-synth">
<p class="eyebrow">SYNTHETIC · BEST-OF-N ACCURACY VS N</p>
<h2>Same global metrics, opposite curves</h2>
<div class="row">
{chart(N7, [(mo, BLUE, False, "Monotone"), (tf, ORANGE, True, "Tail-flawed")], 900, 560, 0.40, 0.70, [0.4, 0.5, 0.6, 0.7])}
<div class="side">
<table>
<tr><th style="width:44%">Metric</th><th>Both verifiers</th></tr>
<tr><td>Base acc.</td><td>{m1["base_accuracy"]:.3f}</td></tr>
<tr><td>AUROC</td><td>{m1["auroc"]:.3f}</td></tr>
<tr><td>ECE</td><td>{m1["ece"]:.3f}</td></tr>
<tr><td>Brier</td><td>{m1["brier"]:.3f}</td></tr>
</table>
<p class="note">Equal to 10⁻⁹. The tail-flawed verifier is right only 30% of the time on its top 2% of scores: it peaks at N = {syn["best_budget_tail_flawed"]} and ends below its own N = 1.</p>
</div>
</div>
</section>'''

# 2. Gemini votes, all 85
cols = {"1": ORANGE, "2": "#9DB4DE", "3": "#5A82C9", "5": BLUE}
ser = [(full[f"{k}_votes"]["all"]["bon_accuracy"], cols[k], k == "1", f"{k} vote{'s' if k != '1' else ''}") for k in ["1", "2", "3", "5"]]
mt = [full[f"{k}_votes"]["all"]["problems_where_top_score_is_wrong"] for k in ["1", "2", "3", "5"]]
slides["r-votes"] = f'''<section id="r-votes" class="alt">
<p class="eyebrow">GEMINI FLASH · 85 MULTIPLICATION PROBLEMS × 64 ANSWERS</p>
<h2>More verifier votes lift the ceiling</h2>
<div class="row">
{chart(N7, ser, 900, 560, 0.45, 0.85, [0.5, 0.6, 0.7, 0.8])}
<div class="side">
<div class="stat"><p class="num">58% → 81%</p><p class="note">Accuracy at N = 64, 1 vote vs 5 votes, same answers</p></div>
<div class="stat"><p class="num">{mt[0]} → {mt[3]}</p><p class="note">Problems whose top score level is mostly wrong (m<sub>top</sub> &lt; 0.5): {", ".join(map(str, mt))} for 1, 2, 3, 5 votes</p></div>
<p class="note">Curves flatten by N ≈ 16. Small dips at 64 are not significant: 95% CIs include 0.</p>
</div>
</div>
</section>'''

# 3. By difficulty, 1 vs 5 votes
small = []
for g in ["5 digits", "6 digits", "7 digits"]:
    a1, a5 = full["1_votes"][g]["bon_accuracy"], full["5_votes"][g]["bon_accuracy"]
    p = full["1_votes"][g]["problems"]
    small.append(f'''<div class="mini">
<h3>{g} <span class="muted">({p} problems)</span></h3>
{chart(N7, [(a1, ORANGE, True, "1 vote"), (a5, BLUE, False, "5 votes")], 400, 400, 0.0, 1.0, [0.0, 0.25, 0.5, 0.75, 1.0], end_labels=False)}
<p class="note">N = 64: <b>{a1[-1]:.2f}</b> → <b>{a5[-1]:.2f}</b></p>
</div>''')
slides["r-digits"] = f'''<section id="r-digits">
<p class="eyebrow">GEMINI FLASH · BY DIFFICULTY</p>
<h2>Harder problems gain most from a better verifier</h2>
<div class="legend2"><div class="key"><div class="swatch o"></div><p>1 vote (dashed)</p></div><div class="key"><div class="swatch b"></div><p>5 votes</p></div></div>
<div class="minis">
{"".join(small)}
</div>
</section>'''

# 4. Pilot
N5 = pilot["N"]
lo = [c[0] for c in pilot["bon_accuracy_ci95"]]; hi = [c[1] for c in pilot["bon_accuracy_ci95"]]
slides["r-pilot"] = f'''<section id="r-pilot" class="alt">
<p class="eyebrow">GEMINI PILOT · 24 PROBLEMS × 16 ANSWERS · 5 VOTES</p>
<h2>Predict per problem, not pooled</h2>
<div class="row">
{chart(N5, [(pilot["bon_accuracy"], INK, False, "Measured"), (pilot["predicted_within_prompt"], BLUE, True, "Per-problem"), (pilot["predicted_pooled"], ORANGE, True, "Pooled")], 900, 560, 0.4, 1.0, [0.4, 0.6, 0.8, 1.0], band=(lo, hi, "#8A94A6"))}
<div class="side">
<p class="note">Predictions use only N = 1 score and correctness data. Grey band: 95% CI of the measured curve.</p>
<div class="stat"><p class="num">−0.05</p><p class="note">Per-problem prediction error at N = 16</p></div>
<div class="stat"><p class="num">+0.10</p><p class="note">Pooled prediction error at N = 16: it mixes problem difficulty into the score</p></div>
</div>
</div>
</section>'''

# 5. Qwen
pa, orc = qwen("plausibility")
ma, _ = qwen("modular_control")
slides["r-qwen"] = f'''<section id="r-qwen">
<p class="eyebrow">QWEN 3.5 9B · 240 QUESTIONS × 64 ANSWERS · HEURISTIC VERIFIERS</p>
<h2>A second generator keeps climbing to N = 64</h2>
<div class="row">
{chart(N7, [(orc, "#8A94A6", True, "Any correct"), (pa, BLUE, False, "Plausibility"), (ma, ORANGE, False, "Remainder")], 900, 560, 0.0, 0.35, [0.0, 0.1, 0.2, 0.3])}
<div class="side">
<div class="stat"><p class="num">4% → 28%</p><p class="note">Accuracy from N = 1 to 64, both verifiers</p></div>
<p class="note">Grey: share of questions with at least one correct answer in the sample, the ceiling for any verifier. At 64 the verifier picks it on 67 of 78 such questions.</p>
<p class="note">From 32 to 64: 12 correct picks gained, 3 lost to a higher-scoring wrong answer.</p>
</div>
</div>
</section>'''

for k, v in slides.items():
    (OUT / f"{k}.html").write_text(v + "\n")
print(list(slides))

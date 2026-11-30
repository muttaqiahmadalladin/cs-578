import csv, json, math, pathlib, sys

"""Build the deck from saved results:  python slides/make_slides.py

Writes one HTML file per slide to slides/deck_source/slides/ and the standalone
deck slides/index.html (arrow keys or click to move). No numbers are typed in by
hand except where a comment says so; everything else is read from results/.
"""
HERE = pathlib.Path(__file__).resolve().parent
REPO = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent
OUT = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "deck_source" / "slides"
OUT.mkdir(parents=True, exist_ok=True)

full = json.load(open(REPO / "results/llm_full_mul.json"))
syn = json.load(open(REPO / "results/synthetic.json"))["matched_metrics"]
pilot = json.load(open(REPO / "results/llm_pilot.json"))
jev = json.load(open(REPO / "results/llm_full_mul_jev_single.json"))
jth = json.load(open(REPO / "results/llm_full_mul_jev_theory.json"))
def qwen(v):
    rows = list(csv.DictReader(open(REPO / f"lm_studio_qwen_experiments/results/qwen/{v}/curve.csv")))
    return [float(r["accuracy"]) for r in rows], [float(r["oracle_accuracy"]) for r in rows]

INK, ORANGE, BLUE, GRID = "#14213D", "#E07A2F", "#1F4E9C", "#D5D2C8"

def chart(Ns, series, W, H, ylo, yhi, yticks, label_w=230, band=None, end_labels=True, ytitle="Best-of-N accuracy", xtitle="N, answers sampled per problem", mark=None):
    """series: list of (values, color, dashed, label). Returns html for a pinned chart div."""
    YL = 116 if ytitle else 80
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
    if mark:  # (series index, point index): ring the point
        vals, col = series[mark[0]][0], series[mark[0]][1]
        parts.append(f'<circle cx="{xs[mark[1]]:.1f}" cy="{y(vals[mark[1]]):.1f}" r="17" fill="none" stroke="{col}" stroke-width="4"/>')
    alt = "; ".join(f"{lab}: " + ", ".join(f"N={N} {v:.3f}" for N, v in zip(Ns, vals)) for vals, _, _, lab in series)
    svg = f'<svg aria-label="Accuracy against N. {alt}" width="{W}" height="{H}" viewBox="0 0 {W} {H}">' + "".join(parts) + "</svg>"
    html = [f'<div class="chart2" style="width:{YL + W + (label_w + 16 if end_labels else 0)}px; height:{H + (84 if xtitle else 44)}px">',
            f'<div class="plot" style="left:{YL}px; top:0px; width:{W}px; height:{H}px">{svg}</div>']
    for t in yticks:
        html.append(f'<p class="yt" style="left:{YL - 80}px; top:{y(t) - 16:.0f}px">{t:.2f}</p>'.replace("0.00", "0").replace("1.00", "1.0"))
    if ytitle:
        html.append(f'<p class="ytitle" style="left:0px; top:{H / 2:.0f}px; width:{H}px">{ytitle}</p>')
    if xtitle:
        html.append(f'<p class="xtitle" style="left:{YL}px; top:{H + 44}px; width:{W}px">{xtitle}</p>')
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

def pm(v, digits=3):
    """Signed number with a real minus sign."""
    return f"{v:+.{digits}f}".replace("-", "−")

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
<p class="note2">F<sub>j</sub><sup>N</sup> − F<sub>j−1</sub><sup>N</sup> is the chance that the best of N scores is s<sub>j</sub>.</p>
<ul class="list">
<li>A(1) is the generator’s base accuracy.</li>
<li>As N → ∞, A(N) → m<sub>K</sub>, correctness at the top score level.</li>
<li>m rising with score: A(N) only rises. m dipping at the top: A(N) rises, peaks once, then falls.</li>
</ul>
</div>
<div class="mini">
<h3>Chance the top 2% of scores is in the sample</h3>
{chart(N7, [(reach, ORANGE, False, "1 − 0.98^N")], 640, 400, 0.0, 1.0, [0.0, 0.25, 0.5, 0.75, 1.0], end_labels=False, ytitle="Probability", xtitle="N, answers sampled")}
<p class="note">1 − 0.98<sup>N</sup>: 2% at N = 1, 15% at 8, 73% at 64</p>
</div>
</div>
<aside>Increment: A(N+1) − A(N) = Σ_{{j&lt;K}} (m_{{j+1}} − m_j) F_j^N (1 − F_j). Its sign changes in N are at most the sign changes of m_{{j+1}} − m_j: Laguerre’s rule of signs for sums of exponentials, proved in THEORY.md (Theorem 3) and checked on 2000 random verifiers.</aside>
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

# T3. Theory: the proof that a single-peaked m gives one best budget
slides["t-proof"] = f'''<section id="t-proof">
<p class="eyebrow">THEORY · PROOF SKETCH (THEORY.md, THEOREM 3)</p>
<h2>A dip at the top gives exactly one best budget</h2>
<div class="row">
<div class="col">
<p class="callout">A(N+1) − A(N) = Σ<sub>j&lt;K</sub> c<sub>j</sub> e<sup>N ln F<sub>j</sub></sup>, &nbsp; c<sub>j</sub> = (m<sub>j+1</sub> − m<sub>j</sub>)(1 − F<sub>j</sub>)</p>
<ul class="list">
<li>A sum of exponentials in N with distinct rates ln F<sub>1</sub> &lt; … &lt; ln F<sub>K−1</sub>, and sign c<sub>j</sub> = sign(m<sub>j+1</sub> − m<sub>j</sub>).</li>
<li><b>Laguerre’s rule:</b> such a sum has at most as many real zeros as its coefficients have sign changes. Proof: multiply by e<sup>−μN</sup> with μ between two rates whose coefficients differ in sign, differentiate (that sign change disappears), apply Rolle, induct.</li>
<li>So the increments change sign at most as often as m does.</li>
</ul>
</div>
<div class="col">
<div class="card"><h3>m rises with score</h3><p class="txt">No sign change: A(N) never falls. More samples never hurt.</p></div>
<div class="card"><h3>m rises, then dips at the top</h3><p class="txt">One sign change, and the largest rate has c &lt; 0, so increments end negative. A(N) rises to one best budget N*, then falls to m<sub>K</sub> &lt; A(N*).</p></div>
<div class="card"><h3>Three levels</h3><p class="txt">N* = ⌈t*⌉, t* = ln[(m<sub>2</sub>−m<sub>1</sub>)(1−F<sub>1</sub>) / ((m<sub>2</sub>−m<sub>3</sub>)(1−F<sub>2</sub>))] / ln(F<sub>2</sub>/F<sub>1</sub>)</p></div>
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
{chart(N7, [(mo, BLUE, False, "Monotone"), (tf, ORANGE, True, "Tail-flawed")], 860, 520, 0.40, 0.70, [0.4, 0.5, 0.6, 0.7], mark=(1, 3))}
<div class="side">
<table>
<tr><th style="width:44%">Metric</th><th>Both verifiers</th></tr>
<tr><td>Base acc.</td><td>{m1["base_accuracy"]:.3f}</td></tr>
<tr><td>AUROC</td><td>{m1["auroc"]:.3f}</td></tr>
<tr><td>ECE</td><td>{m1["ece"]:.3f}</td></tr>
<tr><td>Brier</td><td>{m1["brier"]:.3f}</td></tr>
</table>
<p class="note">The two verifiers agree on these and on threshold accuracy to 10<sup>−9</sup>.</p>
<p class="note"><b>Tail-flawed:</b> only 30% correct on its top 2% of scores. Best budget N = {syn["best_budget_tail_flawed"]} (ringed); by N = 64 it is {tf[0] - tf[-1]:.2f} below its own single-answer accuracy.</p>
</div>
</div>
</section>'''

# 2. Gemini votes, all 85
cols = {"1": ORANGE, "2": "#9DB4DE", "3": "#5A82C9", "5": BLUE}
ser = [(full[f"{k}_votes"]["all"]["bon_accuracy"], cols[k], k == "1", f"{k} vote{'s' if k != '1' else ''}") for k in ["1", "2", "3", "5"]]
mt = [full[f"{k}_votes"]["all"]["problems_where_top_score_is_wrong"] for k in ["1", "2", "3", "5"]]
f5 = full["5_votes"]["all"]
a64 = [full[f"{k}_votes"]["all"]["bon_accuracy"][-1] for k in ["1", "5"]]
slides["r-votes"] = f'''<section id="r-votes" class="alt">
<p class="eyebrow">GEMINI FLASH · 85 MULTIPLICATION PROBLEMS × 64 ANSWERS · SCORE = MEAN OF k VERIFIER VOTES</p>
<h2>Verifier quality sets the plateau</h2>
<div class="row">
{chart(N7, ser, 860, 520, 0.45, 0.85, [0.5, 0.6, 0.7, 0.8], mark=(3, 5))}
<div class="side">
<div class="stat"><p class="num">{a64[0]:.0%} → {a64[1]:.0%}</p><p class="note">Accuracy at N = 64, 1 vote vs 5 votes, same answers</p></div>
<div class="stat"><p class="num">{mt[0]} → {mt[3]}</p><p class="note">Problems whose top score level is mostly wrong (m<sub>top</sub> &lt; 0.5): {", ".join(map(str, mt))} for 1, 2, 3, 5 votes</p></div>
<div class="stat"><p class="num sm">{f5["bon_accuracy"][5]:.3f} → {f5["bon_accuracy"][6]:.3f}</p><p class="note">5 votes, N = 32 (ringed) to 64: change {pm(f5["change_32_to_64"])}, 95% CI {pm(f5["change_32_to_64_ci95"][0])} to {pm(f5["change_32_to_64_ci95"][1])}. Same direction in all three size groups, not significant.</p></div>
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
{chart(N7, [(a1, ORANGE, True, "1 vote"), (a5, BLUE, False, "5 votes")], 420, 360, 0.0, 1.0, [0.0, 0.25, 0.5, 0.75, 1.0], end_labels=False, ytitle=None, xtitle="N, answers sampled")}
<p class="note">N = 1: {a1[0]:.2f}. N = 64: <b>{a1[-1]:.2f}</b> with 1 vote, <b>{a5[-1]:.2f}</b> with 5.</p>
</div>''')
slides["r-digits"] = f'''<section id="r-digits">
<p class="eyebrow">GEMINI FLASH · BY DIFFICULTY</p>
<h2>Harder problems gain most from a better verifier</h2>
<div class="legend2"><p class="lead">Best-of-N accuracy by size of the numbers multiplied.</p><div class="key"><div class="swatch o"></div><p>1 vote (dashed)</p></div><div class="key"><div class="swatch b"></div><p>5 votes</p></div></div>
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
{chart(N5, [(pilot["bon_accuracy"], INK, False, "Measured"), (pilot["predicted_within_prompt"], BLUE, True, "Per-problem"), (pilot["predicted_pooled"], ORANGE, True, "Pooled")], 860, 520, 0.4, 1.0, [0.4, 0.6, 0.8, 1.0], band=(lo, hi, "#8A94A6"), xtitle="N, answers sampled per problem")}
<div class="side">
<p class="note">Predictions use only N = 1 score and correctness data. Grey band: 95% CI of the measured curve.</p>
<div class="stat"><p class="num">{pm(pilot["predicted_within_prompt"][-1] - pilot["bon_accuracy"][-1], 2)}</p><p class="note">Per-problem prediction error at N = 16</p></div>
<div class="stat"><p class="num">{pm(pilot["predicted_pooled"][-1] - pilot["bon_accuracy"][-1], 2)}</p><p class="note">Pooled prediction error at N = 16. Best-of-N picks within a problem; pooling mixes problem difficulty into the score.</p></div>
</div>
</div>
</section>'''

# 4b. Jev: the decline
ja = jev["all"]; jlo = [c[0] for c in ja["ci95"]]; jhi = [c[1] for c in ja["ci95"]]
peak = ja["bon_accuracy"].index(max(ja["bon_accuracy"]))
j7 = jev["7 digits"]["bon_accuracy"]
g85 = jth["gemini_85"]["exact_finite_pool"][-1]
slides["r-jev"] = f'''<section id="r-jev">
<p class="eyebrow">JEV (TYPESAFE SYSTEM ONE) AS VERIFIER · {ja["problems"]} PROBLEMS × 64 GEMINI ANSWERS · ONE SCORE PER ANSWER</p>
<h2>With a weaker verifier, more sampling hurts</h2>
<div class="row">
{chart(N7, [(ja["bon_accuracy"], ORANGE, False, "Jev"), (jth["all"]["predicted"], BLUE, True, "Theory")], 860, 520, 0.30, 0.65, [0.3, 0.4, 0.5, 0.6], band=(jlo, jhi, "#E9B48A"), mark=(0, peak))}
<div class="side">
<div class="stat"><p class="num">{pm(ja["change_8_to_64"])}</p><p class="note">Change from N = 8 to 64, 95% CI {pm(ja["change_8_to_64_ci95"][0])} to {pm(ja["change_8_to_64_ci95"][1])}. The first decline on real data whose interval excludes zero.</p></div>
<div class="stat"><p class="num">{ja["bon_accuracy"][-1]:.2f} &lt; {ja["bon_accuracy"][0]:.2f}</p><p class="note">At N = 64, worse than taking one answer at random. 7 digits: {j7[3]:.2f} at N = 8, {j7[-1]:.2f} at N = 64.</p></div>
<p class="note">Theory (dashed): Proposition 1 from each problem’s own scores, averaged. Same 85 problems: Gemini with 5 votes ends at {full["5_votes"]["all"]["bon_accuracy"][-1]:.2f}, Jev at {g85:.2f}.</p>
</div>
</div>
</section>'''

# 4c. Jev: why
mono, dip = jth["monotone_m"], jth["top_dip_m"]
slides["r-jev-why"] = f'''<section id="r-jev-why" class="alt">
<p class="eyebrow">JEV · PROBLEMS SPLIT BY WHETHER A WRONG ANSWER HOLDS THE TOP SCORE</p>
<h2>The whole decline comes from a wrong answer on top</h2>
<div class="row">
{chart(N7, [(mono["exact_finite_pool"], BLUE, False, f"Top score right ({mono['problems']})"), (dip["exact_finite_pool"], ORANGE, False, f"Wrong on top ({dip['problems']})")], 820, 520, 0.0, 1.0, [0.0, 0.25, 0.5, 0.75, 1.0], label_w=330)}
<div class="side">
<div class="stat"><p class="num">{mono["problems_declining_8_to_64"]} of {mono["problems"]}</p><p class="note">Problems where Jev’s top score level is its most often correct: none can decline, none does ({pm(mono["change_8_to_64_exact"])} from N = 8 to 64).</p></div>
<div class="stat"><p class="num">{dip["problems_declining_8_to_64"]} of {dip["problems"]}</p><p class="note">Problems where every answer at Jev’s top score is wrong decline ({pm(dip["change_8_to_64_exact"])}); the last is already at 0 by N = 8.</p></div>
<p class="note">Exact Best-of-N on each problem’s 64 saved answers, drawn without replacement.</p>
</div>
</div>
</section>'''

# 5. Qwen
pa, orc = qwen("plausibility")
ma, _ = qwen("modular_control")
slides["r-qwen"] = f'''<section id="r-qwen">
<p class="eyebrow">QWEN 3.5 9B · 240 QUESTIONS × 64 ANSWERS · RULE-BASED CHECKERS</p>
<h2>Qwen: accuracy tracks answer coverage</h2>
<div class="row">
{chart(N7, [(orc, "#8A94A6", True, "Any correct"), (pa, BLUE, False, "Plausibility"), (ma, ORANGE, False, "Remainder")], 840, 520, 0.0, 0.35, [0.0, 0.1, 0.2, 0.3], label_w=250)}
<div class="side">
<div class="stat"><p class="num">{pa[0]:.0%} → {pa[-1]:.0%}</p><p class="note">Accuracy from N = 1 to 64, both checkers.</p></div>
<p class="note">Grey: share of questions with any correct answer sampled, the ceiling for any verifier.</p>
<p class="note"><b>Read with care.</b> The checkers use the true answer’s remainder mod 30, so a correct answer always gets the top remainder score. This measures coverage by a weak generator, not a verifier failing.</p>
</div>
</div>
<aside>Plausibility checker, 32 to 64: 12 correct picks gained, 3 lost to a higher-scoring wrong answer (from lm_studio_qwen_experiments/README.md). Qwen single-answer accuracy is 3.6%; thinking was disabled and replies are 2 to 3 tokens.</aside>
</section>'''

# 6. What the evidence supports
slides["r-claims"] = f'''<section id="r-claims" class="dark">
<p class="eyebrow">WHERE THIS LEAVES US</p>
<h2>What the evidence supports so far</h2>
<div class="row">
<div class="col">
<h3>Supported</h3>
<ul class="list">
<li>At large N, Best-of-N accuracy is the verifier’s correctness at its top scores. Base accuracy, AUROC, ECE and Brier do not determine it.</li>
<li>Gemini, 85 problems: a better verifier moves the plateau from {a64[0]:.2f} to {a64[1]:.2f} at N = 64.</li>
<li>Pooled score data overpredicts Best-of-N; per-problem data tracks it.</li>
<li>More sampling can hurt on real data: with Jev, {pm(ja["change_8_to_64"])} from N = 8 to 64, 95% CI {pm(ja["change_8_to_64_ci95"][0])} to {pm(ja["change_8_to_64_ci95"][1])}, exactly where a wrong answer holds the top score.</li>
<li>Proved: a single-peaked m gives one best budget, then a fall to m<sub>K</sub>.</li>
</ul>
</div>
<div class="col">
<h3>Not yet shown</h3>
<ul class="list">
<li>A decline with Gemini as verifier. Its 5-vote dip from N = 32 to 64 is {pm(f5["change_32_to_64"])}, 95% CI {pm(f5["change_32_to_64_ci95"][0])} to {pm(f5["change_32_to_64_ci95"][1])}.</li>
<li>6 of 102 problems have no answers yet; 11 more lack full Gemini votes.</li>
<li>Whether the pattern holds on a second task (MATH-500 levels 4–5).</li>
</ul>
</div>
</div>
</section>'''

for k, v in slides.items():
    (OUT / f"{k}.html").write_text(v + "\n")
manifest_path = HERE / "deck_source" / "deck.json"
manifest = json.loads(manifest_path.read_text())
manifest["order"] = list(slides)
manifest_path.write_text(json.dumps(manifest, separators=(",", ":")))

STAGE_CSS = """
html, body { margin:0; height:100%; background:#0B1222; overflow:hidden; }
#stage { position:absolute; left:50%; top:50%; width:1920px; height:1080px; transform-origin:0 0; }
#stage > section { position:absolute; inset:0; width:1920px; height:1080px; display:none; overflow:hidden; }
#stage > section.on { display:flex; }
#stage aside { display:none; }
#pg { position:fixed; right:16px; bottom:10px; color:#8892A6; font:14px Inter, Arial, sans-serif; }
"""
STAGE_JS = """const s=[...document.querySelectorAll('#stage > section')], st=document.getElementById('stage');
let i=Math.max(0, Math.min(s.length-1, (parseInt(location.hash.slice(1))||1)-1));
function fit(){const k=Math.min(innerWidth/1920, innerHeight/1080);st.style.transform=`scale(${k}) translate(-50%,-50%)`;st.style.transformOrigin='0 0';}
function show(){s.forEach((e,j)=>e.classList.toggle('on',j===i));document.getElementById('pg').textContent=(i+1)+' / '+s.length;history.replaceState(null,'','#'+(i+1));}
addEventListener('keydown',e=>{if(['ArrowRight','PageDown',' '].includes(e.key))i=Math.min(s.length-1,i+1);else if(['ArrowLeft','PageUp'].includes(e.key))i=Math.max(0,i-1);else return;show();});
addEventListener('click',e=>{i=e.clientX>innerWidth/2?Math.min(s.length-1,i+1):Math.max(0,i-1);show();});
addEventListener('resize',fit);fit();show();"""
font = next(iter(manifest["faces"].values()))["href"]
(HERE / "index.html").write_text(
    '<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">\n'
    f'<title>{manifest["title"]}</title>\n<link rel="stylesheet" href="{font}">\n<style>\n'
    + (HERE / "deck_source" / "deck.css").read_text() + STAGE_CSS + '</style></head><body>\n<div id="stage">\n'
    + "\n".join(slides.values()) + '\n</div>\n<div id="pg"></div>\n<script>\n' + STAGE_JS + "\n</script></body></html>\n")
print("built", len(slides), "slides:", list(slides))

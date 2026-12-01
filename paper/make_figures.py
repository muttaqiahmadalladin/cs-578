"""Figures and tables for the paper, read from results/ and data/.   python paper/make_figures.py

Writes paper/fig_synthetic.pdf, paper/fig_real.pdf and paper/tab_real.tex. No number in the
figures or the table is typed in by hand.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from experiments.jev_theory import finite_pool, jev_scores  # noqa: E402
from experiments.score_priority import load_answers, parse_int  # noqa: E402

OUT = Path(__file__).resolve().parent
R = lambda name: json.load(open(ROOT / "results" / name))
full, jev, jth, syn = R("llm_full_mul.json"), R("llm_full_mul_jev_single.json"), R("llm_full_mul_jev_theory.json"), R("synthetic.json")
N7 = [1, 2, 4, 8, 16, 32, 64]

# Reference palette: categorical blue/orange for identity, the blue ramp for vote count (ordinal).
BLUE, ORANGE, GREY, GREEN = "#2a78d6", "#eb6834", "#8a8984", "#2e8b57"
RAMP = {"1": "#86b6ef", "2": "#5598e7", "3": "#2a78d6", "5": "#184f95"}
INK, INK2 = "#0b0b0b", "#52514e"
plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"], "mathtext.fontset": "stix",
    "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8.5, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": "#e4e3df", "grid.linewidth": 0.6,
    "legend.frameon": False, "legend.fontsize": 7, "lines.linewidth": 1.6, "lines.markersize": 3.6,
})


def setup(ax, ylabel=True):
    ax.set_xscale("log", base=2)
    ax.set_xticks(N7, [str(n) for n in N7])
    ax.minorticks_off()
    ax.set_xlabel("$N$ (answers sampled per problem)")
    if ylabel:
        ax.set_ylabel("Best-of-$N$ accuracy")


def end_label(ax, y, text, color=INK, dy=0.0):
    ax.annotate(text, (64, y), xytext=(4, dy), textcoords="offset points", va="center", fontsize=7, color=color)


# ---------- Figure 1: synthetic ----------
mm = syn["matched_metrics"]
fig, (a, b) = plt.subplots(1, 2, figsize=(5.5, 2.05), gridspec_kw={"wspace": 0.42})
mono = [mm["A_monotone"][str(n)] for n in N7]
tail = [mm["A_tail_flawed"][str(n)] for n in N7]
a.plot(N7, mono, "-o", color=BLUE, label="monotone $m$")
a.plot(N7, tail, "-o", color=ORANGE, label="tail-flawed $m$")
setup(a)
a.set_ylim(0.40, 0.70)
a.set_title("(a) Same base acc., AUROC, ECE, Brier", loc="left")
a.legend(loc="lower left")
eps = sorted((float(e) for e in syn["horizon"]), reverse=True)
Ns = np.arange(1, 65)
ramp = ["#184f95", "#2a78d6", "#5598e7", "#86b6ef"]
for e, c in zip(eps, ramp):
    a_ = 0.6 * (1 - (1 - e) ** Ns)
    b.plot(Ns, a_, color=c, linewidth=1.4)
    end_label(b, a_[-1], f"$\\varepsilon$ = {e:g}", INK2)
setup(b, ylabel=False)
b.set_ylabel("Best-of-$N$ accuracy lost")
b.set_ylim(0, 0.65)
b.set_xlim(1, 64)
b.set_title("(b) Top-$\\varepsilon$ flaw, $\\delta = 0.6$", loc="left")
fig.savefig(OUT / "fig_synthetic.pdf", bbox_inches="tight")

# ---------- Gemini within-problem AUROC by vote count (for the table) ----------
answers = load_answers()
votes = defaultdict(dict)
for line in (ROOT / "data/full_mul/verifications_votes.jsonl").read_text().splitlines():
    r = json.loads(line)
    s = None if "error" in r else parse_int(r["response"])
    if s is not None:
        votes[(r["pid"], r["key"])][int(r["id"].rsplit("_k", 1)[1])] = float(np.clip(s, 0, 100))


def auroc(S, U):
    pos, neg = S[U == 1], S[U == 0]
    if not len(pos) or not len(neg):
        return None
    return float(np.mean(pos[:, None] > neg[None, :]) + 0.5 * np.mean(pos[:, None] == neg[None, :]))


def gemini_auroc(k):
    out = []
    for pid, g in answers.items():
        keys = {key for key, _ in g if key is not None}
        if not all(all(j in votes[(pid, key)] for j in range(5)) for key in keys):
            continue  # the 85 problems with five votes on every answer
        S = np.array([-1.0 if key is None else np.mean([votes[(pid, key)][j] for j in range(k)]) for key, _ in g])
        U = np.array([c for _, c in g], float)
        a_ = auroc(S, U)
        if a_ is not None:
            out.append(a_)
    return float(np.mean(out))


score = jev_scores()
shared85 = set()
for pid, g in answers.items():
    keys = {key for key, _ in g if key is not None}
    if all(all(j in votes[(pid, key)] for j in range(5)) for key in keys):
        shared85.add(pid)
jev85_auroc = []
for pid in shared85:
    g = answers[pid]
    S = np.array([-1.0 if key is None else score[(pid, key)] for key, _ in g])
    a_ = auroc(S, np.array([c for _, c in g], float))
    if a_ is not None:
        jev85_auroc.append(a_)

# ---------- Table: real-data summary on the shared 85 problems ----------
def fmt(x, signed=False):
    return (f"{x:+.3f}" if signed else f"{x:.3f}").replace("-", "$-$").replace("+", "$+$")


def ci(lo, hi):
    return f"[{lo:+.3f}, {hi:+.3f}]".replace("-", "$-$").replace("+", "$+$")


rows = []
for k in ["1", "2", "3", "5"]:
    # Exact finite-pool curves on the 85 problems, with a seeded problem bootstrap (2000 draws).
    Ck, tw = [], 0
    for pid in sorted(shared85):
        g = answers[pid]
        S = np.array([-1.0 if key is None else np.mean([votes[(pid, key)][j] for j in range(int(k))]) for key, _ in g])
        U = np.array([c for _, c in g], float)
        Ck.append([finite_pool(S, U, n) for n in N7])
        tw += U[S == S.max()].mean() < 0.5
    Ck = np.array(Ck)
    A = Ck.mean(0)
    rk = np.random.default_rng(0)
    bk = np.array([Ck[rk.integers(0, len(Ck), len(Ck))].mean(0) for _ in range(2000)])
    best = N7[int(np.argmax(np.round(A, 3)))]  # smallest N reaching the maximum to three decimals
    rows.append((f"Gemini, {k} vote{'s' if k != '1' else ''}", A[0], A[3], A[6], A.max(), best,
                 A[6] - A[3], list(np.percentile(bk[:, 6] - bk[:, 3], [2.5, 97.5])), gemini_auroc(int(k)), tw))
j85 = jth["gemini_85"]["exact_finite_pool"]
# The 85-problem Jev interval is a problem bootstrap like the others (seeded, 2000 draws).
rng = np.random.default_rng(0)
C, top_wrong85 = [], 0
for pid in sorted(shared85):
    g = answers[pid]
    S = np.array([-1.0 if key is None else score[(pid, key)] for key, _ in g])
    U = np.array([c for _, c in g], float)
    C.append([finite_pool(S, U, n) for n in N7])
    top_wrong85 += U[S == S.max()].mean() < 0.5
C = np.array(C)
boot = np.array([C[rng.integers(0, len(C), len(C))].mean(0) for _ in range(2000)])
jci = np.percentile(boot[:, 6] - boot[:, 3], [2.5, 97.5])
rows.append(("Jev (one call)", j85[0], j85[3], j85[6], max(j85), N7[int(np.argmax(j85))],
             j85[6] - j85[3], list(jci), float(np.mean(jev85_auroc)), top_wrong85))

# Jev with five averaged calls: the original pass plus four repeat passes (experiments/jev_votes.py).
from experiments.jev_votes import load_pass  # noqa: E402
jev_passes = [load_pass(v) for v in range(5)]
Ck, tw, au = [], 0, []
for pid in sorted(shared85):
    g = answers[pid]
    S = np.array([-1.0 if key is None else np.mean([p[(pid, key)] for p in jev_passes]) for key, _ in g])
    U = np.array([c for _, c in g], float)
    Ck.append([finite_pool(S, U, n) for n in N7])
    tw += U[S == S.max()].mean() < 0.5
    a_ = auroc(S, U)
    if a_ is not None:
        au.append(a_)
Ck = np.array(Ck)
A = Ck.mean(0)
rk = np.random.default_rng(0)
bk = np.array([Ck[rk.integers(0, len(Ck), len(Ck))].mean(0) for _ in range(2000)])
rows.append(("Jev, 5 calls", A[0], A[3], A[6], A.max(), N7[int(np.argmax(np.round(A, 3)))],
             A[6] - A[3], list(np.percentile(bk[:, 6] - bk[:, 3], [2.5, 97.5])), float(np.mean(au)), tw))

# GPT Luna as verifier of the same Gemini answers (k votes), same 85 problems.
luna_votes = defaultdict(dict)
for line in (ROOT / "data/full_mul/votes_gpt-6-luna.jsonl").read_text().splitlines():
    r = json.loads(line)
    s = None if "error" in r else parse_int(r["response"])
    if s is not None:
        luna_votes[(r["pid"], r["key"])][int(r["id"].rsplit("_k", 1)[1])] = float(np.clip(s, 0, 100))
luna85 = {}
for k in [1, 3, 5]:
    Ck, tw, au = [], 0, []
    for pid in sorted(shared85):
        g = answers[pid]
        S = np.array([-1.0 if key is None else np.mean([luna_votes[(pid, key)][j] for j in range(k)]) for key, _ in g])
        U = np.array([c for _, c in g], float)
        Ck.append([finite_pool(S, U, n) for n in N7])
        tw += U[S == S.max()].mean() < 0.5
        a_ = auroc(S, U)
        if a_ is not None:
            au.append(a_)
    Ck = np.array(Ck)
    A = Ck.mean(0)
    rk = np.random.default_rng(0)
    bk = np.array([Ck[rk.integers(0, len(Ck), len(Ck))].mean(0) for _ in range(2000)])
    luna85[k] = A
    rows.append((f"Luna, {k} vote{'s' if k != 1 else ''}", A[0], A[3], A[6], A.max(), N7[int(np.argmax(np.round(A, 3)))],
                 A[6] - A[3], list(np.percentile(bk[:, 6] - bk[:, 3], [2.5, 97.5])), float(np.mean(au)), tw))

lines = [r"\begin{tabular}{lcccccccc}", r"\toprule",
         r"Verifier & $A(1)$ & $A(8)$ & $A(64)$ & $\max_N A$ & best $N$ & $A(64)-A(8)$ [95\% CI] & AUROC & top wrong \\",
         r"\midrule"]
for name, a1, a8, a64, amax, bn, d, c, au, tw in rows:
    lines.append(f"{name} & {fmt(a1)} & {fmt(a8)} & {fmt(a64)} & {fmt(amax)} & {bn} & {fmt(d, True)} {ci(*c)} & {au:.2f} & {tw} \\\\")
lines += [r"\bottomrule", r"\end{tabular}"]
(OUT / "tab_real.tex").write_text("\n".join(lines) + "\n")

# ---------- Figure 2: real data ----------
fig, (a, b) = plt.subplots(1, 2, figsize=(5.5, 2.15), gridspec_kw={"wspace": 0.42})
for k in ["1", "2", "3", "5"]:
    A = full[f"{k}_votes"]["all"]["bon_accuracy"]
    a.plot(N7, A, "-o", color=RAMP[k], linewidth=1.3)
    end_label(a, A[-1], f"Gemini, {k} vote{'s' if k != '1' else ''}", INK2, dy={"1": -1, "2": 1, "3": 0, "5": 0}[k])
a.plot(N7, j85, "-o", color=ORANGE, linewidth=1.8)
end_label(a, j85[-1], "Jev", INK, dy=1)
a.plot(N7, luna85[5], "-s", color=GREEN, linewidth=1.8)
end_label(a, luna85[5][-1], "Luna, 5 votes", INK, dy=-1)
setup(a)
a.set_ylim(0.35, 0.85)
a.set_xlim(0.85, 64 * 1.08)
a.set_title("(a) Gemini's answers, same 85 problems", loc="left")
mono_g, dip_g = jth["monotone_m"], jth["top_dip_m"]
b.plot(N7, mono_g["exact_finite_pool"], "-o", color=BLUE)
b.plot(N7, dip_g["exact_finite_pool"], "-o", color=ORANGE)
b.plot(N7, jth["all"]["exact_finite_pool"], "--", color=GREY, linewidth=1.2)
end_label(b, mono_g["exact_finite_pool"][-1], f"top level most reliable ({mono_g['problems']})", INK2)
end_label(b, dip_g["exact_finite_pool"][-1], f"only wrong answers on top ({dip_g['problems']})", INK2)
end_label(b, jth["all"]["exact_finite_pool"][-1], f"all ({jth['all']['problems']})", INK2)
setup(b, ylabel=False)
b.set_ylim(0, 1)
b.set_xlim(0.85, 64 * 1.08)
b.set_title("(b) Jev, split by Theorem 1", loc="left")
fig.savefig(OUT / "fig_real.pdf", bbox_inches="tight")

# ---------- GPT Luna as generator: table and figure ----------
N8 = [1, 2, 4, 8, 16, 32, 64, 128]
lg = {"Jev (one call)": R("gpt_luna_mul_jev.json")}
for k in [1, 3, 5]:
    lg[f"Luna, {k} vote{'s' if k != 1 else ''}"] = R(f"gpt_luna_mul_gpt-6-luna_{k}votes.json")
lines = [r"\begin{tabular}{lcccccccc}", r"\toprule",
         r"Verifier & $A(1)$ & $A(8)$ & $A(128)$ & $\max_N A$ & best $N$ & $A(128)-A(8)$ [95\% CI] & AUROC & top all wrong \\",
         r"\midrule"]
for name, res in lg.items():
    r = res["all"]
    A, ch = r["bon_accuracy"], r["change_8_to_128"]
    assert r["N"] == N8
    lines.append(f"{name} & {fmt(A[0])} & {fmt(A[3])} & {fmt(A[7])} & {fmt(max(A))} & {r['best_N']} & "
                 f"{fmt(ch['change'], True)} {ci(*ch['ci95'])} & {r['within_problem_auroc_mean']:.2f} & {r['problems_top_level_all_wrong']} \\\\")
lines += [r"\bottomrule", r"\end{tabular}"]
(OUT / "tab_luna.tex").write_text("\n".join(lines) + "\n")

fig, (a, b) = plt.subplots(1, 2, figsize=(5.5, 2.15), gridspec_kw={"wspace": 0.42})
GRAMP = {1: "#9fd3b4", 3: "#4fae7b", 5: "#1f6b43"}
for k in [1, 3, 5]:
    r = R(f"full_mul_gpt-6-luna_{k}votes.json")["all"]
    a.plot(r["N"], r["bon_accuracy"], "-s", color=GRAMP[k], linewidth=1.5, label=f"Luna, {k} vote{'s' if k != 1 else ''}")
setup(a)
a.legend(loc="lower left", handlelength=1.6)
a.set_ylim(0.36, 0.52)
a.set_xlim(0.85, 64 * 1.15)
a.set_title("(a) Luna verifying Gemini's answers", loc="left")
for name, res in lg.items():
    r = res["all"]
    col = ORANGE if name.startswith("Jev") else GRAMP[int(name.split()[1])]
    b.plot(N8, r["bon_accuracy"], "-o" if name.startswith("Jev") else "-s", color=col, linewidth=1.5,
           label=name.replace(" (one call)", ""))
setup(b, ylabel=False)
b.legend(loc="upper left", handlelength=1.6, ncol=2, columnspacing=1.0)
b.set_ylim(0.25, 0.40)
b.set_xlim(0.85, 128 * 1.15)
b.set_xticks(N8, [str(n) for n in N8])
b.set_title("(b) Luna's own answers, to $N=128$", loc="left")
fig.savefig(OUT / "fig_luna.pdf", bbox_inches="tight")

print("wrote figures and table;", "Jev 85 CI", jci.round(4), "Jev85 AUROC", round(float(np.mean(jev85_auroc)), 3), "top wrong", top_wrong85)

"""Tables for the MATH section, from results/story.json (python -m experiments.story).

    python paper/make_math_table.py      (from the repository root)

Writes paper/tab_loss.tex (ranking, accuracy and the loss split, one call against five, on the
whole pool) and paper/tab_math_curve.tex (accuracy at each budget on the MATH pools).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
S = json.loads((ROOT / "results" / "story.json").read_text())
pc = lambda x: f"{100 * x:.1f}"
sg = lambda x: f"{100 * x:+.1f}"
ci = lambda e: f"${sg(e['mean'])}\\,[{sg(e['ci95'][0])},{sg(e['ci95'][1])}]$"

rows = []
for pool, label, which in (("Multiplication, Gemini's answers", "Multiplication", "all"),
                           ("MATH main, GPT Luna's answers", "MATH", "mixed")):
    s = S[pool]["sets"][which]
    for judge, j in s["judges"].items():
        one, five, d = j["one call"], j["five calls"], j["five minus one"]
        w1, w5 = one["whole_pool"], five["whole_pool"]
        rows.append(" & ".join([
            f"{label} ({s['problems']})", judge,
            f"{one['auroc']['mean']:.3f} $\\to$ {five['auroc']['mean']:.3f}",
            f"{pc(w1['accuracy'])} $\\to$ {pc(w5['accuracy'])}", ci(d["A(max)"]),
            f"{pc(w1['tie_loss'])} $\\to$ {pc(w5['tie_loss'])}",
            f"{pc(w1['outright_loss'])} $\\to$ {pc(w5['outright_loss'])}",
            ci(one["ties_over_distinct_minus_drawn"])]) + " \\\\")
    rows.append("\\midrule")
head = ("Pools & Judge & AUROC & $A(64)$ & Five minus one, $A(64)$ & Tie loss & Outright loss & "
        "Ties over distinct answers \\\\")
(ROOT / "paper" / "tab_loss.tex").write_text(
    "\\begin{tabular}{llrrrrrr}\n\\toprule\n" + head + "\n\\midrule\n" + "\n".join(rows[:-1])
    + "\n\\bottomrule\n\\end{tabular}\n")

s = S["MATH main, GPT Luna's answers"]["sets"]["mixed"]
ns = [str(n) for n in S["MATH main, GPT Luna's answers"]["N"]]
lines = [f"{judge}, {cond} & " + " & ".join(pc(j[cond]["A(N)"][n]) for n in ns) + " \\\\"
         for judge, j in s["judges"].items() for cond in ("one call", "five calls")]
lines.append("\\midrule\nPlurality vote & " + " & " * (len(ns) - 1) + pc(s["plurality_whole_pool"]) + " \\\\")
lines.append("Uniform over distinct answers & " + " & " * (len(ns) - 1) + pc(s["random_distinct_whole_pool"]) + " \\\\")
(ROOT / "paper" / "tab_math_curve.tex").write_text(
    "\\begin{tabular}{l" + "r" * len(ns) + "}\n\\toprule\nSelector & " + " & ".join(f"$N={n}$" for n in ns)
    + " \\\\\n\\midrule\n" + "\n".join(lines) + "\n\\bottomrule\n\\end{tabular}\n")
print((ROOT / "paper" / "tab_loss.tex").read_text(), (ROOT / "paper" / "tab_math_curve.tex").read_text())

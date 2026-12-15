"""Numbers the animations draw, taken from the project's saved ratings. Writes sim.json. No model calls.
Run with the project's Python:  python sim.py "<path to the cs-578 repository>" """
import sys, json, os
from pathlib import Path
repo = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(repo)); os.chdir(repo)
import numpy as np
from experiments.kaxis import data as kd
out = {}
cell = kd.load_cells(["math_main"])[0]
sets = kd.problem_sets(cell, "mixed")
for j in cell.judges:
    s = np.concatenate([kd.call_matrix(j, p).ravel() for p in sets[j.name]])
    h = np.histogram(s, bins=np.linspace(-5, 105, 12))[0]      # 11 bins centred on 0, 10, ..., 100
    out.setdefault("score bins", {})[j.name] = [int(x) for x in h]
    out.setdefault("exact 0 or 100", {})[j.name] = float(np.mean((s <= 0) | (s >= 100)))
allp = json.load(open("results/math_main_pools.json", encoding="utf-8"))
out["pools file"] = allp if not isinstance(allp, list) and len(str(allp)) < 3000 else str(type(allp))
t = json.load(open("results/kaxis/tie_rules.json")); m = json.load(open("results/kaxis/judge_map.json"))
out["tie_rules"] = t["table"]; out["by rank"] = t["by rank"]; out["recipe"] = t["recipe"]; out["sweep"] = t["sweep"]; out["judge_map"] = m
Path(__file__).resolve().parent.joinpath("sim.json").write_text(json.dumps(out, indent=1))
print({k: v for k, v in out.items() if k in ("score bins", "exact 0 or 100", "pools file")})

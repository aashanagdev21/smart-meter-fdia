"""Check of the main experiment on the most loaded line only.
The VDE FNN study (principle P11) evaluates the current error on critical, highly loaded
segments. The main analysis uses all lines. This check was added after the main results were
known. It uses the line with the highest true loading in each situation, Eq. 2 of the study and
the same bootstrap over days as analyse_main.py."""
import gzip, json
from pathlib import Path
import numpy as np

R = Path(__file__).parent.parent / "results"
rows = json.loads(gzip.decompress((R / "main_raw_20_200.json.gz").read_bytes()))
days = sorted({r["day"] for r in rows})
rng = np.random.default_rng(1)
boot = [rng.integers(0, len(days), len(days)) for _ in range(1000)]
p99 = lambda x: np.percentile(np.abs(x), 99)
load = [r["crit_true"] for r in rows if r["var"] == "" and r["cov"] == 1 and r["k"] == 0]
out = {"true_loading": [min(load), float(np.median(load)), max(load)], "rows": []}
for c in sorted({r["cov"] for r in rows}):
    g = {v: [np.array([r["crit_est"] - r["crit_true"] for r in rows
                       if r["cov"] == c and r["var"] == v and r["day"] == d]) for d in days]
         for v in ("", "pqv", "pq", "v")}
    val = lambda f, v, i: f(np.concatenate([g[v][j] for j in i]))
    al = range(len(days))
    for v in g:
        e = {"coverage": c, "false_readings": v or "none"}
        for key, f in (("p99", p99), ("mean", np.mean)):
            e[key] = [val(f, v, al), *np.percentile([val(f, v, i) for i in boot], [2.5, 97.5])]
            if v:
                e[key + "_effect"] = [val(f, v, al) - val(f, "", al), *np.percentile(
                    [val(f, v, i) - val(f, "", i) for i in boot], [2.5, 97.5])]
        e = {k: [round(float(x), 3) for x in a] if isinstance(a, list) else a for k, a in e.items()}
        out["rows"].append(e)
        print(e)
(R / "critical_line.json").write_text(json.dumps(out, indent=1))
print("true loading of the most loaded line, min / median / max:", out["true_loading"])

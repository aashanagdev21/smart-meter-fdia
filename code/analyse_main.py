"""Analysis of the main experiment, as fixed in section 5 of the proposal.
99th percentiles and alarm rates; attack effect = with minus without attack in the same runs;
95 % percentile bootstrap (Efron and Tibshirani, 1993) over days."""
import gzip, json
from pathlib import Path
import numpy as np

R = Path(__file__).parent.parent / "results"
rows = json.loads(gzip.decompress((R / "main_raw_20_200.json.gz").read_bytes()))
days = sorted({r["day"] for r in rows})
covs = sorted({r["cov"] for r in rows})
rng = np.random.default_rng(1)
boot = [rng.integers(0, len(days), len(days)) for _ in range(1000)]
p99 = lambda x: np.percentile(x, 99)
print(f"{len(rows)} runs, failed {sum(not r['ok'] for r in rows)}, {len({r['t'] for r in rows})} situations on {len(days)} days")

idx = {}
for r in rows:
    idx.setdefault((r["cov"], r["var"]), {d: [] for d in days})[r["day"]].append(r)


def collect(c, v, key):
    return [np.concatenate([np.atleast_1d(r[key]) for r in idx[c, v][d]]).astype(float) for d in days]


out = []
for c in covs:
    for v in ("", "pqv", "pq", "v"):
        e = {"coverage": c, "false_readings": v or "none", "runs": sum(len(x) for x in idx[c, v].values())}
        for key, f in (("dI", p99), ("dU", p99), ("alarm", lambda x: 100 * x.mean())):
            g, h = collect(c, v, key), collect(c, "", key)
            val = lambda i, a: f(np.concatenate([a[j] for j in i]))
            al = range(len(days))
            e[key] = [val(al, g), *np.percentile([val(i, g) for i in boot], [2.5, 97.5])]
            if v:
                e[key + "_effect"] = [val(al, g) - val(al, h),
                                      *np.percentile([val(i, g) - val(i, h) for i in boot], [2.5, 97.5])]
        e = {k: [round(float(x), 3) for x in a] if isinstance(a, list) else a for k, a in e.items()}
        out.append(e)
        show = lambda k: "%6.2f [%6.2f, %6.2f]" % tuple(e[k]) if k in e else ""
        print(f"{c:4.0%} {e['false_readings']:4s} I {show('dI')} U {show('dU')} alarm {show('alarm')} | effect I {show('dI_effect')} alarm {show('alarm_effect')}")
(R / "main_summary.json").write_text(json.dumps(out, indent=1))

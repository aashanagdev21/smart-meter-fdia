"""Write report/tables.tex: the rows of all result tables, taken directly from results/."""
import json
from pathlib import Path
import numpy as np
from summarise_replication import PAPER

B = Path(__file__).parent.parent
load = lambda f: json.loads((B / "results" / f).read_text())
main, crit = load("main_summary.json"), load("critical_line.json")["rows"]
get = lambda d, c, v: next(e for e in d if e["coverage"] == c and e["false_readings"] == v)
num = lambda x, d=1, s=False: ("$%+.*f$" if s else "$%.*f$") % (d, x + 0.0 if abs(x) >= .5 * 10 ** -d else 0.0)
ci = lambda a, d=1, s=False: "%s\\,{\\scriptsize[%s, %s]}" % (num(a[0], d, s), num(a[1], d), num(a[2], d))
covs = sorted({e["coverage"] for e in main})
T = {k: [] for k in ("Main", "Parts", "Volt", "Crit", "Repl", "Means", "Alarm")}
for c in covs:
    h, a, p, v = (get(main, c, x) for x in ("none", "pqv", "pq", "v"))
    lab = f"{100 * c:.0f}\\,\\%"
    T["Main"].append([lab, ci(h["dI"]), ci(a["dI"]), ci(a["dI_effect"], s=True), ci(h["alarm"]), ci(a["alarm"])])
    T["Parts"].append([lab, ci(p["dI_effect"], s=True), ci(p["alarm_effect"], s=True),
                       ci(v["dI_effect"], 2, True), ci(v["alarm_effect"], s=True)])
    T["Volt"].append([lab, ci(h["dU"], 2), ci(a["dU"], 2)])
    h, a = get(crit, c, "none"), get(crit, c, "pqv")
    T["Crit"].append([lab, ci(h["p99"]), ci(a["p99"]), ci(a["p99_effect"], s=True), ci(h["mean"], s=True), ci(a["mean"], s=True)])
rep = load("replication_sigma2pct.json")
NAME = {"U": "$U$", "phi": "$\\varphi$", "P": "$P$", "Q": "$Q$"}
for k, (hi, mean) in PAPER.items():
    kind, q = k.split("_")
    for tab, key, val in (("Repl", "highest_abs", hi), ("Means", "overall_mean", mean)):
        x = np.array([r["mnd"][k][key] for r in rep])
        ok = "yes" if x.min() <= val <= x.max() else "\\textbf{no}"
        T[tab].append([kind.capitalize() + ", " + NAME[q], num(val, 5), num(np.median(x), 5),
                       num(x.min(), 5) + " to " + num(x.max(), 5), ok])
for f, s in (("2", "2\\,\\%"), ("1", "1\\,\\%"), ("0.5", "0.5\\,\\%")):
    d = load(f"replication_sigma{f}pct.json")
    T["Alarm"].append([s, str(len(d))] + [num(100 * np.mean([r["alarm"][k] for r in d]))
                                        for k in ("honest", "random", "liu", "random_u", "random_p", "random_q")])
(B / "report" / "tables.tex").write_text("% Written by code/make_report_tables.py. Do not edit.\n" + "\n".join(
    "\\newcommand{\\Rows%s}{%%\n%s}" % (k, "\n".join(" & ".join(r) + " \\\\" for r in v)) for k, v in T.items()) + "\n")

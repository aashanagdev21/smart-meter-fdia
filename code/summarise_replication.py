"""Compare the replication with the values printed in Volkmann et al. (2025)."""
import json
from pathlib import Path
import numpy as np
R = Path(__file__).parent.parent / "results"
# Table 2 (highest absolute MND) and the overall means printed in Figs. 2 and 3
PAPER = {"random_U": (.00169, .00040), "random_phi": (.00049, -.00003), "random_P": (.99987, -.71871),
         "random_Q": (.96230, -.06450), "liu_U": (.00015, .00000), "liu_phi": (.00005, -.00003),
         "liu_P": (.99998, -.04761), "liu_Q": (.99998, .04872)}

if __name__ == "__main__":
    for f in sorted(R.glob("replication_sigma*.json")):
        d = json.loads(f.read_text())
        print(f"\n{f.stem}: {len(d)} repetitions, failed {sum(r['failed_estimations'] for r in d)}, "
              f"bus sets with a Liu attack: {len(d)}/{sum(r['bus_sets_tried'] for r in d)}")
        print("            highest |MND|  paper | ours median [min, max]   || overall mean  paper | ours median [min, max]")
        for k, (h, o) in PAPER.items():
            a, b = (np.array([r["mnd"][k][x] for r in d]) for x in ("highest_abs", "overall_mean"))
            lo = lambda x, v: "in " if x.min() <= v <= x.max() else "OUT"
            print(f"{k:11s} {h:8.5f} {lo(a,h)} | {np.median(a):.5f} [{a.min():.5f}, {a.max():.5f}] || "
                  f"{o:8.5f} {lo(b,o)} | {np.median(b):+.5f} [{b.min():+.5f}, {b.max():+.5f}]")
        print("alarm rate mean [min, max]:", {k: "%.3f [%.2f, %.2f]" % (np.mean(v), min(v), max(v)) for k in d[0]["alarm"]
              for v in [[r["alarm"][k] for r in d]]})
        print("overload factor max:", {k: max(r["overload_factor"][k] for r in d) for k in d[0]["overload_factor"]})
        print("highest |MND_P| at a bus without load:", {a: sum(r["mnd"][a + "_P"]["max_at_bus_without_load"] for r in d) for a in ("random", "liu")})

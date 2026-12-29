"""Figure of the main experiment, drawn from results/main_summary.json."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = Path(__file__).parent.parent / "results"
d = json.loads((R / "main_summary.json").read_text())
INK, SEC, GRID = "#191919", "#666666", "#e7e7e7"
SER = {"none": ("#257de0", "No attack", "o"), "pq": ("#f47230", "False power only", "s"),
       "v": ("#00b894", "False voltage only", "^")}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5, "text.color": INK,
                     "axes.labelcolor": SEC, "xtick.color": SEC, "ytick.color": SEC})
fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.5))
for ax, key, title in ((axes[0], "dI", "Current error, 99th percentile (%)"),
                       (axes[1], "alarm", "Runs with an alarm (%)")):
    for v, (col, lab, mk) in SER.items():
        s = [e for e in d if e["false_readings"] == v]
        x, y = [100 * e["coverage"] for e in s], [e[key][0] for e in s]
        ax.errorbar(x, y, yerr=[[b - e[key][1] for e, b in zip(s, y)], [e[key][2] - b for e, b in zip(s, y)]],
                    color=col, lw=2, marker=mk, ms=6, mec="white", mew=1, elinewidth=1, label=lab,
                    zorder=2 if v == "v" else 3)
    ax.set_title(title, loc="left", fontsize=9.5, color=INK, pad=8)
    ax.set_xlabel("Homes with a smart meter (%)")
    ax.set_xticks([15, 30, 50, 70, 90, 100])
    ax.set_ylim(0, 15 if key == "dI" else 100)
    ax.set_xlim(10, 104)
    ax.grid(axis="y", color=GRID, lw=.8); ax.set_axisbelow(True)
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#c2c2c2"); ax.tick_params(length=0)
axes[0].axhline(10, color=SEC, lw=1, ls=(0, (4, 3)), zorder=1)
axes[0].text(103.5, 9.75, "Limit 10 %", color=SEC, ha="right", va="top", fontsize=8)
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper left", ncol=3, frameon=False, bbox_to_anchor=(.035, 1.0))
fig.tight_layout(rect=(0, 0, 1, .93), w_pad=3)
for end in ("png", "pdf"):                                      # png for the README, pdf for the report
    fig.savefig(R / f"main_result.{end}", dpi=230, facecolor="white", metadata={"CreationDate": None} if end == "pdf" else None)

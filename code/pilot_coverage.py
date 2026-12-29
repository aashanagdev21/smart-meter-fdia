"""Pilot: the random data FDIA of Volkmann et al. (2025) at different smart-meter coverages.
Only the coverage is changed compared with the replication. No own formulas:

  pseudo-measurements  Zimmermann et al. (2026), Eq. 8 (constellation K2, transformer total),
                       doi:10.3390/en19153494
  accuracy limits      VDE FNN study, Eqs. 1 and 2: 2 % voltage, 10 % current, 99th percentile
  test situations      VDE FNN study, section 3.1: the 1 % most heavily loaded time steps,
                       SimBench 2034 scenario (section 2.3.2)
  attack               Volkmann et al. (2025), section 4.2 and Table 1, six meters

Usage: python pilot_coverage.py [situations] [placements] [processes] [pqv|pq|v]
The last argument limits which readings are falsified (default: all three, as in the paper).
"""
import json, sys, warnings
from math import ceil
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandapower as pp
import simbench as sb
from pandapower.estimation.ppc_conversion import _initialize_voltage
from pandapower.estimation.state_estimation import StateEstimation

from replicate_volkmann2025 import N_MALICIOUS, P_LIM, Q_LIM, U_LIM, chi2_alarm

warnings.filterwarnings("ignore")
GRID = "1-LV-semiurb4--2-sw"
COVERAGE = (0.15, 0.30, 0.50, 1.00)
S_METER = 0.02      # smart meter, VDE FNN study section 3.2.3
S_TRAFO = 0.01      # transformer power, VDE FNN study section 3.2.1
S_PSEUDO = 0.25     # pseudo-measurement K2, Zimmermann et al. section 5.1.2
S_SLACK = 0.005     # reference voltage, Zimmermann et al. section 5.1.1
FLOOR = 1e-5        # smallest standard deviation pandapower accepts (p.u.)


def init():
    global net, prof, buses, empty, weight, tan_phi, top_steps
    net = sb.get_simbench_net(GRID)
    prof = sb.get_absolute_values(net, profiles_instead_of_study_cases=True)
    lv = net.bus.index[net.bus.vn_kv < 1]
    buses = np.sort(net.load.bus.unique())                       # connection points
    empty = np.setdiff1d(lv, np.r_[buses, net.sgen.bus, net.storage.bus])
    pl = prof[("load", "p_mw")]
    energy = pl.sum(axis=0).groupby(net.load.bus.loc[pl.columns].to_numpy()).sum()
    weight = energy.loc[buses].to_numpy()                        # annual consumption E_i
    tan_phi = net.load.q_mvar.sum() / net.load.p_mw.sum()        # power factor of the SimBench loads
    total = pl.sum(axis=1) - prof[("sgen", "p_mw")].sum(axis=1) + prof[("storage", "p_mw")].sum(axis=1)
    top_steps = np.argsort(-total.to_numpy())[: len(total) // 100]


def truth(t):
    for el, col in [("load", "p_mw"), ("load", "q_mvar"), ("sgen", "p_mw"), ("storage", "p_mw")]:
        d = prof[(el, col)]
        net[el].loc[d.columns, col] = d.iloc[t].to_numpy()
    pp.runpp(net, calculate_voltage_angles=True)


def estimate(met, P, Q, V, p_trafo, v_ref):
    """Build all measurements as the operator would and run WLS with the chi2 test."""
    w = weight * ~met
    p, q = P.copy(), Q.copy()
    if (~met).any():                                             # Zimmermann et al., Eq. 8
        p[~met] = ((p_trafo - P[met].sum()) * w / w.sum())[~met]
        q[~met] = p[~met] * tan_phi
    s = np.where(met, S_METER, S_PSEUDO)
    net.measurement.drop(net.measurement.index, inplace=True)
    for i, b in enumerate(buses):
        pp.create_measurement(net, "p", "bus", p[i], max(s[i] * abs(p[i]), FLOOR), int(b))
        pp.create_measurement(net, "q", "bus", q[i], max(s[i] * abs(q[i]), FLOOR), int(b))
        if met[i]:
            pp.create_measurement(net, "v", "bus", V[i], S_METER * V[i], int(b))
    for b in empty:
        pp.create_measurement(net, "p", "bus", 0.0, FLOOR, int(b))
        pp.create_measurement(net, "q", "bus", 0.0, FLOOR, int(b))
    tr = net.trafo.index[0]
    pp.create_measurement(net, "p", "trafo", -p_trafo, S_TRAFO * abs(p_trafo), int(tr), side="lv")
    pp.create_measurement(net, "v", "bus", v_ref, S_SLACK * v_ref, int(net.trafo.lv_bus.iloc[0]))
    se = StateEstimation(net, 1e-6, 50, algorithm="wls")
    se.estimate(*_initialize_voltage(net, "flat"), zero_injection="aux_bus")
    if not se.solver.successful:
        return None
    J, thr = chi2_alarm(se.solver)
    return net.res_bus_est.vm_pu.copy(), net.res_line_est.loading_percent.copy(), J > thr


def situation(arg):
    seed, placements, parts = arg
    rng = np.random.default_rng([2025, seed])
    t = int(np.random.default_rng(2025).permutation(top_steps)[seed])
    truth(t)
    lv = net.bus.vn_kv < 1
    v0, l0 = net.res_bus.vm_pu.copy(), net.res_line.loading_percent.copy()
    crit = l0.idxmax()
    r = net.res_bus.loc[buses]
    p_tr, v_lv = -net.res_trafo.p_lv_mw.iloc[0], net.res_bus.vm_pu.at[net.trafo.lv_bus.iloc[0]]
    rows = []
    for k in range(placements):
        # one noise realisation and one random placement order, shared by all coverages
        P, Q, V = (x.to_numpy() * (1 + rng.normal(0, S_METER, len(buses)))
                   for x in (r.p_mw, r.q_mvar, r.vm_pu))
        ptr, vref = p_tr * (1 + rng.normal(0, S_TRAFO)), v_lv * (1 + rng.normal(0, S_SLACK))
        order = rng.permutation(len(buses))
        fake = [rng.uniform(*lim, N_MALICIOUS) for lim in (P_LIM, Q_LIM, U_LIM)]
        for c in COVERAGE:
            met = np.zeros(len(buses), bool)
            met[order[: ceil(c * len(buses))]] = True
            for attack in (False, True):
                X = [P.copy(), Q.copy(), V.copy()]
                if attack:                                       # first six metered homes
                    for name, x, f in zip("pqv", X, fake):
                        if name in parts:
                            x[order[:N_MALICIOUS]] = f
                res = estimate(met, *X, ptr, vref)
                if res is None:
                    rows.append(dict(t=t, k=k, cov=c, attack=attack, ok=False))
                    continue
                v, l, al = res
                rows.append(dict(t=t, k=k, cov=c, attack=attack, ok=True, alarm=bool(al),
                                 dU=(100 * (v - v0).abs()[lv]).round(4).tolist(),          # Eq. 1
                                 dI=(l - l0).abs().round(4).tolist(),                      # Eq. 2
                                 crit_true=float(l0[crit]), crit_est=float(l[crit])))
    return rows


def interval(groups, stat, rng, n=1000):
    """95 % percentile bootstrap (Efron and Tibshirani, 1993), resampling whole situations."""
    v = [stat(np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])) for _ in range(n)]
    return np.percentile(v, [2.5, 97.5])


if __name__ == "__main__":
    parts = sys.argv.pop() if sys.argv[-1].isalpha() else "pqv"
    a = [int(x) for x in sys.argv[1:]] + [20, 10, 6][len(sys.argv) - 1:]
    with Pool(a[2], init) as pool:
        rows = sum(pool.map(situation, [(s, a[1], parts) for s in range(a[0])], chunksize=1), [])
    res = Path(__file__).parent.parent / "results"
    (res / f"pilot_{parts}_raw.json").write_text(json.dumps(rows))
    print(f"falsified readings: {parts}; {len(rows)} runs, failed: {sum(not r['ok'] for r in rows)}")
    rng, table = np.random.default_rng(0), []
    p99 = lambda x: np.percentile(x, 99)
    for c in COVERAGE:
        for at in (False, True):
            s = [r for r in rows if r["ok"] and r["cov"] == c and r["attack"] == at]
            ts = sorted({r["t"] for r in s})
            g = {k: [np.concatenate([np.atleast_1d(r[k]) for r in s if r["t"] == t]) for t in ts]
                 for k in ("dU", "dI", "alarm")}
            e = {"coverage": c, "attack": at, "runs": len(s)}
            for k, f in (("dU", p99), ("dI", p99), ("alarm", np.mean)):
                e[k] = [float(f(np.concatenate(g[k]))), *map(float, interval(g[k], f, rng))]
            e["critical_line_mean_error"] = float(np.mean([r["crit_est"] - r["crit_true"] for r in s]))
            table.append(e)
            show = lambda x, d, m=1: f"{m * x[0]:.{d}f} [{m * x[1]:.{d}f}, {m * x[2]:.{d}f}]"
            print(f"coverage {c:4.0%} attack {at!s:5}  P99 dU {show(e['dU'], 2)}  P99 dI {show(e['dI'], 1)}  "
                  f"alarm {show(e['alarm'], 0, 100)}  most loaded line: mean error {e['critical_line_mean_error']:+.1f}")
    (res / f"pilot_{parts}.json").write_text(json.dumps(table, indent=1))
    loads = {r["t"]: r["crit_true"] for r in rows if r["ok"]}
    print("true loading of the most loaded line: %.0f to %.0f %%" % (min(loads.values()), max(loads.values())))

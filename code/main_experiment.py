"""Main experiment: 200 situations, none of them used in the pilot (situations 20 to 219 of the
same random order). Method, sources and parameters are those of pilot_coverage.py.
Each situation, placement and coverage is estimated without false readings and with false
readings of all kinds (pqv, the attack of the base paper), power only (pq) and voltage only (v).

Usage: python main_experiment.py [first] [count] [placements] [processes]
"""
import gzip, json, sys
from math import ceil
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
from pandapower.estimation.ppc_conversion import _initialize_voltage
from pandapower.estimation.state_estimation import StateEstimation

import pilot_coverage as M
from replicate_volkmann2025 import N_MALICIOUS, P_LIM, Q_LIM, U_LIM, chi2_alarm

COVERAGE = (0.15, 0.30, 0.50, 0.70, 0.90, 1.00)
VARIANTS = ("", "pqv", "pq", "v")


def estimate(met, P, Q, V, p_trafo, v_ref):
    """Same measurements as pilot_coverage.estimate, written in one table for speed."""
    net, F = M.net, M.FLOOR
    p, q = P.copy(), Q.copy()
    if (~met).any():                                             # Zimmermann et al., Eq. 8
        w = M.weight * ~met
        p[~met] = ((p_trafo - P[met].sum()) * w / w.sum())[~met]
        q[~met] = p[~met] * M.tan_phi
    s, z = np.where(met, M.S_METER, M.S_PSEUDO), np.zeros(len(M.empty))
    tr, lv = net.trafo.index[0], net.trafo.lv_bus.iloc[0]
    parts = [("p", "bus", M.buses, p, np.maximum(s * abs(p), F), None),
             ("q", "bus", M.buses, q, np.maximum(s * abs(q), F), None),
             ("v", "bus", M.buses[met], V[met], M.S_METER * V[met], None),
             ("p", "bus", M.empty, z, z + F, None), ("q", "bus", M.empty, z, z + F, None),
             ("p", "trafo", [tr], [-p_trafo], [M.S_TRAFO * abs(p_trafo)], "lv"),
             ("v", "bus", [lv], [v_ref], [M.S_SLACK * v_ref], None)]
    net.measurement = pd.concat([pd.DataFrame({"name": None, "measurement_type": a, "element_type": b,
        "element": np.asarray(c, "int64"), "value": np.asarray(d, float), "std_dev": np.asarray(e, float),
        "side": f}) for a, b, c, d, e, f in parts], ignore_index=True)
    se = StateEstimation(net, 1e-6, 50, algorithm="wls")
    se.estimate(*_initialize_voltage(net, "flat"), zero_injection="aux_bus")
    if not se.solver.successful:
        return None
    J, thr = chi2_alarm(se.solver)
    return net.res_bus_est.vm_pu.copy(), net.res_line_est.loading_percent.copy(), J > thr


def situation(arg):
    i, placements = arg
    net, n = M.net, len(M.buses)
    rng = np.random.default_rng([2025, i])
    t = int(np.random.default_rng(2025).permutation(M.top_steps)[i])
    M.truth(t)
    lv = (net.bus.vn_kv < 1).to_numpy()
    v0, l0 = net.res_bus.vm_pu.to_numpy(copy=True), net.res_line.loading_percent.to_numpy(copy=True)
    crit = int(l0.argmax())
    r = net.res_bus.loc[M.buses]
    p_tr, v_lv = -net.res_trafo.p_lv_mw.iloc[0], net.res_bus.vm_pu.at[net.trafo.lv_bus.iloc[0]]
    rows = []
    for k in range(placements):
        P, Q, V = (x.to_numpy() * (1 + rng.normal(0, M.S_METER, n)) for x in (r.p_mw, r.q_mvar, r.vm_pu))
        ptr, vref = p_tr * (1 + rng.normal(0, M.S_TRAFO)), v_lv * (1 + rng.normal(0, M.S_SLACK))
        order = rng.permutation(n)
        fake = [rng.uniform(*lim, N_MALICIOUS) for lim in (P_LIM, Q_LIM, U_LIM)]
        for c in COVERAGE:
            met = np.zeros(n, bool)
            met[order[: ceil(c * n)]] = True
            for var in VARIANTS:
                X = [P.copy(), Q.copy(), V.copy()]
                for name, x, f in zip("pqv", X, fake):
                    if name in var:
                        x[order[:N_MALICIOUS]] = f
                res = estimate(met, *X, ptr, vref)
                row = dict(i=i, t=t, day=t // 96, k=k, cov=c, var=var, ok=res is not None)
                if res is not None:
                    v, l, al = res
                    row.update(alarm=bool(al), dU=(100 * abs(v.to_numpy() - v0)[lv]).round(3).tolist(),
                               dI=abs(l.to_numpy() - l0).round(3).tolist(),
                               crit_true=round(float(l0[crit]), 3), crit_est=round(float(l.to_numpy()[crit]), 3))
                rows.append(row)
    return rows


if __name__ == "__main__":
    first, count, plc, procs = [int(x) for x in sys.argv[1:]] + [20, 200, 5, 9][len(sys.argv) - 1:]
    with Pool(procs, M.init) as pool:
        rows = sum(pool.map(situation, [(i, plc) for i in range(first, first + count)], chunksize=2), [])
    out = Path(__file__).parent.parent / "results" / f"main_raw_{first}_{count}.json.gz"
    out.write_bytes(gzip.compress(json.dumps(rows).encode()))
    print(len(rows), "runs, failed", sum(not r["ok"] for r in rows), out.name)

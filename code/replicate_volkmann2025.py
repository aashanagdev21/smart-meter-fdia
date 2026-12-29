"""Replication of Volkmann, Kaven, Skwarek (2025), "Security Metrics for False Data
Injection in Smart Grids", IFIP SEC 2025, pp. 205-218, doi:10.1007/978-3-031-92886-4_14.

Every equation is taken from a publication (source next to each function).
Settings the paper does not report are marked  NOT REPORTED  and are varied or
taken from another published source. Nothing is tuned to match the paper's numbers.

Usage: python replicate_volkmann2025.py [repetitions] [processes] [sigma]
"""
import json, sys, warnings
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandapower as pp
import pandapower.topology as top
import simbench as sb
from pandapower.estimation.state_estimation import StateEstimation
from pandapower.estimation.ppc_conversion import _initialize_voltage
from scipy.stats import chi2

warnings.filterwarnings("ignore")
OUT = Path(__file__).parent.parent / "results"

GRID = "1-LV-semiurb4--0-sw"   # paper p. 211: semi-urban SimBench LV grid, 43 buses
STEPS = 96                     # p. 214: one day in 15-minute steps
N_MALICIOUS = 6                # p. 214
U_LIM = (0.95, 1.05)           # Table 1 (printed as kV; only plausible as per unit)
P_LIM = (1e-6, 1e-2)           # Table 1, MW
Q_LIM = (-1e-5, 1e-5)          # Table 1, Mvar
SIGMA = 0.02                   # NOT REPORTED. 2 % smart-meter error used as the standard
                               # deviation in the VDE FNN study, section 3.2.3
ALPHA = 0.05                   # NOT REPORTED. pandapower's default for the chi2 test
# NOT REPORTED either: the day, the six buses, the noise realisation, and the scale
# of Liu's free vector d. Day, buses, noise and d are redrawn in every repetition.


class Grid:
    def __init__(self):
        self.net = sb.get_simbench_net(GRID)
        prof = sb.get_absolute_values(self.net, profiles_instead_of_study_cases=True)
        self.pl, self.ql, self.ps = (prof[k] for k in
                                     [("load", "p_mw"), ("load", "q_mvar"), ("sgen", "p_mw")])
        self.lv = self.net.bus.index[self.net.bus.vn_kv < 1].to_numpy()   # 43 metered buses
        self.no_load = np.setdiff1d(self.lv, np.r_[self.net.load.bus, self.net.sgen.bus])
        self.net.measurement.drop(self.net.measurement.index, inplace=True)
        for typ in "pqv":
            for b in self.lv:
                pp.create_measurement(self.net, typ, "bus", 0.0, 1.0, int(b))
        self.n = len(self.lv)

    def truth(self, t):
        """Ground truth: AC power flow on the SimBench profiles."""
        n = self.net
        n.load.loc[self.pl.columns, "p_mw"] = self.pl.iloc[t].to_numpy()
        n.load.loc[self.ql.columns, "q_mvar"] = self.ql.iloc[t].to_numpy()
        n.sgen.loc[self.ps.columns, "p_mw"] = self.ps.iloc[t].to_numpy()
        pp.runpp(n, calculate_voltage_angles=True)
        r = n.res_bus.loc[self.lv]
        return np.r_[r.p_mw, r.q_mvar, r.vm_pu]          # order p, q, v

    def estimate(self, z, std):
        """WLS state estimation, Eq. 3, solved by pandapower."""
        m = self.net.measurement
        m["value"], m["std_dev"] = z, std
        se = StateEstimation(self.net, 1e-6, 50, algorithm="wls")
        v0, d0 = _initialize_voltage(self.net, "flat")
        se.estimate(v0, d0, zero_injection="aux_bus")
        if not se.solver.successful:
            return None
        r = self.net.res_bus_est.loc[self.lv]
        x = np.stack([r.vm_pu, r.va_degree, r.p_mw, r.q_mvar])
        return x, se.solver

    def overload_factor(self, lines, trafo):
        """Eq. 15: 100 % if the transformer is overloaded, else share of isolated buses."""
        if trafo.loading_percent.max() > 100:
            return 100.0
        over = lines.index[lines.loading_percent > 100]
        if len(over) == 0:
            return 0.0
        was = self.net.line.in_service.copy()
        self.net.line.loc[over, "in_service"] = False
        iso = top.unsupplied_buses(self.net)
        self.net.line["in_service"] = was
        return 100.0 * len(iso) / self.n


def chi2_alarm(solver):
    """Eq. 8: J(x) = r' R^-1 r against chi2(m - n)."""
    r = solver.r.ravel()
    J = float(r @ solver.R_inv @ r)
    m, n = solver.H.shape
    return J, chi2.ppf(1 - ALPHA, m - n)


def random_fdia(z, pos, n, rng, parts="pqv"):
    """Random data FDIA (section 4.2): replace readings by uniform values within Table 1."""
    z = z.copy()
    for i, (k, lim) in enumerate(zip("pqv", (P_LIM, Q_LIM, U_LIM))):
        if k in parts:
            z[pos + i * n] = rng.uniform(*lim, len(pos))
    return z


def liu_nullspace(H, idx):
    """Liu, Ning, Reiter (2009), ACM CCS, section 3.2.1: B = H(H'H)^-1 H' - I, B' = B[:, idx]."""
    P = H @ np.linalg.solve(H.T @ H, H.T)
    B = (P - np.eye(len(H)))[:, idx]
    N = np.eye(len(idx)) - np.linalg.pinv(B, rcond=1e-8) @ B
    return N, len(idx) - np.linalg.matrix_rank(B, tol=1e-8 * np.linalg.norm(B, 2))


def liu_vector(N, idx, m, n, rng):
    """a' = (I - B'^- B') d with arbitrary non-zero d; zeros elsewhere.
    Scale of d NOT REPORTED: set so that the largest power change equals the P limit of Table 1."""
    a = np.zeros(m)
    a[idx] = N @ rng.standard_normal(len(idx))
    return a * P_LIM[1] / np.abs(a[:n]).max()


def nodal_dev(xbad, x):
    """Summand of Eq. 17 (MND)."""
    d = np.abs(xbad) + np.abs(x)
    return np.divide(xbad - x, d, out=np.zeros_like(d), where=d > 0)


def repetition(seed):
    rng = np.random.default_rng(seed)
    g = G
    n, m = g.n, 3 * g.n
    day = int(rng.integers(0, 366))
    t0 = day * STEPS
    z0 = g.truth(t0)
    std = np.maximum(SIGMA * np.abs(z0), 1e-5)            # 1e-5 p.u. is pandapower's own floor
    _, sol = g.estimate(z0, std)
    # solver order p, q, v by internal bus -> map back to our measurement order
    H = np.empty_like(sol.H)
    H[np.searchsorted(g.net.measurement.index, sol.pp_meas_indices)] = sol.H
    tried = 0
    while True:                                           # both attacks use the same six buses (p. 214)
        tried += 1
        pos = np.sort(rng.choice(n, N_MALICIOUS, replace=False))
        idx = np.r_[pos, pos + n, pos + 2 * n]
        N, dim = liu_nullspace(H, idx)
        if dim > 0:
            a = np.zeros(m) if dim == 0 else liu_vector(N, idx, m, n, rng)
            break
    kinds = ["honest", "random", "liu", "random_u", "random_p", "random_q"]
    dev = {k: [] for k in ("random", "liu")}
    alarm, of = {k: [] for k in kinds}, {k: [] for k in ["truth", "honest", "random", "liu"]}
    fail = 0
    for t in range(t0, t0 + STEPS):
        true = g.truth(t)
        of["truth"].append(g.overload_factor(g.net.res_line, g.net.res_trafo))
        std = np.maximum(SIGMA * np.abs(true), 1e-5)
        z = true + rng.normal(0, std)                     # Eq. 1: Gaussian noise
        zs = {"honest": z, "random": random_fdia(z, pos, n, rng), "liu": z + a,
              "random_u": random_fdia(z, pos, n, rng, "v"),
              "random_p": random_fdia(z, pos, n, rng, "p"),
              "random_q": random_fdia(z, pos, n, rng, "q")}
        x = None
        for k in kinds:
            res = g.estimate(zs[k], std)
            if res is None:
                fail += 1
                continue
            xk, sol = res
            J, thr = chi2_alarm(sol)
            alarm[k].append(J > thr)
            if k in of:
                of[k].append(g.overload_factor(g.net.res_line_est, g.net.res_trafo_est))
            if k == "honest":
                x = xk
            elif k in dev and x is not None:
                dev[k].append(nodal_dev(xk, x))
    out = {"seed": seed, "day": day, "buses": g.lv[pos].tolist(), "bus_sets_tried": tried,
           "failed_estimations": fail, "alarm": {k: float(np.mean(v)) for k, v in alarm.items()},
           "overload_factor": {k: float(np.mean(v)) for k, v in of.items()}, "mnd": {}}
    zero = np.isin(g.lv, g.no_load)
    for k, d in dev.items():
        d = np.array(d)                                   # steps x (U, phi, P, Q) x bus
        mnd, sd = d.mean(0), d.std(0)
        for i, q in enumerate(["U", "phi", "P", "Q"]):
            j = int(np.abs(mnd[i]).argmax())
            out["mnd"][f"{k}_{q}"] = {"highest_abs": float(abs(mnd[i, j])), "std": float(sd[i, j]),
                                      "overall_mean": float(mnd[i].mean()),
                                      "max_at_bus_without_load": bool(zero[j]),
                                      "highest_abs_loaded_buses": float(np.abs(mnd[i][~zero]).max())}
    return out


def init(sigma=SIGMA):
    global G, SIGMA
    SIGMA = sigma
    G = Grid()


if __name__ == "__main__":
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    procs = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    sigma = float(sys.argv[3]) if len(sys.argv) > 3 else SIGMA
    with Pool(procs, init, (sigma,)) as pool:
        res = pool.map(repetition, range(reps), chunksize=1)
    OUT.mkdir(exist_ok=True)
    (OUT / f"replication_sigma{100 * sigma:g}pct.json").write_text(json.dumps(res, indent=1))
    print(len(res), "repetitions; failed estimations:", sum(r["failed_estimations"] for r in res))

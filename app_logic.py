"""Glue between the Streamlit UI and the DataCore simulation (no Streamlit/Altair here).

Keeping this separate lets the integration be tested without a browser.
"""
import numpy as np
import pandas as pd

from simulation import SimulationConfig, run_simulation
from team5_experiments import theoretical_mm1, theoretical_mmc

DEFAULTS = {"lam": 4.0, "mu": 6.0, "c": 1, "T": 1000, "seed": 42}
MAX_T = 20000
SWEEP_MAX_T = 5000  # sweeps run many simulations, so cap their length

PRESETS = {
    "Custom": None,
    "Baseline M/M/1": dict(lam=4.0, mu=6.0, c=1, T=1000, seed=42),
    "Baseline M/M/3": dict(lam=4.0, mu=6.0, c=3, T=1000, seed=42),
    "Heavy load (1 server)": dict(lam=5.5, mu=6.0, c=1, T=2000, seed=42),
    "Heavy load (2 servers)": dict(lam=10.0, mu=6.0, c=2, T=2000, seed=42),
    "Light load": dict(lam=1.0, mu=6.0, c=1, T=1000, seed=42),
}

# key, label, simulation metric, theory metric
METRICS = [
    ("wait", "Average Waiting Time (min)", "average_waiting_time", "theory_Wq"),
    ("system", "Average Time in System (min)", "average_time_in_system", "theory_W"),
    ("queue", "Average Queue Length", "average_queue_length", "theory_Lq"),
    ("util", "Server Utilization", "server_utilization", "theory_utilization"),
    ("thr", "Throughput (req/min)", "throughput", "theory_throughput"),
]


def validate_params(lam, mu, c, T):
    """Return an error message, or None when the inputs can be simulated."""
    if lam <= 0 or mu <= 0:
        return "λ and μ must be greater than 0."
    if c < 1:
        return "Number of servers must be at least 1."
    if T <= 0:
        return "Simulation time must be greater than 0."
    if T > MAX_T:
        return f"Simulation time is limited to {MAX_T:,} minutes."
    if lam >= c * mu:
        return (f"Unstable system: λ = {lam:g} must be smaller than "
                f"c·μ = {c * mu:g}. Lower λ, raise μ, or add servers.")
    return None


def theory_for(lam, mu, c):
    th = theoretical_mm1(lam, mu) if c == 1 else theoretical_mmc(lam, mu, c)
    th["theory_throughput"] = lam
    return th


def run(lam, mu, c, T, seed):
    """Run one simulation and package everything the UI needs."""
    cfg = SimulationConfig(lam=float(lam), mu=float(mu), c=int(c),
                           T=float(T), seed=int(seed))
    res = run_simulation(cfg)  # raises ValueError on invalid/unstable input
    server_util = {sid: busy / cfg.T
                   for sid, busy in res["busy_time_by_server"].items()}
    return {
        "config": cfg,
        "metrics": res["metrics"],
        "requests": pd.DataFrame(res["requests"]),
        "events": pd.DataFrame(res["events"]),
        "server_util": server_util,
        "theory": theory_for(cfg.lam, cfg.mu, cfg.c),
    }


def comparison_table(result):
    """Simulation vs. theoretical steady-state values."""
    m, th = result["metrics"], result["theory"]
    rows = [(label, m[sim_key], th[th_key]) for _, label, sim_key, th_key in METRICS]
    df = pd.DataFrame(rows, columns=["Metric", "Simulation", "Theory"])
    df["Difference"] = df["Simulation"] - df["Theory"]
    return df


# ---------- data helpers for interactive charts ----------

def queue_series(events, t0, t1, max_points=2500):
    """Events inside [t0, t1], thinned (max per bin) so charts stay light."""
    w = events[(events["time"] >= t0) & (events["time"] <= t1)]
    w = w[["time", "queue_length", "busy_servers"]]
    if len(w) <= max_points:
        return w.reset_index(drop=True)
    bins = np.arange(len(w)) * max_points // len(w)
    return (w.groupby(bins)
             .agg(time=("time", "first"), queue_length=("queue_length", "max"),
                  busy_servers=("busy_servers", "max"))
             .reset_index(drop=True))


def histogram(values, bins=40):
    """Exact histogram as a small table (bin start/end/count) for bar charts."""
    counts, edges = np.histogram(np.asarray(values, dtype=float), bins=bins)
    return pd.DataFrame({"start": edges[:-1], "end": edges[1:], "count": counts})


def cumulative_series(requests, max_points=1500):
    """Cumulative arrivals and completions over time, thinned for plotting."""
    frames = []
    for name, col in (("Arrivals", "arrival_time"), ("Completions", "completion_time")):
        t = np.sort(requests[col].to_numpy(dtype=float))
        n = np.arange(1, len(t) + 1)
        if len(t) > max_points:
            idx = np.linspace(0, len(t) - 1, max_points).astype(int)
            t, n = t[idx], n[idx]
        frames.append(pd.DataFrame({"time": t, "requests": n, "series": name}))
    return pd.concat(frames, ignore_index=True)


def state_at(result, t):
    """Snapshot of the system at time t: who is in service, who is waiting."""
    rq = result["requests"]
    in_service = rq[(rq["service_start_time"] <= t) & (rq["completion_time"] > t)]
    waiting = rq[(rq["arrival_time"] <= t) & (rq["service_start_time"] > t)]
    waiting = waiting.sort_values("arrival_time")
    servers = {sid: None for sid in range(1, result["config"].c + 1)}
    for _, row in in_service.iterrows():
        servers[int(row["server_id"])] = int(row["request_id"])
    return {
        "servers": servers,
        "waiting": [(int(r.request_id), float(t - r.arrival_time))
                    for r in waiting.itertuples()],
        "arrived": int((rq["arrival_time"] <= t).sum()),
        "completed": int((rq["completion_time"] <= t).sum()),
    }


def sweep(kind, lam, mu, c, T, seed, points=10):
    """Run several simulations while varying λ ('lam') or the server count ('c')."""
    T = min(T, SWEEP_MAX_T)
    if kind == "lam":
        configs = [(float(x), c) for x in np.linspace(0.1, 0.95, points) * c * mu]
        xs = [cfg[0] for cfg in configs]
    else:
        configs = [(lam, k) for k in range(1, 11) if lam < k * mu]
        xs = [cfg[1] for cfg in configs]
    rows = []
    for x, (l, k) in zip(xs, configs):
        r = run(l, mu, k, T, seed)
        row = {"x": x}
        for key, _, sim_key, th_key in METRICS:
            row[f"sim_{key}"] = r["metrics"][sim_key]
            row[f"theory_{key}"] = r["theory"][th_key]
        rows.append(row)
    return pd.DataFrame(rows)

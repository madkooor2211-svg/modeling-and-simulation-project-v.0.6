"""Team 5: Experiments, Verification and Validation for DataCore.

Run: python team5_experiments.py
Outputs: team5_replications.csv and team5_summary.csv
"""
import math
import pandas as pd
from simulation import SimulationConfig, run_simulation

T = 1000.0
REPLICATIONS = 10
MU = 6.0


def theoretical_mm1(lam, mu):
    if lam >= mu:
        raise ValueError("M/M/1 requires lambda < mu")
    rho = lam / mu
    wq = lam / (mu * (mu - lam))
    w = wq + 1 / mu
    return {"theory_utilization": rho, "theory_Wq": wq,
            "theory_W": w, "theory_Lq": lam * wq, "theory_L": lam * w}


def theoretical_mmc(lam, mu, c):
    if c < 1 or lam >= c * mu:
        raise ValueError("M/M/c requires c >= 1 and lambda < c*mu")
    a = lam / mu
    rho = lam / (c * mu)
    sum_terms = sum((a ** n) / math.factorial(n) for n in range(c))
    tail = (a ** c) / (math.factorial(c) * (1 - rho))
    p0 = 1 / (sum_terms + tail)
    pw = tail * p0
    wq = pw / (c * mu - lam)
    w = wq + 1 / mu
    return {"theory_utilization": rho, "theory_Wq": wq,
            "theory_W": w, "theory_Lq": lam * wq, "theory_L": lam * w}


def main():
    # Vary arrival rate and server count while keeping service rate fixed.
    scenarios = [(3.0, 1), (4.0, 1), (5.0, 1),
                 (3.0, 3), (4.0, 3), (5.0, 3)]
    rows = []
    for lam, c in scenarios:
        theory = theoretical_mm1(lam, MU) if c == 1 else theoretical_mmc(lam, MU, c)
        for rep in range(REPLICATIONS):
            result = run_simulation(SimulationConfig(
                lam=lam, mu=MU, c=c, T=T, seed=42 + rep
            ))
            m = result["metrics"]
            rows.append({
                "lambda": lam, "mu": MU, "servers": c,
                "replication": rep + 1,
                "total_arrivals": m["total_arrivals"],
                "average_waiting_time": m["average_waiting_time"],
                "average_time_in_system": m["average_time_in_system"],
                "average_queue_length": m["average_queue_length"],
                "server_utilization": m["server_utilization"],
                "throughput": m["throughput"],
                **theory,
            })

    raw = pd.DataFrame(rows)
    raw.to_csv("team5_replications.csv", index=False)
    metrics = ["average_waiting_time", "average_time_in_system",
               "average_queue_length", "server_utilization", "throughput"]
    summary = raw.groupby(["lambda", "mu", "servers"])[metrics].agg(["mean", "std"]).reset_index()
    summary.to_csv("team5_summary.csv", index=False)
    print("Saved team5_replications.csv and team5_summary.csv")
    print("\nMean simulation results by scenario:")
    print(summary.to_string(index=False))
    print("\nTheoretical reference values are included in team5_replications.csv.")


if __name__ == "__main__":
    main()

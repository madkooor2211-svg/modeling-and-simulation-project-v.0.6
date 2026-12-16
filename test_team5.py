"""Additional verification checks for the DataCore model (Team 5)."""
import unittest
from simulation import SimulationConfig, run_simulation
from team5_experiments import theoretical_mm1, theoretical_mmc


class TestTeam5(unittest.TestCase):
    def test_theoretical_mm1_baseline(self):
        values = theoretical_mm1(4, 6)
        self.assertAlmostEqual(values["theory_utilization"], 2/3)
        self.assertAlmostEqual(values["theory_Wq"], 1/3)
        self.assertAlmostEqual(values["theory_W"], 0.5)

    def test_theoretical_mmc_baseline(self):
        values = theoretical_mmc(4, 6, 3)
        self.assertAlmostEqual(values["theory_utilization"], 4/18)
        self.assertAlmostEqual(values["theory_Wq"], 0.00232296, places=6)

    def test_changed_arrival_rates_run(self):
        for lam, c in [(3, 1), (5, 1), (3, 3), (5, 3)]:
            result = run_simulation(SimulationConfig(lam=lam, mu=6, c=c, T=100, seed=10))
            self.assertGreater(result["metrics"]["total_arrivals"], 0)

    def test_event_counts_match_request_counts(self):
        result = run_simulation(SimulationConfig(c=2, T=100, seed=21))
        events = result["events"]
        arrivals = sum(e["event"] == "arrival" for e in events)
        starts = sum(e["event"] == "service_start" for e in events)
        completions = sum(e["event"] == "completion" for e in events)
        self.assertEqual(arrivals, result["metrics"]["total_arrivals"])
        self.assertEqual(starts, arrivals)
        self.assertEqual(completions, arrivals)


if __name__ == "__main__":
    unittest.main()

"""Task 3.6: Basic verification tests for the DataCore simulation."""
import unittest
from simulation import SimulationConfig, run_simulation

class TestDataCoreSimulation(unittest.TestCase):
    def test_m_m_1_runs_and_has_valid_metrics(self):
        result = run_simulation(SimulationConfig(c=1, T=100, seed=42))
        self.assertGreater(result["metrics"]["total_arrivals"], 0)
        self.assertGreaterEqual(result["metrics"]["average_waiting_time"], 0)
        self.assertGreaterEqual(result["metrics"]["average_queue_length"], 0)
        self.assertGreaterEqual(result["metrics"]["server_utilization"], 0)
        self.assertLessEqual(result["metrics"]["server_utilization"], 1)

    def test_m_m_3_runs_and_has_valid_utilization(self):
        result = run_simulation(SimulationConfig(c=3, T=100, seed=42))
        self.assertGreater(result["metrics"]["total_arrivals"], 0)
        self.assertGreaterEqual(result["metrics"]["server_utilization"], 0)
        self.assertLessEqual(result["metrics"]["server_utilization"], 1)

    def test_each_arrival_has_one_completion_after_drain(self):
        result = run_simulation(SimulationConfig(c=2, T=100, seed=7))
        requests = result["requests"]
        self.assertEqual(len(requests), result["metrics"]["total_arrivals"])
        for row in requests:
            self.assertIsNotNone(row["service_start_time"])
            self.assertIsNotNone(row["completion_time"])
            self.assertGreaterEqual(row["service_start_time"], row["arrival_time"])
            self.assertGreaterEqual(row["completion_time"], row["service_start_time"])

    def test_fixed_seed_is_repeatable(self):
        config = SimulationConfig(c=1, T=100, seed=123)
        first = run_simulation(config)["metrics"]
        second = run_simulation(config)["metrics"]
        self.assertEqual(first, second)

    def test_unstable_configuration_is_rejected(self):
        with self.assertRaises(ValueError):
            run_simulation(SimulationConfig(lam=20, mu=6, c=1, T=100))

if __name__ == "__main__":
    unittest.main()

"""Task 3.5: Small, readable helpers for reporting simulation performance."""
def summarize(result):
    """Return the metrics dictionary produced by run_simulation."""
    return dict(result["metrics"])

def print_summary(metrics):
    print("\nDataCore Simulation Results")
    print("-" * 36)
    for key, value in metrics.items():
        if isinstance(value, float):
            print(f"{key:32s}: {value:.4f}")
        else:
            print(f"{key:32s}: {value}")

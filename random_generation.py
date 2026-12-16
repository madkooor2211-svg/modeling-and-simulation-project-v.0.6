"""Task 2.2: Generate exponential interarrival and service-time samples."""
import numpy as np
import matplotlib.pyplot as plt

LAMBDA = 4.0
MU = 6.0
NUMBER_OF_SAMPLES = 10_000
RANDOM_SEED = 42

def generate_random_times(lam=LAMBDA, mu=MU,
                          number_of_samples=NUMBER_OF_SAMPLES, seed=RANDOM_SEED):
    if lam <= 0 or mu <= 0 or number_of_samples <= 0:
        raise ValueError("Rates and sample count must be positive.")
    rng = np.random.default_rng(seed)
    interarrival = rng.exponential(scale=1 / lam, size=number_of_samples)
    service = rng.exponential(scale=1 / mu, size=number_of_samples)
    return interarrival, service

def main():
    interarrival, service = generate_random_times()
    print("Theoretical mean interarrival:", 1 / LAMBDA)
    print("Sample mean interarrival:", round(float(interarrival.mean()), 4))
    print("Theoretical mean service:", 1 / MU)
    print("Sample mean service:", round(float(service.mean()), 4))

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].hist(interarrival, bins=40, density=True)
    axes[0].set(title="Interarrival Times ~ Exponential(lambda)",
                xlabel="Time (minutes)", ylabel="Density")
    axes[1].hist(service, bins=40, density=True)
    axes[1].set(title="Service Times ~ Exponential(mu)",
                xlabel="Time (minutes)", ylabel="Density")
    fig.tight_layout()
    fig.savefig("Task2_2_Histograms.png", dpi=180)
    plt.show()

if __name__ == "__main__":
    main()

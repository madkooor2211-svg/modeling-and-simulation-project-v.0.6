"""Task 3.2: Generate Poisson arrivals through exponential interarrival times."""
def arrival_process(env, lam, observation_time, create_request, rng):
    """Create requests only during [0, observation_time].

    A Poisson process with rate lam has exponential interarrival times
    with mean 1 / lam.
    """
    if lam <= 0:
        raise ValueError("Arrival rate lambda must be positive.")

    request_id = 0
    while True:
        interarrival = float(rng.exponential(scale=1.0 / lam))
        yield env.timeout(interarrival)
        if env.now > observation_time:
            break
        request_id += 1
        create_request(request_id, env.now)

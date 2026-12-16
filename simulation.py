"""DataCore discrete-event simulation: M/M/1 and M/M/c using SimPy."""
from dataclasses import dataclass
import numpy as np
import simpy
from arrival_process import arrival_process

@dataclass(frozen=True)
class SimulationConfig:
    lam: float = 4.0          # arrivals per minute
    mu: float = 6.0           # service rate per server, per minute
    c: int = 1                # number of identical servers
    T: float = 1000.0         # observation interval, minutes
    seed: int = 42

    def validate(self):
        if self.lam <= 0 or self.mu <= 0:
            raise ValueError("lambda and mu must be positive.")
        if self.c < 1:
            raise ValueError("c must be at least 1.")
        if self.T <= 0:
            raise ValueError("T must be positive.")
        if self.lam >= self.c * self.mu:
            raise ValueError("Unstable system: require lambda < c * mu.")

def run_simulation(config: SimulationConfig):
    """Run arrivals during [0,T], then drain all requests already arrived.

    Waiting/system-time statistics include every request arriving during
    [0,T]. Queue length and utilization are measured over [0,T] only.
    Throughput counts completions occurring during [0,T], divided by T.
    """
    config.validate()
    rng = np.random.default_rng(config.seed)
    env = simpy.Environment()
    resource = simpy.Resource(env, capacity=config.c)

    request_rows = []
    event_rows = []
    free_servers = list(range(1, config.c + 1))
    busy_intervals = []

    def log_event(event_type, request_id, server_id=None):
        event_rows.append({
            "time": float(env.now),
            "event": event_type,
            "request_id": request_id,
            "server_id": server_id,
            "queue_length": len(resource.queue),
            "busy_servers": resource.count,
        })

    def handle_request(request_id, arrival_time):
        row = {
            "request_id": request_id,
            "arrival_time": float(arrival_time),
            "service_start_time": None,
            "completion_time": None,
            "waiting_time": None,
            "service_time": None,
            "system_time": None,
            "server_id": None,
        }
        request_rows.append(row)

        with resource.request() as req:
            # Log after requesting the resource so queue_length includes this
            # request when all servers are busy.
            log_event("arrival", request_id)
            yield req
            # A server slot is assigned only after the resource grants access.
            server_id = free_servers.pop(0)
            start = float(env.now)
            service_time = float(rng.exponential(scale=1.0 / config.mu))
            row["service_start_time"] = start
            row["service_time"] = service_time
            row["waiting_time"] = start - float(arrival_time)
            row["server_id"] = server_id
            log_event("service_start", request_id, server_id)

            yield env.timeout(service_time)
            completion = float(env.now)
            row["completion_time"] = completion
            row["system_time"] = completion - float(arrival_time)
            busy_intervals.append((start, completion, server_id))
            log_event("completion", request_id, server_id)
            free_servers.append(server_id)
            free_servers.sort()

    def create_request(request_id, arrival_time):
        env.process(handle_request(request_id, arrival_time))

    env.process(arrival_process(
        env, config.lam, config.T, create_request, rng
    ))

    # Stop at T: no more arrivals are generated in the observation interval.
    env.run(until=config.T)
    # Finish the pending arrival generator and drain all requests already created.
    env.run()

    # A request's waiting interval contributes one unit to queue area.
    queue_area = 0.0
    for row in request_rows:
        start = row["service_start_time"]
        arrival = row["arrival_time"]
        queue_area += max(0.0, min(start, config.T) - min(arrival, config.T))

    busy_time_by_server = {server_id: 0.0 for server_id in range(1, config.c + 1)}
    for start, end, server_id in busy_intervals:
        clipped_start = max(0.0, start)
        clipped_end = min(config.T, end)
        if clipped_end > clipped_start:
            busy_time_by_server[server_id] += clipped_end - clipped_start

    completed_in_window = sum(
        1 for row in request_rows if row["completion_time"] <= config.T
    )
    n = len(request_rows)
    average_waiting = (
        sum(row["waiting_time"] for row in request_rows) / n if n else 0.0
    )
    average_system = (
        sum(row["system_time"] for row in request_rows) / n if n else 0.0
    )
    average_queue = queue_area / config.T
    average_utilization = (
        sum(busy_time_by_server.values()) / (config.c * config.T)
    )
    metrics = {
        "lambda": config.lam,
        "mu": config.mu,
        "servers": config.c,
        "observation_time": config.T,
        "total_arrivals": n,
        "total_completed": sum(
            1 for row in request_rows if row["completion_time"] is not None
        ),
        "completed_during_observation": completed_in_window,
        "average_waiting_time": average_waiting,
        "average_time_in_system": average_system,
        "average_queue_length": average_queue,
        "server_utilization": average_utilization,
        "throughput": completed_in_window / config.T,
        "drain_end_time": float(env.now),
    }

    return {
        "metrics": metrics,
        "requests": request_rows,
        "events": event_rows,
        "busy_time_by_server": busy_time_by_server,
    }

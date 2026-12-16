"""Task 3.1: A tiny SimPy example showing Environment, Process, Resource and timeout."""
import simpy

def request_process(env, server, request_id, service_time):
    print(f"{env.now:.2f}: Request {request_id} arrives")
    with server.request() as req:
        yield req
        print(f"{env.now:.2f}: Request {request_id} starts service")
        yield env.timeout(service_time)
        print(f"{env.now:.2f}: Request {request_id} completes")

def main():
    env = simpy.Environment()
    server = simpy.Resource(env, capacity=1)
    for request_id, service_time in enumerate([3, 2, 1], start=1):
        env.process(request_process(env, server, request_id, service_time))
    env.run()

if __name__ == "__main__":
    main()

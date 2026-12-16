# modeling-and-simulation-project-v.0.6
# DataCore Simulator

An interactive web app for simulating a data-center request queue (**M/M/1** and **M/M/c**) with [SimPy](https://simpy.readthedocs.io/) and [Streamlit](https://streamlit.io/). Change the arrival rate, service rate, number of servers and simulation time, then explore the results with live charts and compare them with queueing theory.

## Features

- **Live mode** – results re-run automatically as you move the sliders.
- **Scenario presets** – baseline M/M/1 and M/M/3, light load, heavy load.
- **Key metrics** – Average Waiting Time, Average Time in System, Average Queue Length, Server Utilization and Throughput, each shown with its difference from the theoretical value.
- **Interactive charts** – hover tooltips, zoom and pan, plus a time-window slider for the queue-length chart; waiting-time and time-in-system distributions; cumulative arrivals vs completions; utilization per server.
- **Inspect a moment** – freeze the simulation at any time *t* and see what each server is doing and who is waiting.
- **Simulation vs Theory** – compares each run with M/M/1 and Erlang-C (M/M/c) formulas.
- **Sweep** – runs many simulations while varying λ or the number of servers and plots them against theory.
- **Data export** – view and download the request log and event log as CSV.
- **Input validation** – unstable settings (λ ≥ c·μ) are rejected with a clear message.

## Model

| Symbol | Meaning | Baseline |
|---|---|---|
| λ | Arrival rate (requests/minute) | 4 |
| μ | Service rate per server (requests/minute) | 6 |
| c | Number of servers | 1 or 3 |
| T | Observation time (minutes) | 1000 |
| seed | Random seed | 42 |

Arrivals are Poisson (exponential interarrival times) and service times are exponential.

Policy:
- Arrivals are generated only during `[0, T]`.
- Requests that have already arrived are allowed to finish (drain period).
- Waiting time and time in system use all requests that arrived during `[0, T]`.
- Queue length and utilization are measured over `[0, T]`.
- Throughput = completions during `[0, T]` divided by `T`.

## Project structure

```
app.py                 Streamlit interface
app_logic.py           Glue between the UI and the simulation (no Streamlit code)
app_charts.py          Interactive Altair charts and the color palette
simulation.py          SimPy model (M/M/1 and M/M/c)
arrival_process.py     Poisson arrival generator
team5_experiments.py   Theoretical M/M/1 and M/M/c formulas, replication experiments
requirements.txt       Python dependencies
.streamlit/config.toml Dark theme (optional)
```



The app opens at <http://localhost:8501>. Stop it with `Ctrl + C`.

## Using the app

1. Pick a **Scenario preset** or set λ, μ, c, T and the seed in the sidebar.
2. With **Live mode** on, results update immediately. With it off, press **Run**.
3. Explore the tabs: **Charts**, **Inspect a moment**, **Simulation vs Theory**, **Sweep** and **Data**.
4. Press **Reset** to return to the baseline values.


## Tech stack

Python · SimPy · NumPy · pandas · Streamlit · Altair

## Team

Add your team members' names here.
1-Ahmed Madkour Bakr
2-Joy Nashaat Shafik
3-Abanoub Nasr Lamay
4-Nadeen Emad Eldin
5-Mary Raafat Hassn
6-Aya AbdelMoneim
7-Roaa Amged Ahmed 
8-Jihad wael khalaf
9-Mariam ismail
10-Rawan Ayman

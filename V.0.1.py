"""DataCore Simulator - interactive Streamlit front end.  Run:  streamlit run app.py"""
import streamlit as st

import app_charts as charts
import app_logic as logic

P = charts.PAL

st.set_page_config(page_title="DataCore Simulator", page_icon="🖥️", layout="wide")

st.markdown(f"""
<style>
.stApp {{ background: radial-gradient(circle at 20% 0%, {P['deep']}55 0%, {P['night']} 45%); }}
[data-testid="stSidebar"] {{ background: {P['night']}; border-right: 1px solid {P['deep']}; }}
[data-testid="stMetric"] {{
    background: linear-gradient(145deg, {P['deep']}cc, {P['night']});
    border: 1px solid {P['steel']}55; border-left: 4px solid {P['orange']};
    border-radius: 10px; padding: 14px 16px;
}}
[data-testid="stMetricLabel"] {{ color: {P['mist']}; }}
[data-testid="stMetricValue"] {{ color: {P['ice']}; }}
h1, h2, h3 {{ color: {P['ice']}; }}
.stTabs [data-baseweb="tab"] {{ color: {P['mist']}; }}
.stTabs [aria-selected="true"] {{ color: {P['orange']}; }}
.hero {{ padding: 6px 0 14px 0; }}
.hero p {{ color: {P['mist']}; margin: 0; }}
.srv {{ border-radius: 10px; padding: 14px; text-align: center; font-weight: 600; }}
.srv.busy {{ background: {P['orange']}; color: {P['ice']}; }}
.srv.idle {{ background: {P['deep']}; color: {P['mist']}; }}
.srv small {{ display: block; font-weight: 400; opacity: .85; }}
.chip {{ display: inline-block; background: {P['deep']}; color: {P['ice']};
         border: 1px solid {P['steel']}; border-radius: 999px;
         padding: 2px 10px; margin: 2px; font-size: 0.82rem; }}
</style>
""", unsafe_allow_html=True)

# ---------- state ----------
for key, value in logic.DEFAULTS.items():
    st.session_state.setdefault(key, value)
st.session_state.setdefault("result", None)
st.session_state.setdefault("last_params", None)
st.session_state.setdefault("sweep", None)
st.session_state.setdefault("live", True)
st.session_state.setdefault("preset", "Baseline M/M/1")


def reset():
    for key, value in logic.DEFAULTS.items():
        st.session_state[key] = value
    st.session_state.update(result=None, last_params=None, sweep=None,
                            preset="Baseline M/M/1")


def apply_preset():
    values = logic.PRESETS[st.session_state["preset"]]
    if values:
        st.session_state.update(values)


@st.cache_data(show_spinner=False, max_entries=20)
def cached_run(lam, mu, c, T, seed):
    return logic.run(lam, mu, c, T, seed)


@st.cache_data(show_spinner=False, max_entries=10)
def cached_sweep(kind, lam, mu, c, T, seed):
    return logic.sweep(kind, lam, mu, c, T, seed)


# ---------- sidebar ----------
with st.sidebar:
    st.header("⚙️ Parameters")
    st.selectbox("Scenario preset", list(logic.PRESETS), key="preset", on_change=apply_preset)
    st.slider("Arrival rate λ (requests/min)", 0.5, 30.0, step=0.5, key="lam")
    st.slider("Service rate μ (requests/min/server)", 0.5, 30.0, step=0.5, key="mu")
    st.slider("Number of servers (c)", 1, 10, key="c")
    st.slider("Simulation time T (minutes)", 100, logic.MAX_T, step=100, key="T")
    st.number_input("Random seed", min_value=0, step=1, key="seed")
    st.toggle("⚡ Live mode (re-run on every change)", key="live")

    lam, mu, c = st.session_state["lam"], st.session_state["mu"], st.session_state["c"]
    T, seed = st.session_state["T"], st.session_state["seed"]
    error = logic.validate_params(lam, mu, c, T)
    if error:
        st.error(error)
    else:
        st.caption(f"Traffic intensity ρ = λ/(c·μ) = **{lam / (c * mu):.2f}**")

    left, right = st.columns(2)
    run_clicked = left.button("▶ Run", type="primary", disabled=error is not None,
                              use_container_width=True)
    right.button("↺ Reset", on_click=reset, use_container_width=True)

# ---------- run ----------
params = (float(lam), float(mu), int(c), int(T), int(seed))
live_due = st.session_state["live"] and st.session_state["last_params"] != params
if error is None and (run_clicked or live_due or st.session_state["result"] is None):
    try:
        with st.spinner("Running simulation..."):
            st.session_state["result"] = cached_run(*params)
            st.session_state["last_params"] = params
    except ValueError as exc:
        st.session_state["result"] = None
        st.error(str(exc))

# ---------- header ----------
st.markdown('<div class="hero"><h1>🖥️ DataCore Simulator</h1>'
            '<p>Discrete-event simulation of an M/M/c queue — Poisson arrivals, '
            'exponential service, built with SimPy.</p></div>', unsafe_allow_html=True)

result = st.session_state["result"]
if error:
    st.warning("Fix the parameters in the sidebar to see results.")
    st.stop()
if result is None:
    st.info("Press **Run** in the sidebar.")
    st.stop()

cfg, m, th = result["config"], result["metrics"], result["theory"]
stale = st.session_state["last_params"] != params
st.subheader(f"M/M/{cfg.c}  ·  λ={cfg.lam:g}  ·  μ={cfg.mu:g}  ·  T={cfg.T:g}  ·  seed={cfg.seed}")
if stale:
    st.warning("Parameters changed — press **Run** (or turn on Live mode) to update the results.")

cols = st.columns(5)
fmt = {"wait": "{:.4f} min", "system": "{:.4f} min", "queue": "{:.4f}",
       "util": "{:.2%}", "thr": "{:.3f} req/min"}
short = {"wait": "Average Waiting Time", "system": "Average Time in System",
         "queue": "Average Queue Length", "util": "Server Utilization",
         "thr": "Throughput"}
for col, (key, _, sim_key, th_key) in zip(cols, logic.METRICS):
    diff = m[sim_key] - th[th_key]
    col.metric(short[key], fmt[key].format(m[sim_key]),
               delta=f"{diff:+.4f} vs theory", delta_color="off")
st.caption(f"{m['total_arrivals']:,} requests arrived during [0, T]; the system drained "
           f"until t = {m['drain_end_time']:.2f} min so every request finished.")

tab_charts, tab_moment, tab_theory, tab_sweep, tab_data = st.tabs(
    ["📈 Charts", "🎬 Inspect a moment", "🔬 Simulation vs Theory", "🧪 Sweep", "🗂 Data"])

# ---------- charts ----------
with tab_charts:
    drain = float(m["drain_end_time"])
    win = st.slider("Time window (minutes)", 0.0, drain, (0.0, min(200.0, drain)), step=1.0)
    field = st.radio("Queue chart shows", ["queue_length", "busy_servers"], horizontal=True,
                     format_func=lambda f: "Queue length" if f == "queue_length" else "Busy servers")
    series = logic.queue_series(result["events"], win[0], win[1])
    st.altair_chart(charts.queue_chart(series, field, cfg.T, win),
                    use_container_width=True, theme=None)

    a, b = st.columns(2)
    wt, sy = result["requests"]["waiting_time"], result["requests"]["system_time"]
    a.altair_chart(charts.histogram_chart(logic.histogram(wt), wt.mean(),
                                          "Waiting time distribution",
                                          "Waiting time (minutes)", charts.PAL["steel"]),
                   use_container_width=True, theme=None)
    b.altair_chart(charts.histogram_chart(logic.histogram(sy), sy.mean(),
                                          "Time in system distribution",
                                          "Time in system (minutes)", charts.PAL["mist"]),
                   use_container_width=True, theme=None)
    a, b = st.columns(2)
    a.altair_chart(charts.cumulative_chart(logic.cumulative_series(result["requests"])),
                   use_container_width=True, theme=None)
    b.altair_chart(charts.server_util_chart(result["server_util"]),
                   use_container_width=True, theme=None)

# ---------- inspect a moment ----------
with tab_moment:
    st.write("Drag the slider to freeze the simulation at any time and see what every server is doing.")
    t = st.slider("Time t (minutes)", 0.0, float(cfg.T), float(cfg.T) / 2, step=0.1)
    snap = logic.state_at(result, t)
    busy = sum(v is not None for v in snap["servers"].values())
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Arrived so far", snap["arrived"])
    k2.metric("In service", busy)
    k3.metric("Waiting in queue", len(snap["waiting"]))
    k4.metric("Completed", snap["completed"])

    srv_cols = st.columns(min(cfg.c, 5))
    for i, (sid, req) in enumerate(snap["servers"].items()):
        cls, text = ("busy", f"Request #{req}") if req is not None else ("idle", "idle")
        srv_cols[i % len(srv_cols)].markdown(
            f'<div class="srv {cls}">Server {sid}<small>{text}</small></div>',
            unsafe_allow_html=True)
    st.write("")
    if snap["waiting"]:
        st.write("**Queue (front first):**")
        chips = "".join(f'<span class="chip">#{rid} · {w:.2f} min</span>'
                        for rid, w in snap["waiting"][:15])
        more = len(snap["waiting"]) - 15
        st.markdown(chips + (f' <span class="chip">+{more} more</span>' if more > 0 else ""),
                    unsafe_allow_html=True)
    else:
        st.caption("The queue is empty at this moment.")

# ---------- theory ----------
with tab_theory:
    st.write("Theoretical steady-state values (M/M/1, or Erlang-C for M/M/c) next to this run. "
             "One run differs from theory by random noise; a longer T narrows the gap.")
    st.dataframe(logic.comparison_table(result), hide_index=True, use_container_width=True)

# ---------- sweep ----------
with tab_sweep:
    st.write("Run many simulations at once while varying one parameter, and compare with theory.")
    kind_label = st.radio("Vary", ["Arrival rate λ", "Number of servers c"], horizontal=True)
    kind = "lam" if kind_label.startswith("Arrival") else "c"
    st.caption(f"Uses your current μ, seed and T (capped at {logic.SWEEP_MAX_T:,} min). "
               + ("λ goes from 10% to 95% of c·μ." if kind == "lam"
                  else "Only server counts that keep the system stable are run."))
    if st.button("▶ Run sweep"):
        with st.spinner("Running sweep..."):
            df = cached_sweep(kind, cfg.lam, cfg.mu, cfg.c, cfg.T, cfg.seed)
        st.session_state["sweep"] = {"kind": kind, "df": df}
    sw = st.session_state["sweep"]
    if sw is not None:
        if sw["df"].empty:
            st.warning("No stable configuration to run for these settings.")
        else:
            labels = {key: label for key, label, _, _ in logic.METRICS}
            key = st.selectbox("Metric", list(labels), format_func=labels.get)
            xlabel = "Arrival rate λ" if sw["kind"] == "lam" else "Number of servers"
            st.altair_chart(charts.sweep_chart(sw["df"], key, labels[key], xlabel),
                            use_container_width=True, theme=None)
            st.dataframe(sw["df"].round(4), hide_index=True, use_container_width=True)

# ---------- data ----------
with tab_data:
    st.write("**Request log**")
    st.dataframe(result["requests"], use_container_width=True, height=300)
    st.download_button("Download requests CSV", result["requests"].to_csv(index=False),
                       file_name=f"requests_mm{cfg.c}.csv", mime="text/csv")
    with st.expander("Event log"):
        st.dataframe(result["events"], use_container_width=True, height=300)
        st.download_button("Download events CSV", result["events"].to_csv(index=False),
                           file_name=f"events_mm{cfg.c}.csv", mime="text/csv")

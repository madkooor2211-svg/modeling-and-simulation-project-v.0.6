"""DataCore Simulator - Streamlit front end.  Run:  streamlit run app.py"""
import streamlit as st

import app_logic as logic

st.set_page_config(page_title="DataCore Simulator", page_icon="🖥️", layout="wide")

# ---------- state ----------
for key, value in logic.DEFAULTS.items():
    st.session_state.setdefault(key, value)
st.session_state.setdefault("result", None)


def reset():
    for key, value in logic.DEFAULTS.items():
        st.session_state[key] = value
    st.session_state["result"] = None


# ---------- sidebar inputs ----------
with st.sidebar:
    st.header("Parameters")
    st.number_input("Arrival rate λ (requests/min)", min_value=0.1, max_value=100.0,
                    step=0.5, key="lam")
    st.number_input("Service rate μ (requests/min/server)", min_value=0.1, max_value=100.0,
                    step=0.5, key="mu")
    st.number_input("Number of servers (c)", min_value=1, max_value=20, step=1, key="c")
    st.number_input("Simulation time T (minutes)", min_value=1.0,
                    max_value=float(logic.MAX_T), step=100.0, key="T")
    st.number_input("Random seed", min_value=0, step=1, key="seed")

    error = logic.validate_params(st.session_state["lam"], st.session_state["mu"],
                                  st.session_state["c"], st.session_state["T"])
    if error:
        st.error(error)

    left, right = st.columns(2)
    run_clicked = left.button("▶ Run", type="primary", disabled=error is not None,
                              use_container_width=True)
    right.button("↺ Reset", on_click=reset, use_container_width=True)

# ---------- run ----------
if run_clicked and error is None:
    try:
        with st.spinner("Running simulation..."):
            st.session_state["result"] = logic.run(
                st.session_state["lam"], st.session_state["mu"], st.session_state["c"],
                st.session_state["T"], st.session_state["seed"])
    except ValueError as exc:  # config rejected by the simulation itself
        st.session_state["result"] = None
        st.error(str(exc))

# ---------- main page ----------
st.title("🖥️ DataCore Simulator")
st.caption("Discrete-event simulation of an M/M/c queue (Poisson arrivals, "
           "exponential service) built with SimPy.")

result = st.session_state["result"]
if result is None:
    st.info("Choose the parameters in the sidebar and press **Run**.")
    st.stop()

cfg, m = result["config"], result["metrics"]
st.subheader(f"Results: M/M/{cfg.c}  ·  λ={cfg.lam:g}, μ={cfg.mu:g}, T={cfg.T:g}, seed={cfg.seed}")

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Average Waiting Time", f"{m['average_waiting_time']:.4f} min")
c2.metric("Average Time in System", f"{m['average_time_in_system']:.4f} min")
c3.metric("Average Queue Length", f"{m['average_queue_length']:.4f}")
c4.metric("Server Utilization", f"{m['server_utilization'] * 100:.2f}%")
c5.metric("Throughput", f"{m['throughput']:.3f} req/min")
st.caption(f"{m['total_arrivals']:,} requests arrived during [0, T]; the system was drained "
           f"until t = {m['drain_end_time']:.2f} min so every request finished.")

tab_charts, tab_theory, tab_data = st.tabs(["Charts", "Simulation vs Theory", "Data"])

with tab_charts:
    a, b = st.columns(2)
    a.pyplot(logic.fig_queue_over_time(result))
    b.pyplot(logic.fig_cumulative(result))
    a, b = st.columns(2)
    a.pyplot(logic.fig_wait_hist(result))
    b.pyplot(logic.fig_system_hist(result))
    st.pyplot(logic.fig_server_util(result))

with tab_theory:
    st.write("Theoretical steady-state values (M/M/1 or Erlang-C for M/M/c) next to this run. "
             "A single run differs from theory by random noise; longer T narrows the gap.")
    st.dataframe(logic.comparison_table(result), hide_index=True, use_container_width=True)

with tab_data:
    st.write("**Request log**")
    st.dataframe(result["requests"], use_container_width=True, height=300)
    st.download_button("Download requests CSV", result["requests"].to_csv(index=False),
                       file_name=f"requests_mm{cfg.c}.csv", mime="text/csv")
    with st.expander("Event log"):
        st.dataframe(result["events"], use_container_width=True, height=300)
        st.download_button("Download events CSV", result["events"].to_csv(index=False),
                           file_name=f"events_mm{cfg.c}.csv", mime="text/csv")

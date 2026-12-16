"""Interactive Altair charts (hover tooltips, zoom, pan) in the DataCore palette."""
import altair as alt
import pandas as pd

PAL = {
    "ice": "#E5EEED",
    "mist": "#A0BFC4",
    "steel": "#588395",
    "slate": "#526570",
    "deep": "#1D5068",
    "night": "#040F23",
    "orange": "#C45222",
}


def style(chart, height=300):
    """Apply the shared dark look to any chart."""
    return (chart.properties(height=height, background="transparent")
            .configure_view(strokeWidth=0)
            .configure_axis(labelColor=PAL["mist"], titleColor=PAL["ice"],
                            gridColor=PAL["deep"], domainColor=PAL["slate"],
                            tickColor=PAL["slate"], gridOpacity=0.6)
            .configure_legend(labelColor=PAL["ice"], titleColor=PAL["ice"],
                              orient="top")
            .configure_title(color=PAL["ice"], fontSize=15, anchor="start"))


def queue_chart(df, field, T, window):
    """Step line of queue length (or busy servers) with a marker at the end of arrivals."""
    label = "Requests waiting" if field == "queue_length" else "Busy servers"
    line = (alt.Chart(df).mark_line(interpolate="step-after", color=PAL["orange"],
                                    strokeWidth=1.6)
            .encode(x=alt.X("time:Q", title="Time (minutes)",
                            scale=alt.Scale(domain=list(window), nice=False)),
                    y=alt.Y(f"{field}:Q", title=label),
                    tooltip=[alt.Tooltip("time:Q", title="Time", format=".2f"),
                             alt.Tooltip("queue_length:Q", title="Waiting"),
                             alt.Tooltip("busy_servers:Q", title="Busy servers")])
            .interactive())
    layers = [line]
    if window[0] <= T <= window[1]:
        layers.append(alt.Chart(pd.DataFrame({"t": [T]}))
                      .mark_rule(color=PAL["mist"], strokeDash=[5, 4])
                      .encode(x="t:Q"))
    return style(alt.layer(*layers).properties(title="Queue over time (drag to pan, scroll to zoom)"))


def cumulative_chart(df):
    chart = (alt.Chart(df).mark_line(interpolate="step-after", strokeWidth=1.8)
             .encode(x=alt.X("time:Q", title="Time (minutes)"),
                     y=alt.Y("requests:Q", title="Requests (cumulative)"),
                     color=alt.Color("series:N", title=None,
                                     scale=alt.Scale(domain=["Arrivals", "Completions"],
                                                     range=[PAL["mist"], PAL["orange"]])),
                     tooltip=[alt.Tooltip("series:N", title="Series"),
                              alt.Tooltip("time:Q", title="Time", format=".2f"),
                              alt.Tooltip("requests:Q", title="Requests")])
             .properties(title="Cumulative arrivals vs completions")
             .interactive())
    return style(chart)


def histogram_chart(hist, mean, title, xlabel, color):
    bars = (alt.Chart(hist).mark_bar(color=color, stroke=PAL["night"], strokeWidth=0.5)
            .encode(x=alt.X("start:Q", title=xlabel),
                    x2="end:Q",
                    y=alt.Y("count:Q", title="Requests"),
                    tooltip=[alt.Tooltip("start:Q", title="From", format=".3f"),
                             alt.Tooltip("end:Q", title="To", format=".3f"),
                             alt.Tooltip("count:Q", title="Requests")]))
    rule = (alt.Chart(pd.DataFrame({"mean": [mean], "label": [f"mean {mean:.3f}"]}))
            .mark_rule(color=PAL["ice"], strokeDash=[5, 4], strokeWidth=1.5)
            .encode(x="mean:Q", tooltip=[alt.Tooltip("label:N", title="Average")]))
    return style(alt.layer(bars, rule).properties(title=title))


def server_util_chart(util):
    df = pd.DataFrame({"server": [f"Server {k}" for k in util],
                       "utilization": [v * 100 for v in util.values()]})
    base = alt.Chart(df).encode(x=alt.X("server:N", title=None, sort=None,
                                        axis=alt.Axis(labelAngle=0)))
    bars = base.mark_bar(color=PAL["steel"], cornerRadiusTopLeft=4,
                         cornerRadiusTopRight=4).encode(
        y=alt.Y("utilization:Q", title="Busy time (% of T)",
                scale=alt.Scale(domain=[0, 100])),
        tooltip=[alt.Tooltip("server:N", title="Server"),
                 alt.Tooltip("utilization:Q", title="Utilization %", format=".2f")])
    text = base.mark_text(dy=-8, color=PAL["ice"]).encode(
        y="utilization:Q", text=alt.Text("utilization:Q", format=".1f"))
    return style(alt.layer(bars, text).properties(title="Utilization per server"))


def sweep_chart(df, key, label, xlabel):
    """Simulation (points + line) against theory (dashed) across a parameter sweep."""
    long = pd.DataFrame({"x": df["x"], "sim": df[f"sim_{key}"], "theory": df[f"theory_{key}"]})
    x = alt.X("x:Q", title=xlabel)
    sim = (alt.Chart(long).mark_line(color=PAL["orange"], point=alt.OverlayMarkDef(
               color=PAL["orange"], size=70), strokeWidth=2)
           .encode(x=x, y=alt.Y("sim:Q", title=label),
                   tooltip=[alt.Tooltip("x:Q", title=xlabel, format=".3f"),
                            alt.Tooltip("sim:Q", title="Simulation", format=".4f"),
                            alt.Tooltip("theory:Q", title="Theory", format=".4f")]))
    theory = (alt.Chart(long).mark_line(color=PAL["mist"], strokeDash=[6, 4], strokeWidth=2)
              .encode(x=x, y="theory:Q"))
    return style(alt.layer(theory, sim).properties(
        title=f"{label}: simulation (orange) vs theory (dashed)"), height=340)

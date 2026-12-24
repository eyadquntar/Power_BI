"""Individual component: price and demand calendar by month and weekday."""
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from common import BLUES, HOTEL_COLORS, HOTEL_MARKS, HOTEL_PATTERNS, MONTHS, WEEKDAYS, author, need_rows, selected, show, style

METRICS = {"Average daily rate": ",.0f", "Arrivals per day": ",.0f", "Cancellation rate": ".0%"}


def table(df, metric):
    g = df.groupby(["month", "weekday"])
    if metric == "Average daily rate":
        s = g["adr"].mean()
    elif metric == "Cancellation rate":
        s = g["is_canceled"].mean()
    else:  # divide by the number of dates, because July and August appear in three years
        s = g.size() / g["arrival_date"].nunique()
    return s.unstack().reindex(index=MONTHS, columns=WEEKDAYS)


def render(df, data):
    st.title("When is it cheapest or busiest to arrive?")
    author("Shahd Assad", "202211291")
    a, b = st.columns(2)
    metric = a.segmented_control("Show", list(METRICS), default="Average daily rate") or "Average daily rate"
    need_rows(df)
    hotels = sorted(df["hotel"].unique())  # the sidebar may already limit the hotels
    hotel = b.segmented_control("Hotel", ["Both"] + hotels if len(hotels) > 1 else hotels, default=hotels[-1]) or "Both"
    view = df if hotel == "Both" else df[df["hotel"] == hotel]
    need_rows(view)
    fmt, t = METRICS[metric], table(view, metric)
    flat = t.stack()
    hi, lo = flat.idxmax(), flat.idxmin()
    st.success(f"{metric}: highest for **{hi[1]} arrivals in {hi[0]}** ({flat[hi]:{fmt}}), "
               f"lowest for **{lo[1]} arrivals in {lo[0]}** ({flat[lo]:{fmt}}).")
    left, right = st.columns([3, 2])
    with left:
        st.subheader(f"{metric} by month and weekday")
        fig = go.Figure(go.Heatmap(z=t.values[::-1], x=WEEKDAYS, y=MONTHS[::-1], colorscale=BLUES, xgap=2, ygap=2, hoverinfo="skip", texttemplate="%{z:" + fmt + "}",
                                   colorbar=dict(title=metric.replace("Average daily rate", "Daily rate"), tickformat=fmt, thickness=12)))
        fig.add_scatter(x=[i[1] for i in flat.index], y=[i[0] for i in flat.index], mode="markers", text=[f"{v:{fmt}}" for v in flat],
                        marker=dict(size=34, symbol="square", color="rgba(0,0,0,0)"), unselected=dict(marker_opacity=1),
                        hovertemplate="%{x} in %{y}: %{text}<extra></extra>")
        fig.update_yaxes(categoryorder="array", categoryarray=MONTHS[::-1])
        fig.update_xaxes(title="Arrival weekday")
        pick = selected("sh_calendar", "y")
        month = pick[0] if pick and pick[0] in MONTHS else hi[0]
        spot = MONTHS[::-1].index(month)  # outline the month described on the right
        fig.add_shape(type="rect", x0=-0.5, x1=6.5, y0=spot - 0.5, y1=spot + 0.5, line=dict(color="#191919", width=3))
        show(style(fig, 520, False), "sh_calendar", ("points",), f"Heatmap of {metric.lower()} by arrival month and weekday. Darker means higher.")
        st.caption("Click a number to see that month in detail. The outline marks the selected month.")
    with right:
        st.subheader(f"{month}: rate by weekday and hotel")
        m = df[df["month"] == month].groupby(["hotel", "weekday"])["adr"].mean().reset_index()
        m = m.sort_values("weekday", key=lambda s: s.map(WEEKDAYS.index))
        fig = px.line(m, x="weekday", y="adr", color="hotel", markers=True, color_discrete_map=HOTEL_COLORS, **HOTEL_MARKS,
                      category_orders={"weekday": WEEKDAYS}, labels={"weekday": "Arrival weekday", "adr": "Average daily rate", "hotel": ""})
        fig.update_traces(marker_size=8, hovertemplate="<b>%{fullData.name}</b><br>%{x}: %{y:.2f}<extra></extra>")
        fig.update_yaxes(rangemode="tozero")
        show(style(fig, 280), "sh_week", alt=f"Line chart of {month} daily rate by weekday for each hotel.")
        st.markdown(f"**{month} rate in each year**")
        y = df[df["month"] == month].groupby(["year", "hotel"])["adr"].mean().reset_index()
        y["year"] = y["year"].astype(str)
        fig = px.bar(y, x="year", y="adr", color="hotel", barmode="group", color_discrete_map=HOTEL_COLORS, pattern_shape="hotel", pattern_shape_map=HOTEL_PATTERNS, text=y["adr"].map("{:.0f}".format),
                     labels={"year": "Year", "adr": "Average daily rate", "hotel": ""})
        fig.update_traces(textposition="outside", cliponaxis=False, hovertemplate="<b>%{fullData.name}</b><br>%{x}: %{y:.2f}<extra></extra>")
        fig.update_xaxes(type="category")
        show(style(fig, 270), "sh_year", alt=f"Bar chart of {month} daily rate in each year for each hotel.")

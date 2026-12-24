"""Linked overview: selecting in one chart filters the other charts and the headline numbers."""
import plotly.express as px
import streamlit as st

from common import HOTEL_COLORS, HOTEL_MARKS, LEAD_BANDS, RED, margin95, need_rows, selected, show, style


def rate_table(df, column):
    t = df.groupby(column)["is_canceled"].agg(["mean", "size"])
    return t.assign(margin=margin95(t["mean"], t["size"]))


def render(df, data):
    st.title("Hotel booking overview")
    need_rows(df)
    n = st.session_state.setdefault("ov_reset", 0)
    keys = {c: f"ov_{c}_{n}" for c in ("month_start", "market_segment", "lead_band")}
    picks = {"month_start": [str(v)[:10] for v in selected(keys["month_start"], "x")],
             "market_segment": selected(keys["market_segment"], "y"),
             "lead_band": selected(keys["lead_band"], "x")}

    def apply(skip=None):
        out = df
        for column, values in picks.items():
            if values and column != skip:
                series = out[column].dt.strftime("%Y-%m-%d") if column == "month_start" else out[column]
                out = out[series.isin(values)]
        return out

    left, right = st.columns([5, 1], vertical_alignment="center")
    active = [f"{len(v)} {label}" for v, label in zip(picks.values(), ("month(s)", "segment(s)", "lead time band(s)")) if v]
    left.markdown("**Linked charts:** drag across months or click bars. The other charts and numbers follow. "
                  + (f"Selected: {', '.join(active)}." if active else ""))
    if right.button("Clear selection", disabled=not active, width="stretch"):
        st.session_state["ov_reset"] = n + 1
        st.rerun()

    now = apply()
    if now.empty:
        st.warning("No bookings match this selection. Clear the selection to start again.")
    cols = st.columns(5)
    rate, base = now["is_canceled"].mean(), data["is_canceled"].mean()
    lost = now.loc[now["is_canceled"] == 1, "value"].sum()
    if len(now):
        cols[0].metric("Bookings", f"{len(now):,}")
        cols[1].metric("Cancellation rate", f"{rate:.1%}", f"{(rate - base) * 100:+.1f} pts vs all bookings", delta_color="inverse")
        cols[2].metric("Average daily rate", f"{now['adr'].mean():,.2f}")
        cols[3].metric("Average lead time", f"{now['lead_time'].mean():,.0f} days")
        cols[4].metric("Booking value lost", f"{lost / 1e6:,.2f}M", f"{lost / max(now['value'].sum(), 1):.0%} of value", delta_color="off", delta_arrow="off")

    st.subheader("Bookings by arrival month")
    st.caption("Stage 1 chart 4, now interactive")
    monthly = apply("month_start").groupby(["month_start", "hotel"]).size().reset_index(name="bookings")
    fig = px.line(monthly, x="month_start", y="bookings", color="hotel", markers=True, color_discrete_map=HOTEL_COLORS, **HOTEL_MARKS,
                  labels={"month_start": "Arrival month", "bookings": "Bookings", "hotel": "Hotel"})
    fig.update_traces(marker_size=8, line_width=2, hovertemplate="<b>%{fullData.name}</b><br>%{x|%b %Y}: %{y:,} bookings<extra></extra>")
    fig.update_layout(dragmode="select")
    fig.update_yaxes(rangemode="tozero")
    if len(monthly):
        top = monthly.loc[monthly["bookings"].idxmax()]
        fig.add_annotation(x=top["month_start"], y=top["bookings"], text=f"Peak: {top['month_start']:%b %Y}, {top['bookings']:,}",
                           showarrow=True, arrowhead=2, arrowcolor="#666666", ax=0, ay=-28)
    show(style(fig, 340), keys["month_start"], ("points", "box"),
         "Line chart of bookings per arrival month, one line for each hotel, with the peak month labelled.")

    a, b = st.columns(2)
    with a:
        st.subheader("Cancellation rate by segment")
        part = apply("market_segment")
        seg = rate_table(part, "market_segment").reset_index()
        seg = seg[seg["market_segment"] != "Undefined"].sort_values("mean")
        fig = px.bar(seg, x="mean", y="market_segment", text=seg["mean"].map("{:.0%}".format), custom_data=["size", "margin"],
                     labels={"mean": "Cancellation rate", "market_segment": "Market segment"})
        fig.update_traces(marker_color=RED, hovertemplate="%{y}: %{x:.1%} (±%{customdata[1]:.1%}) of %{customdata[0]:,} bookings<extra></extra>")
        if len(part):
            fig.add_vline(x=part["is_canceled"].mean(), line_dash="dot", line_color="#666666",
                          annotation_text=f"Average {part['is_canceled'].mean():.1%}", annotation_position="top")
        fig.update_xaxes(tickformat=".0%")
        style(fig, 360, False).update_layout(margin_t=30)
        show(fig, keys["market_segment"], ("points",), "Bar chart of cancellation rate by market segment, highest at the top, with the average marked.")
    with b:
        st.subheader("Cancellation rate by lead time")
        part = apply("lead_band")
        ld = rate_table(part, "lead_band").reindex(LEAD_BANDS).dropna().reset_index()
        fig = px.bar(ld, x="lead_band", y="mean", text=ld["mean"].map("{:.0%}".format), custom_data=["size", "margin"],
                     labels={"mean": "Cancellation rate", "lead_band": "Lead time in days"})
        fig.update_traces(marker_color=RED, hovertemplate="%{x}: %{y:.1%} (±%{customdata[1]:.1%}) of %{customdata[0]:,} bookings<extra></extra>")
        if len(part):
            fig.add_hline(y=part["is_canceled"].mean(), line_dash="dot", line_color="#666666",
                          annotation_text=f"Average {part['is_canceled'].mean():.1%}", annotation_position="top left")
        fig.update_yaxes(tickformat=".0%")
        fig.update_xaxes(tickvals=LEAD_BANDS, ticktext=[band.removesuffix(" days") for band in LEAD_BANDS])
        show(style(fig, 360, False), keys["lead_band"], ("points",), "Bar chart of cancellation rate by lead time band, from 0 to 7 days up to 181 days or more, with the average marked.")
    st.caption("Hover shows the 95% margin (±). These rates describe past bookings; they do not prove that a segment or lead time causes cancellations.")

    with st.expander("See the numbers behind the monthly chart"):
        st.dataframe(monthly.assign(month=monthly["month_start"].dt.strftime("%b %Y"))[["month", "hotel", "bookings"]],
                     hide_index=True, width="stretch")
    with st.expander("About the data"):
        st.markdown("""
- **Source:** Hotel Booking Demand (Kaggle), one city hotel and one resort hotel, arrivals July 2015 to August 2017.
- **Cleaning, same as Stage 1:** missing children set to 0, missing country set to Unknown, missing agent and company set to 0, duplicate rows removed. 87,396 bookings remain.
- **Booking value** is daily rate × nights. It is an estimate, not recorded income. The data does not name a currency.
- **Limits:** July and August appear in three years and the other months in two, so compare months by averages, not totals.
""")

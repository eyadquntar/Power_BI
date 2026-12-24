"""Individual component: cancellation risk by any two booking features."""
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from common import BLUES, GREY, LEAD_BANDS, MONTHS, RED, author, margin95, need_rows, selected, show, style

FEATURES = {"Lead time": "lead_band", "Special requests": "requests", "Market segment": "market_segment",
            "Customer type": "customer_type", "Deposit type": "deposit_type", "Arrival month": "month", "Hotel": "hotel"}
ORDER = {"lead_band": LEAD_BANDS, "month": MONTHS, "requests": ["0", "1", "2", "3+"]}


def render(df, data):
    st.title("Which bookings are most likely to cancel?")
    author("Eyad Quntar", "202211192")
    need_rows(df)
    a, b, c = st.columns(3)
    row = a.selectbox("Rows", list(FEATURES), index=0)
    col = b.selectbox("Columns", [f for f in FEATURES if f != row], index=0)
    minimum = c.slider("Hide groups with fewer bookings than", 10, 500, 100, 10,
                       help="Small groups give unreliable rates.")
    r, k = FEATURES[row], FEATURES[col]
    g = df.groupby([r, k])["is_canceled"].agg(rate="mean", bookings="size").reset_index()
    big = g[g["bookings"] >= minimum]
    if big.empty:
        st.warning("Every group is smaller than the minimum. Lower the minimum or widen the filters.")
        return
    rows = [v for v in ORDER.get(r, sorted(g[r].unique())) if v in set(big[r])]
    cols = [v for v in ORDER.get(k, sorted(g[k].unique())) if v in set(big[k])]
    rate = big.pivot(index=r, columns=k, values="rate").reindex(index=rows, columns=cols)

    hi, lo = big.loc[big["rate"].idxmax()], big.loc[big["rate"].idxmin()]
    st.success(f"Highest risk: **{row} {hi[r]}, {col} {hi[k]}** at **{hi['rate']:.0%}** of {hi['bookings']:,} bookings. "
               f"Lowest: **{row} {lo[r]}, {col} {lo[k]}** at **{lo['rate']:.0%}** of {lo['bookings']:,}.")

    left, right = st.columns([3, 2])
    with left:
        st.subheader("Cancellation rate")
        # The heatmap draws colours and numbers. Invisible markers on top catch clicks, which Streamlit reports.
        fig = go.Figure(go.Heatmap(z=rate.values[::-1], x=cols, y=rows[::-1], colorscale=BLUES, zmin=0, texttemplate="%{z:.0%}",
                                   xgap=2, ygap=2, colorbar=dict(title="Canceled", tickformat=".0%", thickness=12), hoverinfo="skip"))
        fig.add_scatter(x=big[k], y=big[r], mode="markers", customdata=big[["rate", "bookings"]],
                        marker=dict(size=44, symbol="square", color="rgba(0,0,0,0)"),
                        hovertemplate=f"{row}: %{{y}}<br>{col}: %{{x}}<br>%{{customdata[0]:.1%}} canceled of %{{customdata[1]:,}}<extra></extra>",
                        unselected=dict(marker_opacity=1))
        fig.update_xaxes(type="category", title=col, categoryorder="array", categoryarray=cols)
        fig.update_yaxes(type="category", title=row, categoryorder="array", categoryarray=rows[::-1])
        key = f"ey_{r}_{k}"
        x, y = selected(key, "x"), selected(key, "y")
        x, y = (x[0], y[0]) if x and y else (hi[k], hi[r])
        if x in cols and y in rows:  # outline the group described on the right
            fig.add_shape(type="rect", x0=cols.index(x) - 0.5, x1=cols.index(x) + 0.5, y0=rows[::-1].index(y) - 0.5, y1=rows[::-1].index(y) + 0.5,
                          line=dict(color="#191919", width=3))
        show(style(fig, 440, False), key, ("points",),
             f"Heatmap of cancellation rate by {row.lower()} and {col.lower()}. Darker cells cancel more often.")
        st.caption("Click a number to compare that group with everything else. The outline marks the selected group. Blank cells are below the minimum size.")
    with right:
        st.subheader("Selected group")
        st.markdown(f"**{row}:** {y}  \n**{col}:** {x}")
        mask = (df[r] == y) & (df[k] == x)
        inside, outside = df[mask], df[~mask]
        if inside.empty or outside.empty:
            st.info("Click a number in the chart to see its details.")
            return
        m1, m2 = st.columns(2)
        diff = inside["is_canceled"].mean() - outside["is_canceled"].mean()
        m1.metric("Cancellation rate", f"{inside['is_canceled'].mean():.1%}", f"{diff * 100:+.1f} pts vs the rest", delta_color="inverse")
        m2.metric("Share of all cancellations", f"{inside['is_canceled'].sum() / max(df['is_canceled'].sum(), 1):.1%}",
                  f"{len(inside) / len(df):.1%} of bookings", delta_color="off", delta_arrow="off")
        comp = [("Everything else", outside["is_canceled"].mean()), ("Selected group", inside["is_canceled"].mean())]
        fig = px.bar(x=[v for _, v in comp], y=[n for n, _ in comp], text=[f"{v:.0%}" for _, v in comp], labels={"x": "Cancellation rate", "y": "Group"})
        fig.update_traces(marker_color=[GREY, RED], hovertemplate="%{y}: %{x:.1%}<extra></extra>")
        fig.update_xaxes(tickformat=".0%", rangemode="tozero")
        show(style(fig, 200, False), "ey_compare", alt="Bar chart comparing the cancellation rate of the selected group with all other bookings.")
        p, error = inside["is_canceled"].mean(), margin95(inside["is_canceled"].mean(), len(inside))
        st.caption(f"95% confidence range for the selected group: {max(p - error, 0):.1%} to {min(p + error, 1):.1%}.")

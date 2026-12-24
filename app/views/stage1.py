"""Stage 1 static charts rebuilt as interactive versions."""
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from common import HOTEL_COLORS, HOTEL_PATTERNS, STATUS_COLORS, need_rows, show, style


def render(df, data):
    st.title("Stage 1 charts, now interactive")
    need_rows(df, 20)
    st.write("These use the same cleaned data as the Stage 1 notebook. The sidebar filters apply to every chart.")
    top = int(st.slider("Highest daily rate to show", 50, 600, 300, 10,
                        help="Stage 1 found rates up to 5,400. Limiting the axis makes the usual prices readable."))
    view = df[df["adr"].between(-10, top)]
    st.caption(f"{len(df) - len(view):,} bookings above {top} are hidden from the three price charts below.")
    need_rows(view, 20)

    a, b = st.columns(2)
    with a:
        st.subheader("Bookings and cancellations by hotel")
        st.caption("Stage 1 charts 1 and 6 (bar and pie), combined")
        share = st.toggle("Show as a share of each hotel")
        t = df.groupby(["hotel", "status"]).size().reset_index(name="bookings")
        t["share"] = t["bookings"] / t.groupby("hotel")["bookings"].transform("sum")
        y = "share" if share else "bookings"
        fig = px.bar(t, x="hotel", y=y, color="status", color_discrete_map=STATUS_COLORS,
                     category_orders={"status": ["Kept", "Canceled"]}, custom_data=["bookings", "share", "status"],
                     text=t["status"] + " " + t[y].map(("{:.0%}" if share else "{:,}").format), labels={"hotel": "Hotel", "bookings": "Bookings", "share": "Share"})
        fig.update_traces(marker_line=dict(color="white", width=2), hovertemplate="%{x}, %{customdata[2]}: %{customdata[0]:,} (%{customdata[1]:.1%})<extra></extra>")
        if share:
            fig.update_yaxes(tickformat=".0%")
        show(style(fig, 380), "s1_bar", alt="Stacked bar chart of kept and canceled bookings for each hotel.")
    with b:
        st.subheader("Daily rate distribution")
        st.caption("Stage 1 chart 2 (histogram)")
        bins = st.slider("Number of bars", 10, 80, 30, 5)
        fig = go.Figure()
        for hotel, color in HOTEL_COLORS.items():
            x = view.loc[view["hotel"] == hotel, "adr"]
            if len(x):
                fig.add_histogram(x=x, name=hotel, marker=dict(color=color, pattern_shape=HOTEL_PATTERNS[hotel]), opacity=0.65,
                                  xbins=dict(start=-10, end=top, size=(top + 10) / bins),
                                  hovertemplate="<b>%{fullData.name}</b><br>Rate %{x}: %{y:,} bookings<extra></extra>")
        fig.update_layout(barmode="overlay", xaxis_title="Average daily rate", yaxis_title="Bookings")
        show(style(fig, 360), "s1_hist", alt="Overlaid histograms of average daily rate for the two hotels.")

    c, d = st.columns(2)
    with c:
        st.subheader("Daily rate spread by hotel")
        st.caption("Stage 1 chart 3 (box plot)")
        fig = go.Figure()
        for hotel, color in HOTEL_COLORS.items():
            x = view.loc[view["hotel"] == hotel, "adr"]
            if len(x):
                q1, med, q3 = x.quantile([0.25, 0.5, 0.75])
                iqr = q3 - q1
                fig.add_box(name=hotel, x=[hotel], q1=[q1], median=[med], q3=[q3], mean=[x.mean()],
                            lowerfence=[x[x >= q1 - 1.5 * iqr].min()], upperfence=[x[x <= q3 + 1.5 * iqr].max()],
                            marker_color=color, width=0.45)
        fig.update_layout(yaxis_title="Average daily rate", xaxis_title="Hotel")
        show(style(fig, 380, False), "s1_box", alt="Box plots comparing the spread of average daily rate at the two hotels.")
    with d:
        st.subheader("Lead time against daily rate")
        st.caption("Stage 1 chart 5 (scatter)")
        size = min(3000, len(view))
        s = view.sample(size, random_state=1)
        fig = px.scatter(s, x="lead_time", y="adr", color="status", opacity=0.45, color_discrete_map=STATUS_COLORS,
                         symbol="status", symbol_map={"Kept": "circle", "Canceled": "x"},
                         category_orders={"status": ["Kept", "Canceled"]}, hover_data={"hotel": True, "market_segment": True, "country_name": True},
                         labels={"lead_time": "Lead time (days)", "adr": "Average daily rate", "status": "Status", "hotel": "Hotel",
                                 "market_segment": "Segment", "country_name": "Country"})
        fig.update_traces(marker_size=6)
        show(style(fig, 380), "s1_scatter", alt="Scatter plot of lead time against average daily rate. Circles are kept bookings and crosses are canceled ones.")
        st.caption(f"Random sample of {size:,} bookings, so points stay readable. Drag to zoom, double-click to reset.")

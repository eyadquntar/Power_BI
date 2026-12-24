"""Colours, data loading and small helpers shared by every page."""
from pathlib import Path

import pandas as pd
import streamlit as st

BLUE, ORANGE, RED, GREY = "#257de0", "#f47230", "#dc3c3d", "#9c9c9c"
HOTEL_COLORS = {"City Hotel": BLUE, "Resort Hotel": ORANGE}
STATUS_COLORS = {"Kept": BLUE, "Canceled": RED}
# Shapes and dashes repeat what the colours say, so charts also work without colour.
HOTEL_MARKS = dict(symbol="hotel", symbol_map={"City Hotel": "circle", "Resort Hotel": "square"},
                   line_dash="hotel", line_dash_map={"City Hotel": "solid", "Resort Hotel": "dash"})
HOTEL_PATTERNS = {"City Hotel": "", "Resort Hotel": "/"}
BLUES = [[0, "#f3f8fe"], [0.25, "#b6d5f8"], [0.5, "#6aabf1"], [0.75, "#257de0"], [1, "#0e3d7e"]]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
LEAD_BANDS = ["0-7 days", "8-30 days", "31-90 days", "91-180 days", "181+ days"]


@st.cache_data
def load_data():
    df = pd.read_parquet(Path(__file__).parent / "data" / "bookings_clean.parquet")
    df["month_start"] = df["arrival_date"].dt.to_period("M").dt.to_timestamp()
    df["month"] = df["arrival_date"].dt.month.map(lambda m: MONTHS[m - 1])
    df["weekday"] = df["arrival_date"].dt.dayofweek.map(lambda d: WEEKDAYS[d])
    df["year"] = df["arrival_date"].dt.year
    df["status"] = df["is_canceled"].map({0: "Kept", 1: "Canceled"})
    return df


def style(fig, height=340, legend=True):
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=30 if legend else 10, b=10), showlegend=legend,
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, title_text=""),
        plot_bgcolor="white", paper_bgcolor="white", font=dict(color="#191919", size=13),
        hoverlabel=dict(bgcolor="white", font_color="#191919"))
    fig.update_xaxes(gridcolor="#ececec", zeroline=False, automargin=True, title_standoff=8)
    fig.update_yaxes(gridcolor="#ececec", zeroline=False, automargin=True, title_standoff=8)
    return fig


def margin95(rate, n):
    """Half-width of the 95% confidence interval of a share."""
    return 1.96 * (rate * (1 - rate) / n) ** 0.5


def show(fig, key=None, select=None, alt=None):
    """Draw a chart. `alt` describes it for screen readers. With `select`, clicks and box selections rerun the page."""
    extra = dict(on_select="rerun", selection_mode=select) if select else {}
    if select == ("points",):
        fig.update_layout(dragmode=False)
    return st.plotly_chart(fig, key=key, theme=None, width="stretch", alt=alt,
                           config={"displaylogo": False, "displayModeBar": False if select else "hover"}, **extra)


def selected(key, field):
    """Values picked in the chart stored under `key` (empty list when none)."""
    state = st.session_state.get(key)
    if not state:
        return []
    return list(dict.fromkeys(p[field] for p in state["selection"]["points"] if field in p))


def need_rows(df, n=1):
    if len(df) < n:
        st.warning("No bookings match these filters. Widen the filters in the sidebar.")
        st.stop()


def author(name, student_id):
    st.info(f"**Individual component: {name}, ID {student_id}**", icon=":material/person:")

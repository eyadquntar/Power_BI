"""Hotel Booking Demand: interactive dashboard (Data Visualization, Stage 2).

Run locally:  streamlit run app.py
"""
import streamlit as st

from common import load_data
from views import eyad, overview, owais, shahd, stage1

st.set_page_config(page_title="Hotel Booking Demand", page_icon=":material/hotel:", layout="wide")
data = load_data()

# The filters live here, outside the pages, so they stay set while moving between pages.
with st.sidebar:
    st.header("Filters")
    hotels = st.multiselect("Hotel", sorted(data["hotel"].unique()), placeholder="All hotels")
    segments = st.multiselect("Market segment", sorted(data["market_segment"].unique()), placeholder="All segments")
    first, last = data["arrival_date"].min().date(), data["arrival_date"].max().date()
    dates = st.slider("Arrival date", first, last, (first, last), format="MMM YYYY")
    with st.expander("More filters"):
        regions = st.multiselect("Guest region", sorted(data["region"].unique()), placeholder="All regions")
        lead = st.slider("Lead time (days)", 0, int(data["lead_time"].max()), (0, int(data["lead_time"].max())))

df = data[data["arrival_date"].dt.date.between(*dates) & data["lead_time"].between(*lead)]
for column, chosen in (("hotel", hotels), ("market_segment", segments), ("region", regions)):
    if chosen:
        df = df[df[column].isin(chosen)]

with st.sidebar:
    st.metric("Bookings in view", f"{len(df):,}", f"{len(df) / len(data):.0%} of all", delta_color="off", delta_arrow="off")
    st.caption("Team: Eyad Quntar (202211192), Owais Tabikh (202120294), Shahd Assad (202211291)")
    st.caption("Data: Hotel Booking Demand, Kaggle. Cleaned as in Stage 1: 87,396 bookings.")


def page(module, title, path, icon, default=False):
    def run():
        module.render(df, data)
    return st.Page(run, title=title, url_path=path, icon=icon, default=default)



st.navigation({
    "GROUP WORK": [
        page(overview, "1. Overview", "overview", ":material/dashboard:", True),
        page(stage1, "2. Stage 1 Interactive Charts", "stage1", ":material/bar_chart:"),
    ],
    "INDIVIDUAL WORK": [
        page(shahd, "3. Shahd - Price Calendar", "shahd", ":material/calendar_month:"),
        page(eyad, "4. Eyad - Cancellation Risk", "eyad", ":material/event_busy:"),
        page(owais, "5. Owais - Guest Origins", "owais", ":material/public:"),
    ],
}).run()

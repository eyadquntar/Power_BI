"""Individual component: where guests come from and how countries differ."""
import pandas as pd
import plotly.express as px
import streamlit as st

from common import BLUE, BLUES, GREY, author, need_rows, selected, show, style

METRICS = {"Bookings": ("bookings", ",.0f"), "Cancellation rate": ("rate", ".1%"),
           "Average daily rate": ("adr", ",.2f"), "Average nights": ("nights", ".1f")}


def render(df, data):
    st.title("Where do guests come from?")
    author("Owais Tabikh", "202120294")
    known = df[df["iso3"].notna() & (df["country_name"] != "Unknown")]
    need_rows(known)
    a, b = st.columns([2, 1])
    metric = a.segmented_control("Colour the map by", list(METRICS), default="Cancellation rate") or "Cancellation rate"
    minimum = b.slider("Smallest number of bookings", 1, 500, 100)
    column, fmt = METRICS[metric]
    g = known.groupby(["iso3", "country_name"]).agg(bookings=("adr", "size"), rate=("is_canceled", "mean"),
                                                   adr=("adr", "mean"), nights=("nights", "mean")).reset_index()
    g = g[g["bookings"] >= minimum]
    if len(g) < 2:
        st.warning("Fewer than two countries have that many bookings. Lower the minimum or widen the filters.")
        return
    hi, lo = g.loc[g[column].idxmax()], g.loc[g[column].idxmin()]
    st.success(f"{metric}: highest for **{hi['country_name']}** ({hi[column]:{fmt}}), lowest for **{lo['country_name']}** "
               f"({lo[column]:{fmt}}), among {len(g)} countries with at least {minimum} bookings.")

    fig = px.choropleth(g, locations="iso3", color=column, color_continuous_scale=BLUES,
                        custom_data=["country_name", "bookings", "rate", "adr", "nights"], projection="natural earth")
    fig.update_traces(marker_line_color="white", hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]:,} bookings<br>%{customdata[2]:.1%} canceled"
                      "<br>Daily rate %{customdata[3]:.2f}<br>%{customdata[4]:.1f} nights<extra></extra>")
    fig.update_geos(scope="world", projection_rotation=dict(lon=10, lat=0), lataxis_range=[-58, 85], lonaxis_range=[-170, 190],
                    showframe=False, showcoastlines=False, showland=True, landcolor="#e9ebee", showcountries=True, countrycolor="white")
    fig.update_coloraxes(colorbar=dict(title=metric, thickness=12, tickformat=fmt))
    show(style(fig, 460, False), "ow_map", ("points",), f"World map of guest countries coloured by {metric.lower()}. Darker means higher.")
    st.caption("Click a country to compare it with all other guests. Grey countries are below the minimum. Double-click the map to reset the view.")

    pick = selected("ow_map", "location")
    names = dict(zip(g["iso3"], g["country_name"]))
    iso = pick[0] if pick and pick[0] in names else g.loc[g["bookings"].idxmax(), "iso3"]
    name, mine, rest = names[iso], known[known["iso3"] == iso], known[known["iso3"] != iso]
    st.subheader(f"{name} compared with other countries")
    cols = st.columns(4)
    cols[0].metric("Bookings", f"{len(mine):,}", f"{len(mine) / len(known):.1%} of guests with a known country", delta_color="off", delta_arrow="off")
    if rest.empty:
        return
    d = mine["is_canceled"].mean() - rest["is_canceled"].mean()
    cols[1].metric("Cancellation rate", f"{mine['is_canceled'].mean():.1%}", f"{d * 100:+.1f} pts", delta_color="inverse")
    cols[2].metric("Average daily rate", f"{mine['adr'].mean():.2f}", f"{mine['adr'].mean() - rest['adr'].mean():+.2f}", delta_color="off")
    cols[3].metric("Average nights", f"{mine['nights'].mean():.1f}", f"{mine['nights'].mean() - rest['nights'].mean():+.1f}", delta_color="off")
    parts = []
    for label, part in ((name, mine), ("Other countries", rest)):
        s = part["market_segment"].value_counts(normalize=True).rename("share").reset_index()
        parts.append(s.assign(group=label))
    mix = pd.concat(parts)
    mix = mix[mix["market_segment"] != "Undefined"]
    fig = px.bar(mix, x="market_segment", y="share", color="group", barmode="group", color_discrete_map={name: BLUE, "Other countries": GREY},
                 text_auto=".0%", labels={"market_segment": "Market segment", "share": "Share of bookings", "group": ""})
    fig.update_traces(textposition="outside", cliponaxis=False, hovertemplate="<b>%{fullData.name}</b><br>%{x}: %{y:.1%}<extra></extra>")
    fig.update_yaxes(tickformat=".0%")
    st.markdown("**How they book**")
    show(style(fig, 340), "ow_mix", alt=f"Grouped bar chart of market segment shares for {name} and for other countries.")

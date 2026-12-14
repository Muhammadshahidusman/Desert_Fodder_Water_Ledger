"""Ledger explorer. Run: uv run --extra app streamlit run app/streamlit_app.py

Water-productivity analytics, not enforcement: maps are aggregated to a grid and no
individual field or farm is shown or downloadable.
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
TABLES = Path(os.getenv("DFWL_TABLES", ROOT / "outputs" / "tables"))
LIMITATION = (
    "No field-level ground truth exists for Saudi Arabia; accuracy there is estimated "
    "from agreement with independent datasets."
)

st.set_page_config(page_title="Desert Fodder Water Ledger", layout="wide")
st.title("Desert Fodder Water Ledger")
st.caption(
    "Center-pivot fodder fields and estimated groundwater use in 4 Saudi regions. "
    "Open data only. " + LIMITATION
)


@st.cache_data
def load(name: str) -> pd.DataFrame | None:
    p = TABLES / name
    if not p.exists():
        return None
    return pd.read_parquet(p) if p.suffix == ".parquet" else pd.read_csv(p)


ledger = load("regional_ledger.parquet")
if ledger is None:
    st.info(
        "No ledger yet. Run the pipeline (`dfwl build-ledger`) to write "
        "outputs/tables/regional_ledger.parquet."
    )
    grace = load("grace_trend.csv")
    if grace is not None:
        st.subheader("Regional groundwater context (GRACE/GRACE-FO)")
        st.dataframe(grace, use_container_width=True)
    st.stop()

regions = sorted(ledger["region"].unique())
region = st.sidebar.selectbox("Region", regions)
sub = ledger[ledger["region"] == region]
years = sorted(sub["year"].unique())
year = st.sidebar.selectbox("Year", years, index=len(years) - 1)
cur = sub[sub["year"] == year]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Active pivots", f"{int(cur['n_fields'].sum()):,}")
per = cur[cur["crop_class"] == "perennial_fodder"]
c2.metric("Perennial fodder area (ha)", f"{per['area_ha'].sum():,.0f}")
c3.metric("Estimated abstraction (MCM)", f"{cur['volume_mcm'].sum():,.1f}")
c4.metric(
    "Perennial m3 per ha",
    f"{per['m3_per_ha'].mean():,.0f}" if len(per) else "n/a",
)

tab_ledger, tab_ban, tab_scen, tab_val, tab_map = st.tabs(
    ["Ledger", "Ban before / after", "Switch scenario", "Validation", "Map (5 km grid)"]
)

with tab_ledger:
    st.subheader("Water use by crop class and year (MCM)")
    st.bar_chart(
        sub.pivot_table(index="year", columns="crop_class", values="volume_mcm", aggfunc="sum")
    )
    st.dataframe(sub, use_container_width=True)
    st.download_button(
        "Download regional ledger (CSV)",
        ledger.to_csv(index=False).encode("utf-8"),
        "regional_ledger.csv",
        "text/csv",
    )
    sens = load("efficiency_sensitivity.csv")
    if sens is not None:
        st.caption("Sensitivity to irrigation efficiency (regional total, MCM)")
        st.dataframe(
            sens[sens["region"] == region].pivot_table(
                index="year", columns="efficiency", values="volume_mcm"
            ),
            use_container_width=True,
        )

with tab_ban:
    ban = load("ban_comparison.csv")
    if ban is None:
        st.info("Run `dfwl build-ledger` to compute the ban comparison.")
    else:
        b = ban[ban["region"] == region]
        st.dataframe(b, use_container_width=True)
        if (b["n_post_years"] == 0).all():
            st.warning(
                "No post-ban season exists yet. The ban took effect on 16 November 2026; "
                "the first full year after it is 2027. Only the baseline is shown."
            )
        elif b["preliminary"].any():
            st.warning("Only one post-ban season is available. Treat the change as preliminary.")

with tab_scen:
    sc = load("switch_scenario.csv")
    if sc is not None:
        st.caption(
            "Water saved if perennial fodder area switched to seasonal fodder at the "
            "9,000 m3/ha MEWA reference."
        )
        st.dataframe(sc[sc["region"] == region], use_container_width=True)

with tab_val:
    st.markdown(f"**{LIMITATION}**")
    agr = load(f"agreement_{region}.csv")
    if agr is not None:
        st.dataframe(agr.drop(columns=["limitation"], errors="ignore"), use_container_width=True)
    grace = load("grace_trend.csv")
    if grace is not None:
        st.caption("GRACE/GRACE-FO storage trend (regional context, about 300 km resolution)")
        st.dataframe(grace[grace["region"] == region], use_container_width=True)
    us = load("accuracy_us.csv")
    if us is not None:
        st.caption("US validation (CDL, CSB, OpenET)")
        st.dataframe(us, use_container_width=True)

with tab_map:
    grid = load("grid_5km.parquet")
    if grid is None:
        st.info("Run `dfwl build-ledger` to write the 5 km grid summary.")
    else:
        g = grid[(grid["region"] == region) & (grid["year"] == year)]
        st.map(g.rename(columns={"lat": "latitude", "lon": "longitude"}), size="n_fields")
        st.dataframe(g, use_container_width=True)

"""Ledger explorer. Run: uv run --extra app streamlit run app/streamlit_app.py"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "outputs" / "tables" / "regional_ledger.parquet"

st.set_page_config(page_title="Desert Fodder Water Ledger", layout="wide")
st.title("Desert Fodder Water Ledger")
st.caption("Center-pivot fodder fields and estimated groundwater use. Open data only.")

if not LEDGER.exists():
    st.info(
        "No ledger yet. Run the pipeline to write outputs/tables/regional_ledger.parquet. "
        "Showing an empty layout."
    )
    st.stop()

df = pd.read_parquet(LEDGER)
regions = sorted(df["region"].unique())
region = st.sidebar.selectbox("Region", regions)
sub = df[df["region"] == region]

c1, c2, c3 = st.columns(3)
latest = sub["year"].max()
cur = sub[sub["year"] == latest]
c1.metric("Active pivots", int(cur["n_fields"].sum()))
c2.metric(
    "Perennial fodder area (ha)",
    f"{cur.loc[cur.crop_class == 'perennial_fodder', 'area_ha'].sum():,.0f}",
)
c3.metric("Estimated abstraction (MCM)", f"{cur['volume_mcm'].sum():,.1f}")

st.subheader("Water use by crop class and year")
st.bar_chart(
    sub.pivot_table(index="year", columns="crop_class", values="volume_mcm", aggfunc="sum")
)
st.dataframe(sub, use_container_width=True)

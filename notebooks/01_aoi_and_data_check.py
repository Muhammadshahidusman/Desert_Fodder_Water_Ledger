# %% [markdown]
# # 01 AOI and data check
# Week 1: confirm Earth Engine auth, asset IDs, AOIs and HLS scaling.

# %%
import ee
import geemap

from dfwl.gee.aoi import aoi_geometry
from dfwl.gee.auth import init_ee
from dfwl.gee.collections import cdl, hls
from dfwl.gee.composites import max_ndvi

init_ee()

# %%
aoi = aoi_geometry("az_la_paz")
col = hls(aoi, "2023-01-01", "2024-01-01")
print("HLS scenes:", col.size().getInfo())

# Reflectance check (resolved Week 1: bands are reflectance; see `dfwl check-hls-scale`)
stats = (
    col.first()
    .select("red")
    .reduceRegion(ee.Reducer.percentile([5, 50, 95]), aoi, 300, maxPixels=1e9)
)
print(stats.getInfo())

# %%
m = geemap.Map()
m.centerObject(aoi, 9)
m.addLayer(
    max_ndvi(col).clip(aoi), {"min": 0, "max": 0.9, "palette": ["white", "green"]}, "max NDVI 2023"
)
m.addLayer(cdl(2023).eq(36).selfMask().clip(aoi), {"palette": ["purple"]}, "CDL alfalfa 2023")
m

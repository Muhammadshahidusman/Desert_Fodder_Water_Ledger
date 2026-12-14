# %% [markdown]
# # 02 Alfalfa vs seasonal crop phenology (Arizona)
# Sample CDL alfalfa (36) and wheat (22/24) pixels, pull HLS NDVI time series,
# and compare the saw-tooth cut signature with dfwl.crops.phenology.

# %%
from dfwl.gee.auth import init_ee

init_ee()
# TODO Week 3: stratified sample of CDL pixels inside detected pivots, export with
# ee.Image.sampleRegions, then compute phenology_features per field.

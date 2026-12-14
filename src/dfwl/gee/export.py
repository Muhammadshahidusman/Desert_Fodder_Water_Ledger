"""Thin wrappers around Earth Engine batch exports."""

from __future__ import annotations

import os

import ee


def to_drive_image(
    image: ee.Image, name: str, region: ee.Geometry, scale: int, crs: str
) -> ee.batch.Task:
    task = ee.batch.Export.image.toDrive(
        image=image,
        description=name,
        folder=os.getenv("EE_DRIVE_FOLDER", "dfwl_exports"),
        fileNamePrefix=name,
        region=region,
        scale=scale,
        crs=crs,
        maxPixels=1e13,
        fileFormat="GeoTIFF",
        formatOptions={"cloudOptimized": True},
    )
    task.start()
    return task


def to_drive_table(fc: ee.FeatureCollection, name: str, file_format: str = "CSV") -> ee.batch.Task:
    task = ee.batch.Export.table.toDrive(
        collection=fc,
        description=name,
        folder=os.getenv("EE_DRIVE_FOLDER", "dfwl_exports"),
        fileNamePrefix=name,
        fileFormat=file_format,
    )
    task.start()
    return task


def to_asset_image(
    image: ee.Image, name: str, region: ee.Geometry, scale: int, crs: str
) -> ee.batch.Task:
    root = os.environ["EE_ASSET_ROOT"]
    task = ee.batch.Export.image.toAsset(
        image=image,
        description=name,
        assetId=f"{root}/{name}",
        region=region,
        scale=scale,
        crs=crs,
        maxPixels=1e13,
    )
    task.start()
    return task

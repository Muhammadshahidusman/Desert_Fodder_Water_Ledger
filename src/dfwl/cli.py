"""Command line entry point: `uv run dfwl --help`."""

from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from dfwl.config import DATA_DIR, OUTPUT_DIR, aois, find_aoi, settings

app = typer.Typer(help="Desert Fodder Water Ledger pipeline", no_args_is_help=True)
console = Console()


@app.command()
def info() -> None:
    """Show configured AOIs and key settings."""
    t = Table(title="Study areas")
    for col in ("group", "id", "name", "role"):
        t.add_column(col)
    for group in ("training", "transfer"):
        for rec in aois().get(group, []):
            t.add_row(group, rec["id"], rec["name"], rec["role"])
    console.print(t)
    console.print(f"Ban effective date: {settings()['ban']['effective_date']}")


@app.command("check-auth")
def check_auth(project: str = typer.Option(None, help="Override EE_PROJECT")) -> None:
    """Initialise Earth Engine and run a trivial server-side call."""
    import ee

    from dfwl.gee.auth import init_ee

    used = init_ee(project)
    console.print(
        f"[green]Earth Engine OK[/green] project={used} test={ee.Number(1).add(1).getInfo()}"
    )


@app.command("check-assets")
def check_assets() -> None:
    """Confirm every Earth Engine ID in config/datasets.yaml resolves."""
    from dfwl.gee.assets import check_all
    from dfwl.gee.auth import init_ee

    init_ee()
    t = Table(title="Earth Engine assets")
    for col in ("key", "ee_id", "ok", "detail"):
        t.add_column(col)
    bad = 0
    for key, ee_id, ok, msg in check_all():
        bad += not ok
        t.add_row(key, ee_id, "[green]yes[/green]" if ok else "[red]no[/red]", msg)
    console.print(t)
    if bad:
        raise typer.Exit(code=1)


@app.command("export-max-ndvi")
def export_max_ndvi(
    aoi_id: str,
    year: int,
    scale: int = typer.Option(30, help="Output pixel size in metres"),
    crs: str = typer.Option(None, help="Defaults to analysis CRS for the region"),
) -> None:
    """Export a seasonal max-NDVI GeoTIFF (HLS) to Google Drive for pivot detection."""
    from dfwl.gee.aoi import aoi_geometry
    from dfwl.gee.auth import init_ee
    from dfwl.gee.collections import hls
    from dfwl.gee.composites import max_ndvi
    from dfwl.gee.export import to_drive_image

    init_ee()
    geom = aoi_geometry(aoi_id)
    crs = crs or f"EPSG:{find_aoi(aoi_id)['utm_epsg']}"
    img = max_ndvi(hls(geom, f"{year}-01-01", f"{year + 1}-01-01")).clip(geom)
    task = to_drive_image(img, f"ndvimax_{aoi_id}_{year}", geom, scale, crs)
    console.print(f"Started export task {task.id}")


@app.command("check-hls-scale")
def check_hls_scale(
    aoi_id: str = typer.Argument("az_la_paz"), year: int = typer.Argument(2023)
) -> None:
    """Print 5/50/95th percentiles of the raw HLS red band (decides scale_factor)."""
    from dfwl.gee.auth import init_ee
    from dfwl.gee.checks import hls_red_percentiles

    init_ee()
    console.print_json(data=hls_red_percentiles(aoi_id, year))


@app.command("refine-aois")
def refine_aois(aoi_ids: list[str] = typer.Argument(None)) -> None:
    """Refine Saudi AOIs: hull of max-NDVI >= threshold, buffered, to data/external/aois/."""
    from dfwl.gee.auth import init_ee
    from dfwl.gee.checks import refine_aoi

    init_ee()
    ids = aoi_ids or [r["id"] for r in aois().get("transfer", [])]
    min_px = settings()["aoi_refine"]["min_pixels"]
    out_dir = DATA_DIR / "external" / "aois"
    out_dir.mkdir(parents=True, exist_ok=True)
    t = Table(title="AOI refinement (HLS max-NDVI)")
    for col in ("aoi", "veg_px", "total_px", "veg_share", "written", "flag"):
        t.add_column(col)
    for aoi_id in ids:
        res = refine_aoi(aoi_id)
        n, tot = res.get("n_pixels") or 0, res.get("n_total") or 0
        flag = "LOW VEGETATION" if n < min_px else ""
        written = ""
        if res["geometry"] is not None and not flag:
            fc = {
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "properties": {k: v for k, v in res.items() if k != "geometry"},
                        "geometry": res["geometry"],
                    }
                ],
            }
            path = out_dir / f"{aoi_id}.geojson"
            path.write_text(json.dumps(fc), encoding="utf-8")
            written = str(path.relative_to(DATA_DIR.parent))
        share = f"{100 * n / tot:.2f}%" if tot else "n/a"
        t.add_row(aoi_id, str(n), str(tot), share, written, flag)
    console.print(t)


@app.command("fetch-reference")
def fetch_reference(aoi_ids: list[str] = typer.Argument(None)) -> None:
    """Fetch CSB (US) or FTW (Saudi) polygons per AOI and keep circular fields."""
    from dfwl.reference import build_csb_reference, build_ftw_reference

    ids = aoi_ids or [r["id"] for g in ("training", "transfer") for r in aois().get(g, [])]
    t = Table(title="Circular reference fields")
    for col in ("aoi", "source", "n_circular", "median_area_ha"):
        t.add_column(col)
    for aoi_id in ids:
        is_us = "geoid" in find_aoi(aoi_id)
        circ = build_csb_reference(aoi_id) if is_us else build_ftw_reference(aoi_id)
        med = f"{circ['area_ha'].median():.1f}" if len(circ) else "n/a"
        t.add_row(aoi_id, "CSB" if is_us else "FTW", str(len(circ)), med)
    console.print(t)


@app.command("detect-pivots")
def detect_pivots(
    tif: Path = typer.Argument(..., exists=True, help="Local max-NDVI GeoTIFF (UTM)"),
    aoi_id: str = typer.Argument(...),
    year: int = typer.Argument(...),
    tile_px: int = typer.Option(1024, help="Tile size for the Hough transform"),
    out: Path = typer.Option(None, help="Defaults to outputs/tables/fields_<aoi>_<year>.parquet"),
) -> None:
    """Hough pivot detection on a max-NDVI GeoTIFF, written as GeoParquet (TRD 4.2)."""
    from dfwl.pivots.pipeline import detect_pivots_geotiff, fields_path

    gdf = detect_pivots_geotiff(tif, aoi_id, year, tile_px=tile_px)
    out = out or fields_path(aoi_id, year)
    out.parent.mkdir(parents=True, exist_ok=True)
    gdf.to_parquet(out)
    console.print(f"{len(gdf)} pivots -> {out}")


@app.command("score-pivots")
def score_pivots_cmd(
    aoi_id: str = typer.Argument(...),
    year: int = typer.Argument(...),
    pred: Path = typer.Option(None, help="Detected fields GeoParquet"),
    ref: Path = typer.Option(None, help="Circular reference GeoParquet (CSB or FTW)"),
    active_only: bool = typer.Option(True, help="US: keep CSB fields cropped in YEAR"),
    out: Path = typer.Option(None, help="Defaults to outputs/tables/pivot_score_<aoi>_<year>.json"),
) -> None:
    """Object F1 at IoU >= threshold of detected pivots vs circular reference fields."""
    import geopandas as gpd

    from dfwl.pivots.pipeline import fields_path
    from dfwl.pivots.score import score_pivots
    from dfwl.reference import csb_active_in_year, reference_path

    pred_gdf = gpd.read_parquet(pred or fields_path(aoi_id, year))
    ref_gdf = gpd.read_parquet(ref or reference_path(aoi_id))
    if "geoid" in find_aoi(aoi_id) and active_only and f"cdl{year}" in ref_gdf.columns:
        ref_gdf = csb_active_in_year(ref_gdf, year)
    if "year" in ref_gdf.columns and len(ref_gdf):
        # FTW has one polygon set per year: use YEAR, or the nearest available year
        ref_year = min(set(ref_gdf["year"]), key=lambda y: (abs(int(y) - year), -int(y)))
        ref_gdf = ref_gdf.loc[ref_gdf["year"] == ref_year]
        console.print(f"Reference year: {ref_year}")
    utm = f"EPSG:{find_aoi(aoi_id)['utm_epsg']}"
    res = score_pivots(pred_gdf, ref_gdf, utm, settings()["scoring"]["iou_threshold"])
    row = {"region": aoi_id, "year": year, **res.as_dict()}
    out = out or OUTPUT_DIR / "tables" / f"pivot_score_{aoi_id}_{year}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(row, indent=2), encoding="utf-8")
    console.print_json(data=row)


if __name__ == "__main__":
    app()

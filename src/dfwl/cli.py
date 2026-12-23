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
def refine_aois(
    aoi_ids: list[str] = typer.Argument(None),
    method: str = typer.Option(None, help="convex_hull or clusters; default from settings"),
    write: bool = typer.Option(True, help="Write data/external/aois/<id>.geojson"),
) -> None:
    """Refine Saudi AOIs: hull of max-NDVI >= threshold, buffered, to data/external/aois/."""
    from dfwl.gee.auth import init_ee
    from dfwl.gee.checks import refine_aoi

    init_ee()
    ids = aoi_ids or [r["id"] for r in aois().get("transfer", [])]
    min_px = settings()["aoi_refine"]["min_pixels"]
    out_dir = DATA_DIR / "external" / "aois"
    out_dir.mkdir(parents=True, exist_ok=True)
    t = Table(title="AOI refinement (HLS max-NDVI)")
    from dfwl.aoi_tools import area_km2, bbox_km2

    max_cover = settings()["aoi_refine"]["max_hull_share_of_bbox"]
    max_ring = settings()["aoi_refine"]["max_ring_share"]
    for col in (
        "aoi",
        "veg_px",
        "total_px",
        "veg_share",
        "clusters_kept",
        "px_kept",
        "hull_km2",
        "bbox_km2",
        "hull_share",
        "ring_px",
        "flag_or_file",
    ):
        t.add_column(col)
    for aoi_id in ids:
        rec = find_aoi(aoi_id)
        res = refine_aoi(aoi_id, method)
        n, tot = res.get("n_pixels") or 0, res.get("n_total") or 0
        flag = "LOW VEGETATION" if n < min_px else ""
        b_km2 = bbox_km2(rec["bbox"], rec["utm_epsg"])
        h_km2 = area_km2(res["geometry"], rec["utm_epsg"]) if res["geometry"] else 0.0
        res["hull_km2"], res["bbox_km2"] = round(h_km2, 1), round(b_km2, 1)
        if not flag and h_km2 > max_cover * b_km2:
            flag = f"HULL > {max_cover:.0%} OF BBOX (scattered vegetation)"
        ring_n = res.get("n_pixels_ring") or 0
        if n and ring_n > max_ring * n:
            flag = (flag + "; " if flag else "") + "VEGETATION CONTINUES OUTSIDE BBOX"
        written = ""
        if write and res["geometry"] is not None and n >= min_px:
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
        kept = f"{res.get('n_clusters_kept', 0)} of {res.get('n_clusters', 0)}"
        t.add_row(
            aoi_id,
            str(n),
            str(tot),
            share,
            kept,
            str(res.get("n_pixels_kept", 0)),
            f"{h_km2:,.0f}",
            f"{b_km2:,.0f}",
            f"{h_km2 / b_km2:.0%}",
            f"{ring_n} ({ring_n / n:.0%})" if n else str(ring_n),
            flag or written,
        )
    console.print(t)


def _county(aoi_id: str) -> dict:
    """TIGER county polygon of a US AOI, cached in data/external/aois/county_<id>.geojson."""
    path = DATA_DIR / "external" / "aois" / f"county_{aoi_id}.geojson"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    from dfwl.gee.aoi import county_geojson
    from dfwl.gee.auth import init_ee

    init_ee()
    gj = county_geojson(aoi_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(gj), encoding="utf-8")
    return gj


@app.command("fetch-reference")
def fetch_reference(
    aoi_ids: list[str] = typer.Argument(None),
    us_source: str = typer.Option(None, help="US reference: ftw or csb (default from settings)"),
) -> None:
    """Fetch FTW (Saudi and, by default, US) or CSB (US) polygons; keep circular fields."""
    from dfwl.reference import build_csb_reference, build_ftw_reference

    us_source = us_source or settings()["reference"].get("us_source", "csb")

    ids = aoi_ids or [r["id"] for g in ("training", "transfer") for r in aois().get(g, [])]
    t = Table(title="Circular reference fields")
    for col in (
        "aoi",
        "source",
        "n_all",
        "n_in_area",
        "circ_q50/q90",
        "n_circular",
        "per_year",
        "median_area_ha",
    ):
        t.add_column(col)
    for aoi_id in ids:
        is_us = "geoid" in find_aoi(aoi_id)
        if is_us and us_source == "csb":
            circ, src = build_csb_reference(aoi_id), "CSB"
        elif is_us:
            circ, src = build_ftw_reference(aoi_id, polygon_geojson=_county(aoi_id)), "FTW"
        else:
            circ, src = build_ftw_reference(aoi_id), "FTW"
        med = f"{circ['area_ha'].median():.1f}" if len(circ) else "n/a"
        per_year = "n/a"
        if "year" in circ.columns and len(circ):
            counts = circ["year"].value_counts().sort_index()
            per_year = ", ".join(f"{int(y)}: {n}" for y, n in counts.items())
        s = circ.attrs.get("summary", {})
        q = f"{s.get('circ_q50', float('nan')):.2f}/{s.get('circ_q90', float('nan')):.2f}"
        t.add_row(
            aoi_id,
            src,
            str(s.get("n_all", "")),
            str(s.get("n_in_area", "")),
            q,
            str(len(circ)),
            per_year,
            med,
        )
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
    from dfwl.reference import csb_active_in_year, reference_all_fields, reference_path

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
    ref_all = None if ref else reference_all_fields(aoi_id, year)
    res = score_pivots(pred_gdf, ref_gdf, utm, settings()["scoring"]["iou_threshold"], ref_all)
    row = {"region": aoi_id, "year": year, **res.as_dict()}
    out = out or OUTPUT_DIR / "tables" / f"pivot_score_{aoi_id}_{year}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(row, indent=2), encoding="utf-8")
    console.print_json(data=row)


@app.command("tune-pivots")
def tune_pivots(
    tif: Path = typer.Argument(..., exists=True, help="Local max-NDVI GeoTIFF (UTM)"),
    aoi_id: str = typer.Argument(...),
    year: int = typer.Argument(...),
    ref: Path = typer.Option(None, help="Circular reference GeoParquet (default per AOI)"),
    tile_px: int = typer.Option(1024),
) -> None:
    """Grid search of detector settings (settings pivots.tune_grid) by object F1."""
    import geopandas as gpd

    from dfwl.pivots.pipeline import tune_detector
    from dfwl.reference import reference_all_fields, reference_path

    if find_aoi(aoi_id).get("role") not in ("train", None):
        raise typer.BadParameter(f"{aoi_id} is not a training AOI; calibrate on training AOIs")
    ref_gdf = gpd.read_parquet(ref or reference_path(aoi_id))
    if "year" in ref_gdf.columns and len(ref_gdf):
        ref_year = min(set(ref_gdf["year"]), key=lambda y: (abs(int(y) - year), -int(y)))
        ref_gdf = ref_gdf.loc[ref_gdf["year"] == ref_year]
    ref_all = None if ref else reference_all_fields(aoi_id, year)
    grid = settings()["pivots"]["tune_grid"]
    df = tune_detector(tif, aoi_id, year, ref_gdf, grid, tile_px=tile_px, ref_all=ref_all)
    out = OUTPUT_DIR / "tables" / f"pivot_tuning_{aoi_id}_{year}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    keep = [c for c in df.columns if c in settings()["pivots"]["tune_grid"]]
    keep += ["n_pred", "n_ref", "tp", "recall", "precision_all_fields", "f1_mixed", "f1"]
    console.print(df[keep].head(8).round(3).to_string(index=False))
    console.print(f"-> {out}")


# ---------------------------------------------------------------- Weeks 3 to 6
MODEL_DIR = OUTPUT_DIR / "models"
TABLES = OUTPUT_DIR / "tables"


@app.command("pivot-summary")
def pivot_summary_cmd(aoi_ids: list[str] = typer.Argument(None)) -> None:
    """Active pivots and area per AOI and year, with turnover, from detect-pivots outputs."""
    import geopandas as gpd
    import pandas as pd

    from dfwl.pivots.pipeline import fields_path
    from dfwl.pivots.summary import pivot_summary

    ids = aoi_ids or [r["id"] for g in ("training", "transfer") for r in aois().get(g, [])]
    parts = []
    for aoi_id in ids:
        for path in sorted(fields_path(aoi_id, 0).parent.glob(f"fields_{aoi_id}_*.parquet")):
            parts.append(gpd.read_parquet(path, columns=["region", "year", "geometry"]))
    if not parts:
        raise typer.BadParameter("no detect-pivots outputs found")
    gdf = gpd.GeoDataFrame(pd.concat(parts, ignore_index=True), crs=parts[0].crs)
    df = pivot_summary(gdf, {i: find_aoi(i)["utm_epsg"] for i in gdf["region"].unique()})
    out = TABLES / "pivot_summary.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    console.print(df.round(1).to_string(index=False))
    console.print(f"-> {out}")


@app.command("prepare-fields")
def prepare_fields(
    aoi_id: str = typer.Argument(...),
    year: int = typer.Option(None, help="Saudi: year of the detected pivots to use"),
) -> None:
    """Field polygons for feature extraction: CSB (US) or detected pivots (Saudi)."""
    from dfwl.fields import csb_fields, interim_path, pivot_fields

    rec = find_aoi(aoi_id)
    if "geoid" in rec:
        gdf = csb_fields(aoi_id)
        out = interim_path(aoi_id)
    else:
        if year is None:
            raise typer.BadParameter("--year is required for Saudi AOIs")
        gdf = pivot_fields(aoi_id, year)
        out = interim_path(f"{aoi_id}_{year}")
    out.parent.mkdir(parents=True, exist_ok=True)
    gdf.to_parquet(out)
    console.print(f"{len(gdf)} fields -> {out}")


@app.command("export-features")
def export_features(
    aoi_id: str = typer.Argument(...),
    year: int = typer.Argument(...),
    fields: Path = typer.Option(None, help="Fields GeoParquet (default from prepare-fields)"),
    kinds: str = typer.Option("fy,et", help="fy (crop features), et (monthly ET), or both"),
    skip_existing: bool = typer.Option(True, help="Skip tables already in data/raw/tables/"),
    dry_run: bool = typer.Option(False, help="Only list the tables that would be exported"),
) -> None:
    """Launch Earth Engine table exports (Drive CSV) of per-field features."""
    import geopandas as gpd

    from dfwl.fields import chunks, interim_path
    from dfwl.gee.aoi import aoi_geometry
    from dfwl.gee.auth import init_ee
    from dfwl.gee.export import to_drive_table
    from dfwl.gee.features import et_table, field_year_table, fields_to_fc
    from dfwl.tables import have_table, table_name

    us = "geoid" in find_aoi(aoi_id)
    path = fields or interim_path(aoi_id if us else f"{aoi_id}_{year}")
    gdf = gpd.read_parquet(path)
    size = int(settings()["features"]["upload_chunk"])
    if not dry_run:
        init_ee()
        aoi = aoi_geometry(aoi_id)
    for k, part in enumerate(chunks(gdf, size)):
        for kind in kinds.split(","):
            table = field_year_table if kind == "fy" else et_table
            name = table_name(kind, aoi_id, year, k)
            if skip_existing and have_table(name):
                console.print(f"Skipped {name}: already downloaded")
                continue
            if dry_run:
                console.print(f"Missing {name} ({len(part)} fields)")
                continue
            fc = fields_to_fc(json.loads(part.to_json(drop_id=True)))
            task = to_drive_table(table(fc, aoi, year, us=us), name)
            console.print(f"Started {name}: task {task.id} ({len(part)} fields)")


@app.command("export-era5")
def export_era5(
    aoi_id: str = typer.Argument(...),
    year: int = typer.Argument(...),
    skip_existing: bool = typer.Option(True, help="Skip if already in data/raw/tables/"),
    dry_run: bool = typer.Option(False, help="Only report whether it would be exported"),
) -> None:
    """Launch an export of AOI-mean daily ERA5-Land (for FAO-56 ETo)."""
    from dfwl.gee.aoi import aoi_geometry
    from dfwl.gee.auth import init_ee
    from dfwl.gee.export import to_drive_table
    from dfwl.gee.features import era5_daily_means
    from dfwl.tables import have_table, table_name

    name = table_name("era5", aoi_id, year)
    if skip_existing and have_table(name):
        console.print(f"Skipped {name}: already downloaded")
        return
    if dry_run:
        console.print(f"Missing {name}")
        return
    init_ee()
    task = to_drive_table(era5_daily_means(aoi_geometry(aoi_id), year), name)
    console.print(f"Started {name}: task {task.id}")


def _labelled_features(aoi_ids: list[str] | None):
    from dfwl.crops.features import feature_sets, ndvi_columns
    from dfwl.crops.labels import label_field_years
    from dfwl.tables import load_tables

    table = load_tables("fy", aoi_ids)
    sets = feature_sets(table)
    labels = None
    if "cdl_code" in table:
        ndvi_max = table[ndvi_columns(table)].max(axis=1)
        labels = label_field_years(table["cdl_code"], table["cdl_fraction"], ndvi_max)
    return table, sets, labels


@app.command("train-classifier")
def train_classifier() -> None:
    """Week 3 benchmark (A, B, C, rule) and final model on the US field-year tables."""
    import joblib

    from dfwl.crops.benchmark import run_benchmark
    from dfwl.crops.classify import fit_final
    from dfwl.crops.labels import training_mask

    us = [r["id"] for r in aois()["training"]]
    table, sets, labels = _labelled_features(us)
    res = run_benchmark(table, sets, labels)
    TABLES.mkdir(parents=True, exist_ok=True)
    res.to_csv(TABLES / "crop_benchmark.csv", index=False)
    console.print(res.round(3).to_string(index=False))
    cv = res[(res["evaluation"] == "spatial_cv") & (res["feature_set"] != "rule")]
    best = str(cv.sort_values("macro_f1", ascending=False).iloc[0]["feature_set"])
    train_years = set(settings()["years"]["train"]) | set(settings()["years"]["test"])
    m = training_mask(labels) & table["year"].isin(train_years).to_numpy()
    X = sets[best][m].dropna()
    model = fit_final(X, labels[X.index].astype(str))
    # Phenology-only fallback: AlphaEarth has no layer for the current year yet
    X_a = sets["A"][m].dropna()
    fallback = fit_final(X_a, labels[X_a.index].astype(str))
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "feature_set": best,
            "columns": list(X.columns),
            "model": model,
            "fallback_columns": list(X_a.columns),
            "fallback_model": fallback,
        },
        MODEL_DIR / "crop_classifier.joblib",
    )
    console.print(f"Final model: feature set {best}, {len(X)} field-years")


@app.command("predict")
def predict(aoi_ids: list[str] = typer.Argument(None)) -> None:
    """Classify Saudi field-years with the saved model (crop_class, p_perennial)."""
    import joblib

    from dfwl.crops.predict import predict_with_fallback

    ids = aoi_ids or [r["id"] for r in aois()["transfer"]]
    bundle = joblib.load(MODEL_DIR / "crop_classifier.joblib")
    table, sets, _ = _labelled_features(ids)
    out = predict_with_fallback(bundle, sets, table)
    TABLES.mkdir(parents=True, exist_ok=True)
    out.to_parquet(TABLES / "crop_predictions.parquet")
    console.print(out.groupby(["region", "year", "crop_class"]).size().unstack(fill_value=0))
    n_fb = int((out["model_set"] == "A_fallback").sum())
    console.print(f"{n_fb} field-years used the phenology fallback (no embedding)")
    console.print(f"Skipped {len(table) - len(out)} field-years with missing features")


@app.command("fit-et")
def fit_et() -> None:
    """Week 4: fit Kc(NDVI) on OpenET (US), leave-one-county-out scores."""
    from dfwl.et.pipeline import fit_and_score, to_long
    from dfwl.tables import load_tables

    us = [r["id"] for r in aois()["training"]]
    model, scores = fit_and_score(to_long(load_tables("et", us)))
    TABLES.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    scores.to_csv(TABLES / "et_scores.csv", index=False)
    (MODEL_DIR / "kc_model.json").write_text(
        json.dumps({"slope": model.slope, "intercept": model.intercept, "kc_max": model.kc_max}),
        encoding="utf-8",
    )
    console.print(scores.round(3).to_string(index=False))
    console.print(f"Kc = {model.slope:.3f} x NDVI + {model.intercept:.3f}")
    pred = scores.attrs.get("annual_pred")
    if pred is not None and len(pred):
        from dfwl.et.plots import plot_et_heldout

        pred.to_parquet(TABLES / "et_heldout_annual.parquet")
        fig = plot_et_heldout(pred, OUTPUT_DIR / "figures" / "et_heldout_annual.png")
        console.print(f"Figure: {fig}")


@app.command("apply-et")
def apply_et(aoi_ids: list[str] = typer.Argument(None)) -> None:
    """Week 5: annual ET per Saudi field-year from Kc(NDVI) x ERA5 FAO-56 ETo."""
    import pandas as pd

    from dfwl.et.kc_model import KcModel
    from dfwl.et.pipeline import annual_et, eto_monthly_from_era5, net_of_rain
    from dfwl.tables import list_tables, load_tables

    ids = aoi_ids or [r["id"] for r in aois()["transfer"]]
    km = KcModel(**json.loads((MODEL_DIR / "kc_model.json").read_text(encoding="utf-8")))
    era5 = {(a, y): p for a, y, p in list_tables("era5")}
    parts = []
    for aoi_id in ids:
        et_tab = load_tables("et", [aoi_id])
        for year, sub in et_tab.groupby("year"):
            if (aoi_id, int(year)) not in era5:
                console.print(f"[yellow]No ERA5 table for {aoi_id} {year}; skipped[/yellow]")
                continue
            daily = pd.read_csv(era5[(aoi_id, int(year))])
            eto = eto_monthly_from_era5(daily, float(daily["elevation_m"].iloc[0]))
            rain = daily["rain_mm_year"].iloc[0] if "rain_mm_year" in daily else 0.0
            parts.append(net_of_rain(annual_et(sub, km, eto_month=eto), float(rain)))
    out = pd.concat(parts, ignore_index=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    out.to_parquet(TABLES / "et_saudi.parquet")
    console.print(out.groupby(["region", "year"])["et_mm_year"].describe().round(0))


@app.command("build-ledger")
def build_ledger() -> None:
    """Week 6: regional ledger, switch scenario, ban before/after, efficiency sensitivity."""
    import pandas as pd

    from dfwl.ledger.water_ledger import (
        ban_comparison,
        efficiency_sensitivity,
        field_volume_m3,
        grid_summary,
        regional_ledger,
        switch_scenario,
    )

    cfg = settings()
    pred = pd.read_parquet(TABLES / "crop_predictions.parquet")
    et = pd.read_parquet(TABLES / "et_saudi.parquet")
    fields = pred.merge(et, on=["field_id", "region", "year"], how="inner")
    eff = float(cfg["irrigation"]["center_pivot_efficiency"])
    led = regional_ledger(fields, efficiency=eff)
    fields.to_parquet(TABLES / "fields.parquet")
    led.to_parquet(TABLES / "regional_ledger.parquet")
    switch_scenario(led).to_csv(TABLES / "switch_scenario.csv", index=False)
    ban = ban_comparison(led, cfg["ban"]["baseline_years"], int(cfg["ban"]["first_post_ban_year"]))
    ban.to_csv(TABLES / "ban_comparison.csv", index=False)
    sens = efficiency_sensitivity(fields, cfg["irrigation"]["efficiency_sensitivity"])
    sens.to_csv(TABLES / "efficiency_sensitivity.csv", index=False)
    fields["volume_m3"] = field_volume_m3(fields["et_mm_year"], fields["area_ha"], eff)
    utm = {r["id"]: int(r["utm_epsg"]) for g in ("training", "transfer") for r in aois()[g]}
    grid = grid_summary(fields, utm, float(cfg["ledger"]["grid_km"]))
    grid.to_parquet(TABLES / "grid_5km.parquet")
    console.print(led.round(2).to_string(index=False))


@app.command("grace-trend")
def grace_trend(aoi_ids: list[str] = typer.Argument(None)) -> None:
    """Regional GRACE/GRACE-FO storage trend (cm/yr), context only (~300 km signal)."""
    import pandas as pd

    from dfwl.gee.auth import init_ee
    from dfwl.gee.checks import grace_series
    from dfwl.validation.agreement import linear_trend_per_year

    init_ee()
    ids = aoi_ids or [r["id"] for r in aois()["transfer"]]
    rows, series = [], []
    for aoi_id in ids:
        s = pd.DataFrame(grace_series(aoi_id))
        s["region"] = aoi_id
        series.append(s)
        rows.append(
            {
                "region": aoi_id,
                "n_months": len(s),
                "first": s["date"].min(),
                "last": s["date"].max(),
                "trend_cm_per_year": linear_trend_per_year(s["date"], s["lwe_cm"]),
            }
        )
    TABLES.mkdir(parents=True, exist_ok=True)
    pd.concat(series).to_csv(TABLES / "grace_series.csv", index=False)
    out = pd.DataFrame(rows)
    out.to_csv(TABLES / "grace_trend.csv", index=False)
    console.print(out.round(2).to_string(index=False))


@app.command("validate-saudi")
def validate_saudi(aoi_ids: list[str] = typer.Argument(None)) -> None:
    """Agreement tables per Saudi region (TRD 4.6): S1 cuts, WorldCereal, FTW, literature."""
    import geopandas as gpd
    import pandas as pd

    from dfwl.pivots.pipeline import fields_path
    from dfwl.pivots.score import score_pivots
    from dfwl.reference import reference_all_fields, reference_path
    from dfwl.tables import list_tables, load_tables
    from dfwl.validation.agreement import LIMITATION, agreement_table

    ids = aoi_ids or [r["id"] for r in aois()["transfer"]]
    preds = pd.read_parquet(TABLES / "crop_predictions.parquet")
    iou = settings()["scoring"]["iou_threshold"]
    have_fy = {a for a, _, _ in list_tables("fy")}
    for aoi_id in ids:
        if aoi_id not in have_fy:
            console.print(f"[yellow]No fy tables for {aoi_id}; skipped[/yellow]")
            continue
        table = load_tables("fy", [aoi_id])
        ftw = None
        ref_p = reference_path(aoi_id)
        years = sorted(settings()["reference"]["ftw_years"])
        det = fields_path(aoi_id, years[0])
        if ref_p.exists() and det.exists():
            ref = gpd.read_parquet(ref_p)
            ref = ref[ref["year"] == years[0]] if "year" in ref else ref
            utm = f"EPSG:{find_aoi(aoi_id)['utm_epsg']}"
            ref_all = reference_all_fields(aoi_id, years[0])
            ftw = score_pivots(gpd.read_parquet(det), ref, utm, iou, ref_all).as_dict()
        out = agreement_table(aoi_id, preds[preds["region"] == aoi_id], table, ftw)
        TABLES.mkdir(parents=True, exist_ok=True)
        out.to_csv(TABLES / f"agreement_{aoi_id}.csv", index=False)
        console.print(out.drop(columns=["limitation"]).round(3).to_string(index=False))
    console.print(f"[bold]{LIMITATION}[/bold]")


@app.command("report-us")
def report_us() -> None:
    """Collect US validation results against PRD targets into accuracy_us.csv."""
    from dfwl.validation.report import us_accuracy

    out = us_accuracy(TABLES)
    out.to_csv(TABLES / "accuracy_us.csv", index=False)
    console.print(out.to_string(index=False))


@app.command("export-dashboard")
def export_dashboard(
    out: Path = typer.Option(Path("docs/dashboard/data.json"), help="JSON for docs/index.html"),
) -> None:
    """Write region-year totals and validation tables for the public dashboard."""
    from dfwl.dashboard import build_dashboard_data

    data = build_dashboard_data(TABLES)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8")
    console.print(f"Wrote {out} ({out.stat().st_size:,} bytes, {len(data['ledger'])} ledger rows)")


if __name__ == "__main__":
    app()

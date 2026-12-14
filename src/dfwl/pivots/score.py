"""Object-level scoring of detected pivots against reference polygons (no `ee`)."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import geopandas as gpd
import numpy as np
import shapely


@dataclass(frozen=True)
class PivotScore:
    n_pred: int
    n_ref: int
    tp: int
    fp: int
    fn: int
    precision: float
    recall: float
    f1: float
    iou_threshold: float
    median_area_error_pct: float
    pred_median_area_ha: float = float("nan")
    ref_median_area_ha: float = float("nan")
    ref_median_best_iou: float = float("nan")  # diagnostic: best IoU of each ref, median
    # Precision against ALL reference fields in the area range (shape-tolerant), and the
    # F1 of that precision with recall on circular fields. NaN when no `ref_all` given.
    precision_all_fields: float = float("nan")
    f1_mixed: float = float("nan")

    def as_dict(self) -> dict[str, float | int]:
        return asdict(self)


def match_pivots(
    pred: gpd.GeoDataFrame, ref: gpd.GeoDataFrame, metric_crs: str, iou_threshold: float = 0.5
) -> list[tuple[int, int, float]]:
    """One-to-one matches (pred_idx, ref_idx, iou) with IoU >= threshold.

    Greedy by descending IoU, which equals optimal assignment when IoU >= 0.5
    (two polygons cannot both overlap a third by more than half of their union).
    Indices are positional.
    """
    if pred.empty or ref.empty:
        return []
    p = pred.to_crs(metric_crs).geometry.reset_index(drop=True)
    r = ref.to_crs(metric_crs).geometry.reset_index(drop=True)
    pi, ri = r.sindex.query(p, predicate="intersects")
    if len(pi) == 0:
        return []
    pg = p.iloc[pi].to_numpy()
    rg = r.iloc[ri].to_numpy()
    inter = shapely.area(shapely.intersection(pg, rg))
    union = shapely.area(shapely.union(pg, rg))
    iou = np.where(union > 0, inter / union, 0.0)
    order = np.argsort(-iou)
    used_p: set[int] = set()
    used_r: set[int] = set()
    matches = []
    for k in order:
        if iou[k] < iou_threshold:
            break
        a, b = int(pi[k]), int(ri[k])
        if a in used_p or b in used_r:
            continue
        used_p.add(a)
        used_r.add(b)
        matches.append((a, b, float(iou[k])))
    return matches


def best_iou_per_ref(pred: gpd.GeoDataFrame, ref: gpd.GeoDataFrame, metric_crs: str) -> float:
    """Median over reference fields of the best IoU with any prediction (0 if none)."""
    if ref.empty:
        return float("nan")
    best = np.zeros(len(ref))
    if not pred.empty:
        p = pred.to_crs(metric_crs).geometry.reset_index(drop=True)
        r = ref.to_crs(metric_crs).geometry.reset_index(drop=True)
        pi, ri = r.sindex.query(p, predicate="intersects")
        if len(pi):
            pg, rg = p.iloc[pi].to_numpy(), r.iloc[ri].to_numpy()
            inter = shapely.area(shapely.intersection(pg, rg))
            union = shapely.area(shapely.union(pg, rg))
            np.maximum.at(best, ri, np.where(union > 0, inter / union, 0.0))
    return float(np.median(best))


def score_pivots(
    pred: gpd.GeoDataFrame,
    ref: gpd.GeoDataFrame,
    metric_crs: str,
    iou_threshold: float = 0.5,
    ref_all: gpd.GeoDataFrame | None = None,
) -> PivotScore:
    """Object precision, recall and F1 at IoU >= threshold, plus median area error (%).

    `ref_all`: every reference field (not only circles). A pivot inside a square field
    still has IoU pi/4 = 0.785 with it, so precision against `ref_all` tolerates
    reference polygons that keep the pivot's corners.
    """
    matches = match_pivots(pred, ref, metric_crs, iou_threshold)
    tp = len(matches)
    fp = len(pred) - tp
    fn = len(ref) - tp
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    if matches:
        pa = pred.to_crs(metric_crs).geometry.area.to_numpy()
        ra = ref.to_crs(metric_crs).geometry.area.to_numpy()
        err = [100 * (pa[a] - ra[b]) / ra[b] for a, b, _ in matches]
        med = float(np.median(err))
    else:
        med = float("nan")
    pa_ha = pred.to_crs(metric_crs).geometry.area.to_numpy() / 1e4 if len(pred) else []
    ra_ha = ref.to_crs(metric_crs).geometry.area.to_numpy() / 1e4 if len(ref) else []
    p_all = f1_mixed = float("nan")
    if ref_all is not None:
        n_ok = len(match_pivots(pred, ref_all, metric_crs, iou_threshold))
        p_all = n_ok / len(pred) if len(pred) else 0.0
        f1_mixed = 2 * p_all * recall / (p_all + recall) if p_all + recall else 0.0
    return PivotScore(
        precision_all_fields=p_all,
        f1_mixed=f1_mixed,
        pred_median_area_ha=float(np.median(pa_ha)) if len(pa_ha) else float("nan"),
        ref_median_area_ha=float(np.median(ra_ha)) if len(ra_ha) else float("nan"),
        ref_median_best_iou=best_iou_per_ref(pred, ref, metric_crs),
        n_pred=len(pred),
        n_ref=len(ref),
        tp=tp,
        fp=fp,
        fn=fn,
        precision=precision,
        recall=recall,
        f1=f1,
        iou_threshold=iou_threshold,
        median_area_error_pct=med,
    )

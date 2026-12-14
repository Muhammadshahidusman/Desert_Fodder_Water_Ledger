"""Apply the saved crop classifier, falling back to phenology where embeddings are missing."""

from __future__ import annotations

from typing import Any

import pandas as pd


def predict_with_fallback(
    bundle: dict[str, Any], sets: dict[str, pd.DataFrame], table: pd.DataFrame
) -> pd.DataFrame:
    """crop_class and p_perennial per field-year; `model_set` says which model was used."""
    keep = ["field_id", "region", "year", "area_ha", "x_m", "y_m"]
    main_x = sets.get(bundle["feature_set"], pd.DataFrame(index=table.index)).reindex(
        columns=bundle["columns"]
    )
    fb_x = sets["A"].reindex(columns=bundle["fallback_columns"])
    use_main = main_x.notna().all(axis=1)
    use_fb = ~use_main & fb_x.notna().all(axis=1)
    parts = []
    for mask, x, model, name in (
        (use_main, main_x, bundle["model"], bundle["feature_set"]),
        (use_fb, fb_x, bundle["fallback_model"], "A_fallback"),
    ):
        if not mask.any():
            continue
        proba = model.predict_proba(x[mask])
        classes = list(model.classes_)
        out = table.loc[mask, keep].copy()
        out["crop_class"] = [classes[i] for i in proba.argmax(axis=1)]
        out["p_perennial"] = proba[:, classes.index("perennial_fodder")]
        out["model_set"] = name
        parts.append(out)
    if not parts:
        return pd.DataFrame(columns=[*keep, "crop_class", "p_perennial", "model_set"])
    return pd.concat(parts).sort_index()

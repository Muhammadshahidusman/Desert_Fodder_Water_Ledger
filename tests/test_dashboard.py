import pandas as pd

from dfwl.dashboard import build_dashboard_data


def test_dashboard_data_is_regional_and_scores_checks(tmp_path):
    led = pd.DataFrame(
        {
            "region": ["sa_al_jawf", "sa_al_jawf", "az_la_paz"],
            "year": [2017, 2017, 2017],
            "crop_class": ["perennial_fodder", "fallow", "fallow"],
            "n_fields": [10, 2, 5],
            "area_ha": [500.0, 20.0, 30.0],
            "volume_m3": [5e6, 1e5, 1e5],
            "volume_mcm": [5.0, 0.1, 0.1],
            "field_id": ["x", "y", "z"],
        }
    )
    led.to_parquet(tmp_path / "regional_ledger.parquet")
    pd.DataFrame(
        {
            "check": ["pivots_vs_ftw", "optical_vs_sentinel1"],
            "f1_mixed": [0.7, float("nan")],
            "agreement": [float("nan"), 0.9],
            "kappa": [float("nan"), 0.2],
        }
    ).to_csv(tmp_path / "agreement_sa_al_jawf.csv", index=False)
    d = build_dashboard_data(tmp_path)
    assert {r["region"] for r in d["ledger"]} == {"sa_al_jawf"}  # transfer regions only
    assert "field_id" not in d["ledger"][0]
    checks = {c["check"]: c for c in d["saudi_checks"]}
    assert checks["pivots_vs_ftw"]["meets_target"] is False
    assert checks["optical_vs_sentinel1"]["meets_target"] is True
    assert checks["optical_vs_sentinel1_kappa"]["value"] == 0.2

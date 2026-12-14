from dfwl.config import aois, dataset_id, find_aoi, settings


def test_settings_load():
    s = settings()
    assert s["ban"]["effective_date"] == "2026-11-16"
    assert 0 < s["irrigation"]["center_pivot_efficiency"] <= 1


def test_aois_have_geometry_source():
    for group in ("training", "transfer"):
        for rec in aois()[group]:
            assert "geoid" in rec or "bbox" in rec


def test_lookup():
    assert find_aoi("sa_al_jawf")["role"] == "transfer"
    assert dataset_id("cdl") == "USDA/NASS/CDL"

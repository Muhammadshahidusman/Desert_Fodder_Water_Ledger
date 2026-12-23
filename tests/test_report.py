import json

from dfwl.validation.report import us_accuracy


def test_pivot_rows_use_f1_mixed_and_include_holdout(tmp_path):
    rows = [
        {"region": "az_la_paz", "year": 2023, "f1": 0.15, "f1_mixed": 0.30},
        {"region": "ca_imperial", "year": 2023, "f1": 0.0},
    ]
    for r in rows:
        (tmp_path / f"pivot_score_{r['region']}_{r['year']}.json").write_text(json.dumps(r))
    out = us_accuracy(tmp_path).set_index("where")
    assert out.loc["az_la_paz 2023", "value"] == 0.30
    assert out.loc["ca_imperial 2023", "value"] == 0.0
    assert not out["meets_target"].any()

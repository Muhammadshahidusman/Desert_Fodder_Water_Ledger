import pandas as pd

from dfwl.crops.labels import CHECK, FALLOW, PERENNIAL, SEASONAL, label_field_years, training_mask


def test_label_rules():
    code = pd.Series([36, 24, 61, 37, 36, 36, 121, 1])
    frac = pd.Series([0.9, 0.8, 0.95, 0.9, 0.5, 0.9, 0.9, 0.9])
    nmax = pd.Series([0.8, 0.7, 0.2, 0.7, 0.8, 0.25, 0.1, 0.6])
    got = label_field_years(code, frac, nmax).tolist()
    assert got[0] == PERENNIAL
    assert got[1] == SEASONAL
    assert got[2] == FALLOW
    assert got[3] == CHECK
    assert pd.isna(got[4])  # mixed field (CDL fraction < 0.7)
    assert got[5] == FALLOW  # alfalfa code but never green: fallow
    assert pd.isna(got[6])  # developed land is not a field: excluded
    assert got[7] == SEASONAL  # corn


def test_training_mask_excludes_check_and_na():
    labels = pd.Series([PERENNIAL, CHECK, pd.NA, SEASONAL, FALLOW])
    assert training_mask(labels).tolist() == [True, False, False, True, True]

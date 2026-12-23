from dfwl.tables import have_table, list_tables, table_name


def test_table_name_and_have_table(tmp_path):
    name = table_name("fy", "al_jawf", 2024, 1)
    assert name == "fy_al_jawf_2024_c1"
    assert not have_table(name, tmp_path)
    (tmp_path / f"{name}.csv").write_text("a\n1\n")
    assert have_table(name, tmp_path)
    assert list_tables("fy", tmp_path) == [("al_jawf", 2024, tmp_path / f"{name}.csv")]

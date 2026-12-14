import pytest


@pytest.mark.gee
def test_ee_initialises():
    import ee

    from dfwl.gee.auth import init_ee

    init_ee()
    assert ee.Number(2).getInfo() == 2

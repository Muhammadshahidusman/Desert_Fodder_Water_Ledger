import os

import pytest


def pytest_collection_modifyitems(config, items):
    if os.getenv("EE_PROJECT") and os.getenv("RUN_GEE_TESTS") == "1":
        return
    skip = pytest.mark.skip(reason="set EE_PROJECT and RUN_GEE_TESTS=1 to run Earth Engine tests")
    for item in items:
        if "gee" in item.keywords:
            item.add_marker(skip)

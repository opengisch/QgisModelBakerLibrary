import pytest


def pytest_collection_modifyitems(config, items):
    """We skip testing mssql for the moment until we decided here https://github.com/opengisch/QgisModelBaker/issues/1211"""
    skip_mssql = pytest.mark.skip(reason="MSSQL tests are disabled")
    for item in items:
        if "mssql" in item.name.lower():
            item.add_marker(skip_mssql)

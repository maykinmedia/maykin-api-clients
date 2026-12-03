import pytest

pytest_plugins = ["mac_test_services.pytest_plugin"]


@pytest.fixture(scope="session")
def vcr_config():
    return {
        "match_on": [
            "method",
            "scheme",
            "host",
            "port",
            "path",
            "query",
        ],
        "filter_headers": ["authorization"],
    }

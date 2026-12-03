"""
Settings for the test stack: the docker settings without persistent database
connections.

Open Forms hardcodes ``CONN_MAX_AGE = 60`` (not configurable through the environment),
but the service manager drops and re-creates the database to reset it - persistent
connections would then fail on the first request after every reset.

Mounted as ``openforms.conf.maykin_api_clients_tests``.
"""

from .docker import *  # noqa: F403

for db_config in DATABASES.values():  # noqa: F405
    db_config["CONN_MAX_AGE"] = 0

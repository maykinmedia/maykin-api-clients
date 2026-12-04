"""
Docker compose based test stacks of real APIs, with reproducible state.

The core (this package minus :mod:`.pytest_plugin`) does not depend on pytest, so it
can be reused with other test runners. See ``docs/testing.rst`` for the workflow.
"""

from .database import SharedDatabase
from .definitions import SERVICES, Seeder, ServiceDefinition
from .handle import ServiceHandle
from .service import Service, ServiceNotRunning

__all__ = [
    "SERVICES",
    "Seeder",
    "Service",
    "ServiceDefinition",
    "ServiceHandle",
    "ServiceNotRunning",
    "SharedDatabase",
]

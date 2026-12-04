# mac-test-services

Runs the live-API test stacks of the maykin-api-clients repository (`docker/`) with
reproducible state, and the pytest plugin that uses them. This is a development tool
and is never published.

Install it editable, next to the library, from the repository root:

```bash
uv pip install -e ".[tests]" -e ./service-manager
```

It finds the compose files through its source location, so it needs an editable
install. To point it elsewhere, set `MAC_TEST_SERVICES_DOCKER_DIR`.

```bash
mac-test-services --help
mac-test-services --install-completion  # shell completion
```

See `docs/testing.rst` for the workflow.

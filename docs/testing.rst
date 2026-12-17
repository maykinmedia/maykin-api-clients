.. _testing:

=======
Testing
=======

The client tests run against recorded HTTP interactions (VCR cassettes), so a normal
test run needs no network or docker:

.. code-block:: bash

    pytest

To record (or re-record) cassettes, the tests talk to real instances of the APIs. The
*service manager* (``mac-test-services``, in ``service-manager/``) runs those as docker
compose stacks with reproducible state. It's a separate, unpublished package next to
the library. Install both editable:

.. code-block:: bash

    uv pip install -e ".[tests]" -e ./service-manager

Products
========

Each product has its own compose project in ``docker/<name>/``, so you only run (and
pay the memory for) what you're working on. The products share one Postgres cluster
(``docker/postgres/``), with separate databases per product. Each product has its own
redis. Every ``docker/*`` directory has a ``README.md`` that documents the stack: the
credentials, the notable settings and what changes to it cause.

.. list-table::
   :header-rows: 1

   * - Name
     - Image
     - URL
   * - ``open-zaak``
     - ``openzaak/open-zaak``
     - ``http://localhost:8339``
   * - ``open-klant``
     - ``maykinmedia/open-klant``
     - ``http://localhost:8338``
   * - ``open-product``
     - ``maykinmedia/open-product``
     - ``http://localhost:8340``
   * - ``open-forms``
     - ``openformulieren/open-forms``
     - ``http://localhost:8341``

The shared Postgres cluster is published on ``127.0.0.1:54320`` (user ``postgres``,
no password).

The image tags are pinned in the compose files. That's the single source of truth for
the API versions in the recorded cassettes - bump them deliberately and re-record.

``mac-test-services status`` shows the credentials. You can log in to
the admin of every product with ``admin`` / ``admin``.

Workflow
========

Start the stack(s) you need, then run the tests against them:

.. code-block:: bash

    mac-test-services up open-klant
    pytest tests/... --services=reuse --record-mode=rewrite

Prefer ``--record-mode=rewrite`` over ``all``: ``all`` appends to existing cassettes,
so requests that the tests no longer make stay in them.

``--services`` decides where the services come from:

``off`` (default)
    Replay the cassettes, no docker involved.
``reuse``
    Use the running stacks. Fails with a hint if a stack isn't running. The fastest
    loop: start once, run the tests many times.
``auto``
    Start the stacks the selected tests need, and stop the ones it started at the end
    (unless ``--keep-services``). Stacks you started yourself are left alone.

Recording without live services (``--record-mode`` other than ``none`` with
``--services=off``) is refused.

Commands
--------

.. code-block:: bash

    mac-test-services up [name ...]       # start + baseline
    mac-test-services status [name ...]   # state, image, URL, credentials
    mac-test-services reset [name ...]    # restore the baseline
    mac-test-services reseed [name ...]   # run the seeders again
    mac-test-services logs <name|postgres> [-f]
    mac-test-services stop [name ...]     # pause, `up` resumes
    mac-test-services down [name ...]     # remove, including data

Like ``docker compose``, the commands act on all services when none are named.

``up`` starts the shared Postgres cluster when needed, and then the stacks in
parallel. ``down <name>`` only drops that product's databases, while ``down`` and
``stop`` without names also remove or stop the cluster. ``mac-test-services --install-completion`` sets up shell completion.

State
=====

The state of a stack is built in layers:

1. **Configuration** - the init container runs the migrations and, where the product
   supports it,
   `setup-configuration <https://github.com/maykinmedia/django-setup-configuration>`_
   with ``docker/<name>/setup_configuration/data.yaml`` for the API credentials. Products
   without a setup-configuration step for their own API credentials (Open Product, Open
   Forms) get a user with a fixed DRF token from ``docker/_shared/bootstrap_user.py``,
   which only uses public Django/DRF models. The products' own environment variables
   create the admin users where they're supported. See the README of each stack.
2. **Baseline data** - *seeders* (see ``mac_test_services/definitions.py``) create
   data that many tests need, through the API (clients). See :ref:`philosophy` for why
   there are no Django fixtures.
3. **Test data** - tests create what they need in fixtures, through the API (clients).

After layers 1 and 2, the manager snapshots the database as a Postgres template
database in the shared cluster. Every test that uses a service fixture starts from that baseline: the reset
re-creates the database from the template and flushes redis, which takes a fraction of
a second and needs no Django process.

The snapshots are tagged with fingerprints of the compose configuration, the files in
``docker/<name>/``, ``docker/_shared/`` and ``docker/postgres/`` (except the READMEs)
and the seeders' source code. When one of those changes, the next ``up`` (or test run)
rebuilds the state automatically - no manual fiddling with volumes.

Writing tests
=============

Request the service through its fixture: ``open_zaak``, ``open_klant``,
``open_product`` or ``open_forms``. They provide a
``mac_test_services.ServiceHandle`` with the base URL and credentials, the
same whether the service is live or replayed:

.. code-block:: python

    import pytest

    pytestmark = [pytest.mark.vcr]


    def test_something(open_klant):
        with open_klant.api_client(path="klantinteracties/api/v1/") as client:
            client.post("partijen", json={...})
            ...

``ServiceHandle.reset()`` restores the baseline in the middle of a test (a no-op when
replaying).

Adding baseline data
--------------------

Add a seeder to the service definition in
``service-manager/src/mac_test_services/definitions.py``:

.. code-block:: python

    def seed_open_product_themes(service: ServiceHandle) -> None:
        with service.api_client(path="producttypen/api/v1/") as client:
            client.post("themas", json={...}).raise_for_status()

The next run detects the changed seeders and rebuilds the baseline.

Adding a product
----------------

1. Add ``docker/<name>/compose.yaml``, following the existing ones. It needs:

   - no ``db`` service: connect to ``DB_HOST=postgres`` as ``postgres``, with a unique
     ``DB_NAME``. The service manager creates the database.
   - its own ``redis``.
   - an ``init`` service that runs setup-configuration.
   - a ``web`` service with a healthcheck, publishing a unique port.

   ``init`` and ``web`` join the shared ``maykin-api-clients-tests`` network (to reach
   Postgres and the other products).
2. Add ``docker/<name>/README.md``, following the existing ones, and keep the note at
   the top of the compose file that changes must be reflected in it.
3. Make sure the web service doesn't keep database connections open across requests
   (``DB_CONN_MAX_AGE=0``, ``DB_POOL_ENABLED=false`` for open-api-framework based
   products, a settings override otherwise - see ``docker/open-forms/test_settings.py``).
   The reset drops the database, which breaks persistent connections.
4. Add the ``ServiceDefinition`` (with the same ``db_name``) to
   ``service-manager/src/mac_test_services/definitions.py`` and a fixture to
   ``service-manager/src/mac_test_services/pytest_plugin.py``.

Requirements: docker with compose 2.23 or newer.

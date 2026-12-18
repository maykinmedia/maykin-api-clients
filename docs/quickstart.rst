==========
Quickstart
==========

Installation
============

* Install from PyPI using ``uv``:

   .. code-block:: bash

      uv pip install maykin-api-clients

Requirements
============

* API root URLs where each relevant API is hosted.
* Credentials for the relevant APIs with the intended read/write permissions.

Usage
=====

Although we'll be using the :ref:`clients_open_product` as an example, the pattern
described here applies to all clients in this library.

First, import and instantiate the client you want to use. All clients accept the common
arguments ``base_url`` (the root that relative paths are resolved against) and
``request_kwargs`` (defaults passed to every underlying :mod:`requests` call). On top of
that, each client supports parameters tailored to its API:

.. code-block:: python

    from maykin_api_clients.contrib.open_product.client import OpenProductClient


    client = OpenProductClient(
        base_url="https://open-product.example.com",
        request_kwargs={"timeout": 3},
        token="super-secret-token-taken-from-the-env",  # auth differs per client
        language_code="nl",  # sets the Accept-Language header
    )

Since this is built on top of :doc:`ape_pie <ape_pie:index>`, constructing clients from
:doc:`zgw_consumers <zgw_consumers:index>` services also works, allowing you to store
configuration in the database of Django projects:

.. code-block:: python

    from zgw_consumers.client import build_client
    from zgw_consumers.models import Service

    from maykin_api_clients.contrib.open_product.client import OpenProductClient


    service = Service.objects.get(slug="open-product")
    client = build_client(
        service,
        client_factory=OpenProductClient,
        language_code="nl",  # extra keyword arguments are passed to the client
    )

Clients organize their functionality according *resources*, which in turn expose
one or more *operations*. For instance, the Open Product client exposes a ``Thema``
resource with a ``list`` and ``retrieve`` operation:

.. code-block:: python

    from uuid import UUID

    from maykin_api_clients.contrib.open_product import ThemaParams

    with client:
        themes = client.Thema.list(params=ThemaParams(gepubliceerd=True))
        product_type = client.ProductType.retrieve(
            uuid=UUID("cf9402a7-8fc9-4de5-8f86-1c946971c6cf")
        )

    print(themes)
    # PaginatedResponseBody(count=3, next=None, previous=None, results=[Thema(uuid=UUID('...'), naam='Afval', ...), ...])

    print(product_type)
    # ProductType(naam='Parkeervergunning', code='PARKVER', ..., uuid=UUID('cf9402a7-8fc9-4de5-8f86-1c946971c6cf'), themas=[NestedThema(...)], ...)


.. note:: Some things stand out here

    1. Use a context manager when using the client - it leads to connection pooling and
       proper resource cleanup.
    2. Query parameters are strongly typed.
    3. Operations are always called with keyword arguments - they do not support
       positional arguments.
    4. The return types are Python objects/class instances which are strongly typed.


You should see the available resources in your IDE/code editor if you have the right
LSP-plugins enabled, or you can of course discover them in the :ref:`clients_index`
documentation.

Further reading
===============

The quickstart only scratches the surface of what this library offers.

For client users, recommend topics are:

* :ref:`Customizing client resources <reference_resources>`
* :ref:`Error handling (as a client user)<reference_error_handling_client_user>`

Client authors should familiarize themselves with the whole :ref:`reference_index`.


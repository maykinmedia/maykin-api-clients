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

We'll be using the Open Product client as an example. The pattern applies to all clients
in this library.

Import and instantiate the client you want to use. Each client supports client specific
parameters tuned to how its API works:

.. code-block:: python

    from maykin_api_clients.contrib.open_product.client import OpenProductClient


    client = OpenProductClient(
        base_url="https://open-product.example.com",
        request_kwargs={"timeout": 3},
        token="super-secret-token-taken-from-the-env",
        language_code="nl",  # sets the Accept-Language header
    )

.. tip:: Since this is built on top of :mod:`ape_pie`, constructing clients from
   zgw-consumers services works really well, allowing you to store configuration in the
   database of Django projects!

The clients have *resources* that are available as attributes. On the resources you can
perform *operations*, which make the actual API calls. You should see the available
resources in your IDE/code editor if you have the right LSP-plugins enabled, or you can
of course discover them in the :ref:`clients_index` documentation.

Call the operations to make API calls:

.. code-block:: python

    from maykin_api_clients.contrib.open_product.client import ThemaParams

    with client:
        themes = client.Thema.list(params=ThemaParams(gepubliceerd=False))
        product_type = client.ProductType.retrieve(
            uuid=UUID("cf9402a7-8fc9-4de5-8f86-1c946971c6cf")
        )

    all_themes_published = set(
        theme.uuid for theme in product_type.themas
    ).isdisjoint(theme.uuid for theme in themes)

.. note:: Some things stand out here

    1. Use a context manager when using the client - it leads to connection pooling and
       proper resource cleanup.
    2. Query parameters are strongly typed.
    3. Operations are always called with keyword arguments - they do not support
       positional arguments.
    4. The return types are Python objects/class instances which are strongly typed.

Further reading
===============

The quickstart only scratches the surface of what this library offers.

For client users, recommend topics are:

* :ref:`Customizing client resources <reference_resources>`
* :ref:`Error handling (as a client user)<reference_error_handling_client_user>`

Client authors should familiarize themselves with the whole :ref:`reference_index`.


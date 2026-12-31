.. _clients_kvk:

===
KvK
===

Client for the APIs of the `Kamer van Koophandel <https://developers.kvk.nl/documentation>`_:
Basisprofiel, Naamgeving, Vestigingsprofiel and Zoeken.

.. code-block:: python

    from maykin_api_clients.contrib.kvk import KvKClient

Setting up the client
=====================

The client needs an API key, which KvK issues per environment. It defaults to the
production environment:

.. code-block:: python

    from maykin_api_clients.contrib.kvk import KvKClient

    with KvKClient(api_key="...") as client:
        ...

To use the test environment instead, pass ``KVK_TEST_URL``. Its API key is publicly
available in the `KvK testing documentation
<https://developers.kvk.nl/documentation/testing>`_ - check there for the current key if
the one below no longer works:

.. code-block:: python

    from maykin_api_clients.contrib.kvk import KVK_TEST_URL, KvKClient

    with KvKClient(
        base_url=KVK_TEST_URL,
        api_key="l7xx1f2691f2520d487b902f4e0b57a0b197",
    ) as client:
        basisprofiel = client.Basisprofiel.retrieve(kvk_nummer="69599084")

    print(basisprofiel.naam)
    # Test EMZ Dagobert

The test environment only contains fictional registrations. KvK lists the
`KvK-nummers you can use there <https://developers.kvk.nl/documentation/testing>`_,
including numbers that return an error response (e.g. ``90004973``).

.. note:: Both environments use the "Staat der Nederlanden Private Root CA – G1"
   certificate chain, which is not in the ``certifi`` bundle that ``requests`` uses by
   default. Pass the CA bundle to verify against with
   ``request_kwargs={"verify": "/path/to/ca-bundle.pem"}``.

Resources and operations
========================

The KvK APIs are versioned independently, and each resource targets the version of its
API. Every API resource is a resource on the client, and the sub-resources of the
Basisprofiel (``/eigenaar``, ``/hoofdvestiging``, ``/vestigingen``) are resources of
their own:

.. list-table::
   :header-rows: 1

   * - Operation
     - API
     - Returns
   * - ``client.Basisprofiel.retrieve(kvk_nummer=...)``
     - Basisprofiel v1
     - ``Basisprofiel``
   * - ``client.Eigenaar.retrieve(kvk_nummer=...)``
     - Basisprofiel v1
     - ``Eigenaar``
   * - ``client.Hoofdvestiging.retrieve(kvk_nummer=...)``
     - Basisprofiel v1
     - ``Vestiging``
   * - ``client.Vestigingen.list(kvk_nummer=...)``
     - Basisprofiel v1
     - ``VestigingList``
   * - ``client.Naamgeving.retrieve(kvk_nummer=...)``
     - Naamgeving v1
     - ``Naamgeving``
   * - ``client.Vestigingsprofiel.retrieve(vestigingsnummer=...)``
     - Vestigingsprofiel v1
     - ``Vestiging``
   * - ``client.Zoeken.list(params=...)``
     - Zoeken v2
     - ``Resultaat``

Looking up a registration
-------------------------

.. code-block:: python

    from maykin_api_clients.contrib.kvk import BasisprofielParams
    from maykin_api_clients.core import UNSET

    basisprofiel = client.Basisprofiel.retrieve(kvk_nummer="68750110")
    print(basisprofiel.naam)

    # include the BAG data (coordinates etc.) of the addresses
    hoofdvestiging = client.Hoofdvestiging.retrieve(
        kvk_nummer="68750110",
        params=BasisprofielParams(geo_data=True),
    )

    # the vestigingen of the registration, and the details of each of them
    vestiging_list = client.Vestigingen.list(kvk_nummer="68750110")
    for vestiging in vestiging_list.vestigingen or []:
        if vestiging.vestigingsnummer is UNSET:
            continue
        profiel = client.Vestigingsprofiel.retrieve(
            vestigingsnummer=vestiging.vestigingsnummer
        )

Searching
---------

Search parameters are passed as a params object. Most of them can be combined freely,
but searching by postcode is only possible in combination with a huisnummer or
postbusnummer - these combinations are separate classes, so you can't send an invalid
combination:

.. code-block:: python

    from maykin_api_clients.contrib.kvk import (
        ZoekenParams,
        ZoekenPostcodeHuisnummerParams,
    )

    resultaat = client.Zoeken.list(params=ZoekenParams(naam="Kamer van Koophandel"))

    resultaat = client.Zoeken.list(
        params=ZoekenPostcodeHuisnummerParams(
            postcode="3511BT",
            huisnummer=300,
            type=["hoofdvestiging"],
            resultaten_per_pagina=50,
        )
    )
    for item in resultaat.resultaten or []:
        print(item.kvk_nummer, item.naam)

.. warning:: When nothing matches, the API does **not** return an empty result, but
   responds with a ``404`` and error code ``IPD5200`` - which raises
   :class:`~maykin_api_clients.contrib.kvk.NotFound` (see :ref:`clients_kvk_errors`).
   Handle it where "no results" is a normal outcome.

   Check the error code rather than only the status code: a ``404`` can also mean a
   misconfigured base URL or a proxy error, which you don't want to mistake for an
   empty search result.

   .. code-block:: python

       from maykin_api_clients.contrib.kvk import NotFound
       from maykin_api_clients.core import UNSET

       try:
           resultaat = client.Zoeken.list(params=ZoekenParams(naam="Bestaat niet"))
       except NotFound as exc:
           no_results = (
               (response_data := exc.response_data) is not None
               and response_data.fout is not UNSET
               and any(fout.code == "IPD5200" for fout in response_data.fout)
           )
           if not no_results:
               raise
           resultaten = []
       else:
           resultaten = resultaat.resultaten or []

Working with the responses
==========================

Optional attributes
-------------------

The specs mark (almost) all response attributes as optional, and the API leaves out
attributes rather than sending ``null``. Absent attributes are ``UNSET``, so check
for it before using a value - type checkers understand this check:

.. code-block:: python

    if basisprofiel.handelsnamen is not UNSET:
        for handelsnaam in basisprofiel.handelsnamen:
            print(handelsnaam.naam)

Dates
-----

KvK sends dates as ``yyyymmdd`` strings, which are kept as strings. The start and end
dates (``datumAanvang``/``datumEinde``) may be partial, with ``00`` for the unknown
parts - so they're also available as :class:`PartialDate`, which doesn't guess the
unknown parts:

.. code-block:: python

    from maykin_api_clients.contrib.kvk import PartialDate

    registratie = basisprofiel.materiele_registratie
    if registratie is not UNSET and (aanvang := registratie.aanvang) is not None:
        aanvang.as_date()  # a datetime.date, or None if the date is partial
        aanvang.earliest()  # e.g. 2012-01-01 for "20120100"
        aanvang.latest()  # e.g. 2012-01-31 for "20120100"

    # other date attributes can be parsed explicitly
    if basisprofiel.formele_registratiedatum is not UNSET:
        PartialDate.parse(basisprofiel.formele_registratiedatum)

.. _clients_kvk_errors:

Errors
------

Error responses raise an exception class per status code, which all derive from
:class:`~maykin_api_clients.contrib.kvk.KvKResponseError`:

=========== ======================================================================
Status code Exception class
=========== ======================================================================
400         :class:`~maykin_api_clients.contrib.kvk.ValidationError`
401         :class:`~maykin_api_clients.contrib.kvk.AuthenticationFailed`
403         :class:`~maykin_api_clients.contrib.kvk.PermissionDenied`
404         :class:`~maykin_api_clients.contrib.kvk.NotFound`
406         :class:`~maykin_api_clients.contrib.kvk.NotAcceptable`
other       :class:`~maykin_api_clients.contrib.kvk.KvKResponseError`
=========== ======================================================================

The KvK error body is decoded into
:class:`~maykin_api_clients.contrib.kvk.ErrorResponseBody` and available as
``exc.response_data``. See :ref:`reference_error_handling_client_user` for the other
errors, like network-level problems.

.. code-block:: python

    from maykin_api_clients.contrib.kvk import NotFound

    try:
        hoofdvestiging = client.Hoofdvestiging.retrieve(kvk_nummer="90004760")
    except NotFound as exc:
        if (response_data := exc.response_data) is not None and (
            response_data.fout is not UNSET
        ):
            for fout in response_data.fout:
                print(fout.code, fout.omschrijving)

Note that the API responds with a 404 in some situations you might not expect:

* :meth:`Zoeken.list` when nothing matches, rather than an empty result.
* :meth:`Hoofdvestiging.retrieve` for registrations without vestigingen (e.g. a
  stichting without an onderneming).

A ``401`` (e.g. an invalid API key) has an empty body, so ``exc.response_data`` is
``None``.

Using your own types
====================

If the shipped types don't fit your use case - for example because you only need a
couple of attributes - you can decode the response into your own type for a single
call. See :ref:`reference_resources` for more customization options.

.. code-block:: python

    from maykin_api_clients.core import BaseSchemaStruct


    class Naam(BaseSchemaStruct, rename="camel"):
        kvk_nummer: str
        naam: str


    naam = client.Basisprofiel.retrieve.returning(Naam)(kvk_nummer="68750110")

Python reference
================

.. automodule:: maykin_api_clients.contrib.kvk
    :members:
    :undoc-members:

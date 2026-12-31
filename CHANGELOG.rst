=========
Changelog
=========

0.3.0 (2026-12-31)
==================

Feature release.

**New features**

* [#4] Added support for the ``Resultaat`` resource in the Zaken API (list, retrieve,
  create).
* [#35] Durations are now expressed as ``relativedelta`` in the ZGW APIs.
* Added convenience attributes for the UUID of related resources: ``Zaak.status_uuid``,
  ``Zaak.resultaat_uuid`` and ``Status.statustype__uuid``.

0.2.0 (2026-12-24)
==================

Feature release.

**New features**

* Query parameters now have stricter and safer (typing-wise) handling.
* [#4] Implement API clients for the ZGW Catalogi and Zaken APIs.
* [#24] Implemented generic error handling for request failures.

**Bugfixes**

* [#5] Deleted the ``ProductType.acties`` nested resource due to less-than-ideal API
  design causing msgspec decoding errors, while there are no known users of this
  functionality.
* Fixed the test service manager fixtures to prepare the service stacks *before* the
  VCR cassette recording is activated.
* [#43] Fixed support for type aliases as the output shape of an operation, in
  particular for tagged unions.

**Project maintenance**

* Extended documentation:

  - Documented the available clients (first pass).
  - Added documentation for error handling from client author and client user
    perspectives.
  - Added quickstart documentation.

0.1.1 (2026-12-08)
==================

Small bugfix release.

**Bugfixes**

* Use temporary exception for 404 responses to prevent msgspec-decoding crashes from
  leaking out of the library.

Open Product client
-------------------

Small bugfix release.

* Detect and support ``null`` for the product type actions mapping configuration instead
  of only ``msgspec.Raw``. Note that this ``Raw`` is a temporary workaround too.

0.1.0 (2026-12-07)
==================

Initial library boilerplate setup.

**Features**

* Implemented core library implementation, built on top of ``requests``, ``apie-pie``
  and ``msgspec``.
* Added initial documentation for API client developers.
* Added documentation for the design constraints/principles.
* Implemented a first version of the Open Product client, ported from
  ``open-product-client``.

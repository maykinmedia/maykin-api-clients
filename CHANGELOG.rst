=========
Changelog
=========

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

=========
Changelog
=========

Unreleased
==========

**Breaking changes**

* Operations declare their output type on the decorator,
  ``@operation(path, returns=ToDo)``, and the method returns only the HTTP response.
  Type checkers that don't infer the return type of unannotated functions (ty, mypy)
  now infer the result of operations too.
* Resources are read-only on client instances, so client subclasses can override them
  with a subtype. Override a resource in a client subclass instead of assigning it.

**New features**

* Generic resources give their type parameters a value with
  ``BaseResource.bind_type_params``, for API dialects. Operations use them in their
  output type, e.g. ``returns=Sequence[TD]``, or ``returns=TypeParam[TD]`` for a bare
  type parameter.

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

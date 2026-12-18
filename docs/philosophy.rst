.. _philosophy:

======================
API clients philosophy
======================

Before starting work on this ambitious API clients library To Rule Them All, the team
decided on design principles and constraints which have shaped how the core of this
library was built. The principles are listed below, with some additional context and
motivation in cases where it was not possible to meet them. The ordering of these
principles is arbitrary.

Support for multiple API vendor versions / dialects
===================================================

Status: current architecture should make this possible.

This principle covers to distinct cases that likely have a similar solution.

(External) APIs can be standalone with only a single implementation, or they may be
an implementation of an API standard by a particular vendor. Each of these create
real-world problems.

Standalone APIs appear simple, but over time the APIs gain new features or changes in
behaviour, which may also be bugfixes in the API. A client defined at some point in time
does not guarantee that it will be forever compatible with the evolutions of the server.

A similar challenge exists where multiple vendors implement a particular API standard -
deliberate or unknown deviates from the API standard *do* happen, and our API clients
must have mechanisms to deal with this. On top of that, the version evolution is an
additional complicating factor (luckily in this situation there usually *are* explicit
versions defined).

This requires that the core design of the API client offers flexibility to send data to
and convert response data from the external API. Part of this should be handled in the
library itself, part of it may need escape hatches that are leveraged at the project
level rather than the library.

API-version negotiation / explicit target version declaration
=============================================================

Status: not implemented, but should be possible to add as a new feature. Needs fleshing
out.

A bit related to the above, but this is more situated at the meta-level. The biggest
worry is API version drift - a project is developed, tested and configured against a
particular version of an API, but over time the external API changes its version and
this drift is not visible in "our" project.

It should be possible for API clients to:

* declare the support version (range)
* have a mechanism to detect the version of the external API
* perform a handshake/check to validate assumptions

This could take the form of a periodic (e.g. nightly) job that validates configuration,
but the API clients themselves must provide the primitives for this.

Via zgw-consumers (for integration in real projects) there is potential development to
pin a service to a particular version of an API client to make sure the version
negotiation isn't too much magic - but perhaps magic is what we want.

The scope is limited to HTTP-based (JSON) APIs and low-level operations on resources
====================================================================================

Status: core architecture facilitates this scope, but discipline is required to protect
the scope.

The client library architecture is defined from the prerequisites:

* there is an HTTP transport layer (currently: the ``ape-pie`` / ``requests`` libraries)
  that can be swapped out if necessary without **too much** pain.
* there is a mechanism to get the external API specification (OpenAPI specification,
  other forms of documentation)
* the API is (mostly) JSON based. Binary file downloads are in scope, XML-based APIs are
  out of scope.

Authentication is handled by the library. In practice this is realized through one of
two mechanisms:

1. The client instantiation takes additional auth-specific parameters, such as an API
   token.
2. The ape-pie / zgw-consumers layer handles the ``auth`` implementation details, which
   builds on top of ``requests`` primitives again.

The API client libraries primarily deal in :ref:`reference_data_types`, i.e. describing
the shape of response and payload types, query parameters, headers... It does this by
exposing API resources as nouns on the client, and exposing the API operations on those
resources as Python methods.

This explicitly puts convenience APIs out of scope. The API client classes should be the
client counterparts of OpenAPI specifications that describe the operations of APIs.

This results in the general pattern of ``Client.<resource>.<operation>``, where
``resource`` is a noun and ``operation`` is a verb.

First class error handling
==========================

Status: will be explored soon.

APIs return various kinds of errors, some expected, some unexpected, sometimes the error
responses also match what the API specification documents.

There must be at least a distinction between IO-errors (e.g. DNS, TLS, broken
networks...) and semantic errors (rate limited, validation errors, temporary
unavailability...)

Error handling must be aware of the particulars of an API - different APIs will have
different conventions, and be tolerant themselves as intermediate nodes (like proxies,
caches) may themselves return errors that have all kinds of unexpected shapes.

The error handling of this library must empower downstream projects to target specific
errors, as only the project can decide how an error should be handled.

Be the boundary for external data to internal application-domain conversion
===========================================================================

Status: realized through msgspec conversion.

The API client receives (JSON) data from the external system, and this data is
inherently untrusted and should be assumed to be broken. Only after converting the data
to the Python domain (using rich Python types) and validating the shape of the data in
the process can you rely on the response data. Furthermore, downstream systems MUST
continue processing on the conversion result and not get access to the raw, underlying
JSON data.

This principle helps developers in a couple of ways:

* failure is as close to the source of failure as possible, at the edge of the system,
  rather than deep in some call stack where someone relied on a false pinky promise that
  data is expected to be shaped a particular way
* msgspec is strict and will reveal possible bugs in external APIs *or* in our data
  definitions
* passing along converted data into rich Python types helps make it impossible to
  represent illegal states.

Client users (projects) operate 100% in the Python domain
=========================================================

Status: realized in the core architecture.

Ideally, client consumers don't need the external API documentation at all, because the
client and resource implementations prevent you from doing wrong things. Additionally,
you shouldn't need to manually do additional data conversions (e.g. parsing a string
into a date or datetime), but already have the rich python types.

Furthermore, what's exposed from the library should be "plain" Python, and knowledge of
Python without knowledge of (for example) msgspec should not be necesary.

Do not limit how the API is used in downstream projects
=======================================================

Status: being explored/tested if we meet this.

API clients are commonly used in three different "modes":

* as a proxy for a BFF, where the own backend wraps the API client mostly to add
  necesary credentials, possibly doing ad-hoc data fixes.
* as a manual "aggregation" BFF, where the data retrieved from the client is taken and
  reshaped into something better suited for the project's frontend.
* as a standalone client, e.g. a client that reads data or makes mutations in background
  tasks or is used to explore an API in interactive shells.

Apply HTTP best practices
=========================

Status: not yet explored.

Topics mentioned:

* back pressure
* caching

.. todo:: flesh this out more.

Composable primitives
=====================

Status: kept in mind during development, but more exploration necessary.

The API clients should be implemented in a way so that primitives can be composed for
more flexibility to adapt to particular APIs/servers. This could be labeled some form
of "middleware", e.g. to fix up data before feeding it into the main processing.

Currently in the core implementation this is somewhat realized by loose coupling of the
HTTP transport in the resources, and ability to swap out which output type is used,
while inheritance with targeted overrides is also an option. This will likely get
another iteration when the error handling is explored.

Inheritance is for reuse, not for substitution
==============================================

Status: realized in the core architecture. Some type checkers need a targeted ignore.

Projects customize a client by subclassing it and overriding the resources whose
output types don't fit, see :ref:`reference_resources`. The subclass inherits all the
other resources and operations, so the project only writes what's different.

The replacement output types are not limited to subclasses of the shipped structs. To
deal with misbehaving vendors, or to decode only the data a project needs, a
replacement may:

* add fields;
* narrow the type of a field, e.g. make it required;
* remove fields;
* widen the type of a field, e.g. accept a ``str`` where the API specification
  documents a ``UUID``.

Only adding fields keeps the replacement a subtype of the shipped struct (narrowing
does too, but only for frozen structs). Any other change means that code written
against the shipped client can break when it's given the customized client - the
customized client is **not** a drop-in substitute for the original, in the sense of the
Liskov substitution principle.

This is deliberate. The library cannot know what a project and the APIs it talks to
need, and the ability to narrow, remove and widen is the whole point of the swappable
output types. The subclass is a new client that happens to share most of its
implementation with the original. In practice:

* write project code against the customized client, not against the client shipped in
  the library;
* don't pass a customized client to code that expects the shipped client.

Type checkers that check overrides against inferred types (like ty) report the
overridden resource as an incompatible override. Pyright doesn't, because it only
checks overrides against declared types. Suppress the error on the override itself,
rather than for the whole project, so that the ignore marks the place where the
contract of the shipped client is broken on purpose:

.. code-block:: python

    class CustomClient(ToDoClient):
        ToDo = ToDoResource(todo=ToDoOverride)  # ty: ignore[incompatible-attribute-override]

Two alternatives were considered and rejected:

* **Configure output types at construction**, by making the client generic over its
  output types and passing them to its constructor. This passes type checkers without
  ignores, but needs a type variable and constructor parameter for every swappable
  output type, and replaces the declarative resources on the class with attributes set
  per instance.
* **Sibling classes** that share a base class which doesn't declare the swappable
  resources. This requires the library to decide upfront which resources can be
  swapped, while any resource should be overridable when a project needs it.

No leaky abstractions
=====================

Status: currently okay, needs discipline to maintain it.

API client users should only ever have to import from ``maykin_api_clients`` and not be
**forced** to import from underlying libraries. While the implementation currently leans
heavily on msgspec, it must be possible to switch to an alternative - should the need
arise - without downstream projects having to do a rewrite.

In practice this means that we own all of the public API:

* export base classes that can be inherited from.
* wrap external exceptions in our own exception classes.
* be agnostic in Python interfaces and their names.
* be flexible in what we accept/can work with, especially if the cost of adding support
  for plain Python stdlib functionality is low.

Doing the right thing should be the path of least resistance
============================================================

Status: time will tell.

If there are two ways to achieve something, and one of them is the recommend way but
takes a lot of effort from a developer, and the other is easily achieved but not ideal,
developers *will* pick the second way.

Core APIs should be designed in a way that achieve great developer experience, are
easily understood and easily explained. Anti-patterns should not only be discouraged,
but where possible enforced by the library and development tooling.

Escape hatches must exist for edge cases, but they should create sufficient friction to
prevent the excape hatch from becoming the norm.

Single monolithic package for all relevant clients
==================================================

Status: in progress.

Rather than developers having to discover whether an API client exists for a particular
API, we answer that question upfront: look at ``maykin-api-clients`` and check if the
client is included there. If not, add it.

Any API that's actively used in any of Maykin's projects can have their client
implementation added to the package. Versioning of the package and customization optoins
help prevent accidents for fast-moving package releases.

Existing standalone packages will be merged into this library and deprecated. Existing
clients implemented directly in project code will also flow back into this package and
be replaced.

Test data is created through the API
====================================

Status: realized in the test service stacks, see :ref:`testing`.

The tests run against real instances of the APIs, recorded as VCR cassettes. All the
data they need, both the shared baseline and the data of a single test, is created
through the API: preferably with the clients of this library, otherwise with plain
requests.

Never with Django fixtures, database dumps or other knowledge of the product's internals.
Those depend on the product's internal models and break whenever those change, while the
API is the contract that the clients are built against. Creating the data through the
clients exercises them as a bonus.

from __future__ import annotations

import copy
import logging
from collections.abc import Mapping
from types import MappingProxyType
from typing import Never, Self, final

from .client import BaseClient

logger = logging.getLogger(__name__)


class BaseResource[C: BaseClient]:
    """
    Base resource class wrapping the HTTP transport and msgspec conversion patterns.

    Every concrete resource should inherit from this class and specify the concrete
    client class that's expected:

    .. code-block::

        class MyResource(BaseResource[ExpectedClient]):
            def retrieve(self, ...) -> ...:
                ...
    """

    _name: str = ""
    _http_client: C | None = None
    _type_args: Mapping[str, object] = MappingProxyType({})

    def __set_name__(self, owner: type[C], name: str) -> None:
        self._name = name

    def __get__(self, client: C | None, owner: type[C]) -> Self:
        # class attribute access
        if client is None:
            return self

        # __set__ makes this a data descriptor, which takes precedence over the
        # instance __dict__, so look up the bound resource cached there ourselves
        if (cached := client.__dict__.get(self._name)) is not None:
            return cached

        # bind the client
        bound = copy.copy(self)
        bound._http_client = client
        # Cache on the instance, so later accesses return the same bound resource.
        client.__dict__[self._name] = bound

        return bound

    def __set__(self, client: C, value: Never) -> Never:
        """
        Refuse to replace the resource on a client instance.

        Resources are read-only, so that a client subclass can override a resource with
        one of a subtype, e.g. ``ToDo = TodoResource(todo=MyToDo)`` for an API dialect.
        Type checkers reject overriding a writable attribute with a narrower type.
        """
        raise AttributeError(
            f"Can't replace the resource {self._name!r} of a client instance - "
            "override it in a client subclass instead."
        )

    @final
    def bind_type_params(self, **type_args: object) -> None:
        """
        Give the type parameters of a generic resource their value, by name.

        Operations use them through
        :class:`~maykin_api_clients.core.operations.TypeParam` or in generic output
        shapes like ``Sequence[TD]``. Call it from ``__init__``:

        .. code-block:: python

            def __init__(self, todo: type[object] = ToDo) -> None:
                self.bind_type_params(TD=todo)
        """
        self._type_args = MappingProxyType(type_args)

    @final
    @property
    def type_args(self) -> Mapping[str, object]:
        """
        The values of the type parameters of the resource, by name.
        """
        return self._type_args

    @final
    @property
    def http_client(self) -> C:
        if self._http_client is None:
            raise RuntimeError(
                f"{type(self).__name__} is not bound to a client; access it through a "
                "client instance."
            )
        return self._http_client

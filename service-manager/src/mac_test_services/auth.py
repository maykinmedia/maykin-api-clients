"""
Authentication for the test services, as :mod:`requests` auth classes.

They plug into any :class:`requests.Session`, including ape-pie's ``APIClient``
(``request_kwargs={"auth": ...}``).
"""

from __future__ import annotations

import time

import jwt
from requests import PreparedRequest
from requests.auth import AuthBase


class TokenAuth(AuthBase):
    """
    ``Authorization: Token <token>``, for DRF token authentication.
    """

    def __init__(self, token: str) -> None:
        self.token = token

    def __call__(self, r: PreparedRequest) -> PreparedRequest:
        r.headers["Authorization"] = f"Token {self.token}"
        return r

    def __repr__(self) -> str:
        return f"Token {self.token}"


class ZGWAuth(AuthBase):
    """
    ``Authorization: Bearer <jwt>``, with the same claims as zgw-consumers' ``ZGWAuth``.

    A fresh JWT is generated for every request.
    """

    def __init__(
        self,
        client_id: str,
        secret: str,
        *,
        user_id: str = "maykin-api-clients-tests",
        user_representation: str = "maykin-api-clients tests",
    ) -> None:
        self.client_id = client_id
        self.secret = secret
        self.user_id = user_id
        self.user_representation = user_representation

    def __call__(self, r: PreparedRequest) -> PreparedRequest:
        r.headers["Authorization"] = f"Bearer {self.generate_jwt()}"
        return r

    def __repr__(self) -> str:
        return f"ZGW JWT, client ID {self.client_id!r}, secret {self.secret!r}"

    def generate_jwt(self, valid_for: int = 60 * 60) -> str:
        issued_at = int(time.time())
        return jwt.encode(
            {
                "iss": self.client_id,
                "iat": issued_at,
                "exp": issued_at + valid_for,
                "client_id": self.client_id,
                "user_id": self.user_id,
                "user_representation": self.user_representation,
            },
            self.secret,
            algorithm="HS256",
        )

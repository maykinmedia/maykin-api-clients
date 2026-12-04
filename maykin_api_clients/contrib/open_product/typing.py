from typing import Annotated, Literal

import msgspec

type ProductTypeAllowedStates = Literal[
    "initieel",
    "in_aanvraag",
    "gereed",
    "actief",
    "ingetrokken",
    "geweigerd",
    "verlopen",
]

type PostCode = Annotated[
    str,
    msgspec.Meta(max_length=7, pattern=r"^[1-9][0-9]{3}\s?[A-Za-z]{2}$"),
]

# Taken from the API spec
URN_PATTERN = (
    r"^urn:"
    r"[A-Za-z0-9](?:[A-Za-z0-9]|-){0,30}[A-Za-z0-9]:"
    r"(?:[A-Za-z0-9]|[-._~]|%[0-9A-Fa-f][0-9A-Fa-f]|[!$&'()*+,;=]|[:@])"
    r"(?:(?:[A-Za-z0-9]|[-._~]|%[0-9A-Fa-f][0-9A-Fa-f]|[!$&'()*+,;=]|[:@])|/)*"
    r"(?:\?\+(?:[A-Za-z0-9]|[-._~]|%[0-9A-Fa-f][0-9A-Fa-f]|[!$&'()*+,;=]|[:@])"
    r"(?:(?:[A-Za-z0-9]|[-._~]|%[0-9A-Fa-f][0-9A-Fa-f]|[!$&'()*+,;=]|[:@])|/|\?)*)?"
    r"(?:\?=(?:[A-Za-z0-9]|[-._~]|%[0-9A-Fa-f][0-9A-Fa-f]|[!$&'()*+,;=]|[:@])"
    r"(?:(?:[A-Za-z0-9]|[-._~]|%[0-9A-Fa-f][0-9A-Fa-f]|[!$&'()*+,;=]|[:@])|/|\?)*)?"
    r"(?:#(?:[A-Za-z0-9]|[-._~]|%[0-9A-Fa-f][0-9A-Fa-f]|[!$&'()*+,;=]|[:@])"
    r"(?:(?:[A-Za-z0-9]|[-._~]|%[0-9A-Fa-f][0-9A-Fa-f]|[!$&'()*+,;=]|[:@])|/|\?)*)?"
    r"$"
)

type URN = Annotated[str, msgspec.Meta(pattern=URN_PATTERN)]

type JSONPath = Annotated[str, msgspec.Meta(pattern=r"^\$\..+")]

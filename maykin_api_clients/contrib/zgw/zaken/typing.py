from typing import Annotated, Literal

import msgspec

type URLOrEmpty = Annotated[
    str, msgspec.Meta(pattern=r"^(https?://|$)", max_length=1000)
]
"""
A URL reference that is the empty string when it's not set, like ``URLOrEmpty`` of
the shared types, but with the 1000 character limit of the Zaken API.
"""

type BetrokkeneType = Literal[
    "natuurlijk_persoon",
    "niet_natuurlijk_persoon",
    "vestiging",
    "organisatorische_eenheid",
    "medewerker",
]

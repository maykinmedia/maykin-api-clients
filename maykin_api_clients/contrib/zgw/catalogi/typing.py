from typing import Literal

type ConceptStatus = Literal["alles", "concept", "definitief"]
"""
Filter on the publication status. The API returns only published (``definitief``)
objects by default.
"""

type IndicatieInternOfExtern = Literal["intern", "extern"]

type Richting = Literal["inkomend", "intern", "uitgaand"]

type AardRelatie = Literal["vervolg", "bijdrage", "onderwerp"]

type Afleidingswijze = Literal[
    "afgehandeld",
    "ander_datumkenmerk",
    "eigenschap",
    "gerelateerde_zaak",
    "hoofdzaak",
    "ingangsdatum_besluit",
    "termijn",
    "vervaldatum_besluit",
    "zaakobject",
]

from typing import Literal

type ConceptStatus = Literal["alles", "concept", "definitief"]
"""
Filter on the publication status. The API returns only published (``definitief``)
objects by default.
"""

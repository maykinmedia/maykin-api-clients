"""
Resources of the Basisprofiel API.

The API exposes the basisprofiel and its sub-resources (``/eigenaar``,
``/hoofdvestiging``, ``/vestigingen``) - each is modelled as its own resource, so the
client reads as ``client.<resource>.<operation>``.
"""

from maykin_api_clients.core import operation

from ..common import KvKResource, as_kvk_params
from .parameters import BasisprofielParams
from .structs import Basisprofiel, Eigenaar, Vestiging, VestigingList


class BasisprofielResource(KvKResource):
    @operation("v1/basisprofielen/{kvk_nummer}")
    def retrieve(
        self,
        _url_path: str,
        *,
        # DISCUSSION: parse, don't validate indeed - but *should* we expose
        # validators (e.g. for the 8 digit KvK-nummer) somewhere?
        kvk_nummer: str,  # 8 digits
        params: BasisprofielParams | None = None,
    ):
        return (
            self.http_client.get(_url_path, params=as_kvk_params(params)),
            Basisprofiel,
        )


class EigenaarResource(KvKResource):
    @operation("v1/basisprofielen/{kvk_nummer}/eigenaar")
    def retrieve(
        self,
        _url_path: str,
        *,
        kvk_nummer: str,  # 8 digits
        params: BasisprofielParams | None = None,
    ):
        return (
            self.http_client.get(_url_path, params=as_kvk_params(params)),
            Eigenaar,
        )


class HoofdvestigingResource(KvKResource):
    @operation("v1/basisprofielen/{kvk_nummer}/hoofdvestiging")
    def retrieve(
        self,
        _url_path: str,
        *,
        kvk_nummer: str,  # 8 digits
        params: BasisprofielParams | None = None,
    ):
        return (
            self.http_client.get(_url_path, params=as_kvk_params(params)),
            Vestiging,
        )


class VestigingenResource(KvKResource):
    # the only Basisprofiel endpoint without geoData query parameter
    @operation("v1/basisprofielen/{kvk_nummer}/vestigingen")
    def list(self, _url_path: str, *, kvk_nummer: str):  # 8 digits
        return self.http_client.get(_url_path), VestigingList

from urllib.parse import urlsplit
from uuid import UUID

from .typing import URL


def _extract_uuid_from_detail_resource_url(url: URL) -> UUID:
    """
    Parse the last URL segment as a UUID.

    Assumptions:

    * there are no query parameters or fragments
    * the URL points to a detail resource without trailing slash
    * the detail resource UUID is the last URL segment

    This is a bandaid for more advanced API route/operation introspection (see #36).
    """
    path = urlsplit(url).path
    return UUID(path.rstrip("/").rsplit("/", 1)[-1])

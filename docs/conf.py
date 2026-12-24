# Configuration file for the Sphinx documentation builder.
#
# This file only contains a selection of the most common options. For a full
# list see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

project = "maykin-api-clients"

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.todo",
    "sphinx.ext.intersphinx",
]

exclude_patterns = ["_build"]
html_theme = "sphinx_rtd_theme"
root_doc = "index"

todo_include_todos = True

intersphinx_mapping = {
    "python": (
        "https://docs.python.org/3/",
        None,
    ),
    "ape_pie": (
        "https://ape-pie.readthedocs.io/en/latest/",
        None,
    ),
    "msgspec": (
        "https://msgspec.dev/",
        None,
    ),
    "requests": (
        "https://requests.readthedocs.io/en/latest/",
        None,
    ),
    "zgw_consumers": (
        "https://zgw-consumers.readthedocs.io/en/latest/",
        None,
    ),
}

linkcheck_anchors_ignore_for_url = [
    # org, repo, git ref, file path
    r"^https://github\.com/[\w.-]+/[\w.-]+/blob/[^/]+/.*",
]

nitpick_ignore = [
    # PEP 695 type parameters (e.g. ``class ClientHTTPResponseError[T]``) end up in
    # signatures, but are not documented objects that can be cross-referenced
    ("py:class", "T"),
]

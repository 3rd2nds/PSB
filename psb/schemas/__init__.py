"""PSB schema definitions — SQL DDL and related helpers."""

import pathlib


_SCHEMAS_DIR: pathlib.Path = pathlib.Path(__file__).resolve().parent


def schemas_dir() -> pathlib.Path:
    """Return the absolute path to the psb/schemas/ directory."""
    return _SCHEMAS_DIR

"""Sphinx JSON parser module."""

from .extractor import SphinxJSONParser
from .models import (
    SphinxModule,
    SphinxClass,
    SphinxFunction,
    SphinxMethod,
    SphinxParameter,
    SphinxAttribute,
    APIData
)
from .api_parser import SphinxApiParser
from .api_models import (
    ApiItem,
    ApiPage,
    ApiBundle,
    Param,
    Returns,
    Raises
)

__all__ = [
    # Legacy models and parser
    "SphinxJSONParser",
    "SphinxModule",
    "SphinxClass",
    "SphinxFunction",
    "SphinxMethod",
    "SphinxParameter",
    "SphinxAttribute",
    "APIData",
    # New API models and parser (PyClass.tsx compatible)
    "SphinxApiParser",
    "ApiItem",
    "ApiPage",
    "ApiBundle",
    "Param",
    "Returns",
    "Raises"
]
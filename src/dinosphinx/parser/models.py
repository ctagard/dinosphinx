"""Pydantic models for Sphinx JSON data structures."""

from typing import List, Optional, Dict, Any, Union
from pydantic import BaseModel, Field


class SphinxParameter(BaseModel):
    """Represents a function/method parameter."""

    name: str
    type: Optional[str] = None
    description: Optional[str] = None
    default: Optional[str] = None
    optional: bool = False
    # NumPy-style extended info
    description_html: Optional[str] = None  # Rich HTML description from numpydoc


class SphinxReturn(BaseModel):
    """Represents a function/method return value."""

    type: Optional[str] = None
    description: Optional[str] = None
    description_html: Optional[str] = None  # Rich HTML description from numpydoc


class SphinxAttribute(BaseModel):
    """Represents a class attribute."""

    name: str
    type: Optional[str] = None
    description: Optional[str] = None
    value: Optional[str] = None
    inherited: bool = False
    description_html: Optional[str] = None  # Rich HTML description from numpydoc


class SphinxMethod(BaseModel):
    """Represents a class method."""

    name: str
    signature: Optional[str] = None
    parameters: List[SphinxParameter] = Field(default_factory=list)
    returns: Optional[SphinxReturn] = None
    docstring: Optional[str] = None
    summary: Optional[str] = None  # Brief summary for method tables
    is_static: bool = False
    is_classmethod: bool = False
    is_property: bool = False
    is_abstract: bool = False
    decorators: List[str] = Field(default_factory=list)
    source_file: Optional[str] = None
    source_line: Optional[int] = None
    inherited: bool = False


class SphinxFunction(BaseModel):
    """Represents a module-level function."""

    name: str
    qualified_name: str
    signature: Optional[str] = None
    parameters: List[SphinxParameter] = Field(default_factory=list)
    returns: Optional[SphinxReturn] = None
    docstring: Optional[str] = None
    decorators: List[str] = Field(default_factory=list)
    source_file: Optional[str] = None
    source_line: Optional[int] = None
    is_async: bool = False
    # NumPy-style sections
    notes: Optional[str] = None
    notes_html: Optional[str] = None
    examples: Optional[str] = None
    examples_html: Optional[str] = None
    see_also: Optional[str] = None
    see_also_html: Optional[str] = None


class SphinxClass(BaseModel):
    """Represents a Python class."""

    name: str
    qualified_name: str
    bases: List[str] = Field(default_factory=list)
    docstring: Optional[str] = None
    methods: List[SphinxMethod] = Field(default_factory=list)
    attributes: List[SphinxAttribute] = Field(default_factory=list)
    inner_classes: List["SphinxClass"] = Field(default_factory=list)
    is_exception: bool = False
    is_abstract: bool = False
    source_file: Optional[str] = None
    source_line: Optional[int] = None
    decorators: List[str] = Field(default_factory=list)
    metaclass: Optional[str] = None
    # NumPy-style sections
    notes: Optional[str] = None
    notes_html: Optional[str] = None
    examples: Optional[str] = None
    examples_html: Optional[str] = None
    see_also: Optional[str] = None
    see_also_html: Optional[str] = None


class SphinxModule(BaseModel):
    """Represents a Python module."""

    name: str
    qualified_name: str
    docstring: Optional[str] = None
    functions: List[SphinxFunction] = Field(default_factory=list)
    classes: List[SphinxClass] = Field(default_factory=list)
    attributes: List[SphinxAttribute] = Field(default_factory=list)
    submodules: List["SphinxModule"] = Field(default_factory=list)
    source_file: Optional[str] = None
    is_package: bool = False


class APIData(BaseModel):
    """Root container for all API documentation data."""

    modules: List[SphinxModule] = Field(default_factory=list)
    orphan_classes: List[SphinxClass] = Field(default_factory=list)
    orphan_functions: List[SphinxFunction] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    index: Dict[str, str] = Field(default_factory=dict)  # Maps names to qualified names
    cross_references: Dict[str, List[str]] = Field(default_factory=dict)


# Enable forward references
SphinxClass.model_rebuild()
SphinxModule.model_rebuild()

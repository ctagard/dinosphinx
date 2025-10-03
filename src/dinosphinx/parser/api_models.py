"""Models matching the PyClass.tsx TypeScript component interface."""

from typing import List, Optional, Literal
from pydantic import BaseModel, Field


class Param(BaseModel):
    """Parameter for a function, method, or class constructor."""

    name: str
    type: Optional[str] = None
    desc: Optional[str] = None
    text: Optional[str] = None


class Returns(BaseModel):
    """Return value information."""

    type: Optional[str] = None
    desc: Optional[str] = None
    text: Optional[str] = None


class Raises(BaseModel):
    """Exception information."""

    type: Optional[str] = None
    desc: Optional[str] = None
    text: Optional[str] = None


class ApiItem(BaseModel):
    """
    Represents a Python API item (class, function, method, property, etc.).

    This matches the TypeScript ApiItem interface in PyClass.tsx.
    """

    kind: Literal["class", "exception", "function", "method", "property", "attribute", "data"]
    qualname: str
    signature: Optional[str] = None
    parameters: Optional[List[Param]] = None
    docstring: Optional[str] = None
    returns: Optional[List[Returns]] = None
    raises: Optional[List[Raises]] = None
    members: Optional[List["ApiItem"]] = None

    class Config:
        # Enable JSON serialization with camelCase for TypeScript compatibility
        use_enum_values = True


class ApiPage(BaseModel):
    """
    Represents a single documentation page (typically one Python module/file).

    This matches the TypeScript ApiPage interface in PyClass.tsx.
    """

    title: str
    items: List[ApiItem] = Field(default_factory=list)


class ApiBundle(BaseModel):
    """
    Container for multiple API pages.

    This matches the TypeScript ApiBundle interface in PyClass.tsx.
    """

    pages: List[ApiPage] = Field(default_factory=list)

    def to_json_dict(self) -> dict:
        """Convert to a JSON-serializable dictionary."""
        return self.model_dump(exclude_none=True, mode="json")


# Enable forward references for recursive ApiItem.members
ApiItem.model_rebuild()

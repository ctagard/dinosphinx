"""Parser for Sphinx HTML output that generates PyClass.tsx-compatible JSON."""

import re
from typing import List, Optional, Tuple
from pathlib import Path
from bs4 import BeautifulSoup, Tag

from .api_models import ApiItem, ApiPage, ApiBundle, Param, Returns, Raises


class SphinxApiParser:
    """
    Parse Sphinx HTML output to extract API documentation.

    Generates JSON structure compatible with the PyClass.tsx React component.
    """

    def __init__(self, include_private: bool = False):
        """
        Initialize the parser.

        Args:
            include_private: Whether to include private members (starting with _)
        """
        self.include_private = include_private

    def parse_html_file(self, html_path: Path) -> ApiPage:
        """
        Parse a single Sphinx-generated HTML file.

        Args:
            html_path: Path to HTML file

        Returns:
            ApiPage containing all API items from the file
        """
        with open(html_path, "r", encoding="utf-8") as f:
            html_content = f.read()

        return self.parse_html_string(html_content, title=html_path.stem)

    def parse_html_string(self, html: str, title: str = "API") -> ApiPage:
        """
        Parse HTML content into an ApiPage.

        Args:
            html: HTML content
            title: Title for the page (usually module name)

        Returns:
            ApiPage with extracted API items
        """
        soup = BeautifulSoup(html, "html.parser")
        items: List[ApiItem] = []

        # Find all top-level API definitions (dl elements with py class/function/etc)
        for dl in soup.find_all("dl", class_=re.compile(r"\bpy\b")):
            # Check if this is a top-level definition (not nested inside another dl.py)
            if not dl.find_parent("dl", class_=re.compile(r"\bpy\b")):
                item = self._parse_dl_element(dl)
                if item:
                    items.append(item)

        return ApiPage(title=title, items=items)

    def parse_directory(self, html_dir: Path, pattern: str = "*.html") -> ApiBundle:
        """
        Parse all HTML files in a directory.

        Args:
            html_dir: Directory containing Sphinx HTML output
            pattern: Glob pattern for HTML files

        Returns:
            ApiBundle containing all pages
        """
        bundle = ApiBundle()

        for html_file in sorted(html_dir.glob(pattern)):
            # Skip index files and other special pages
            if html_file.stem in ["index", "genindex", "search", "py-modindex"]:
                continue

            page = self.parse_html_file(html_file)
            if page.items:  # Only include pages with content
                bundle.pages.append(page)

        return bundle

    def _parse_dl_element(self, dl: Tag) -> Optional[ApiItem]:
        """
        Parse a <dl> element representing a class, function, method, etc.

        Args:
            dl: BeautifulSoup Tag for the dl element

        Returns:
            ApiItem or None if parsing fails
        """
        classes = dl.get("class", [])

        # Determine the kind
        kind = None
        for cls in classes:
            if cls in ["class", "exception", "function", "method", "property", "attribute", "data"]:
                kind = cls
                break

        if not kind:
            return None

        # Find the dt (definition term) with the signature
        dt = dl.find("dt", recursive=False)
        if not dt:
            return None

        # Extract qualified name from id
        qualname = dt.get("id", "")
        if not qualname:
            return None

        # Check if private and should be excluded
        simple_name = qualname.split(".")[-1]
        if not self.include_private and simple_name.startswith("_") and simple_name != "__init__":
            return None

        # Extract signature
        signature = self._extract_signature(dt)

        # Extract parameter types from signature
        sig_param_types = self._extract_types_from_signature(dt)

        # Find the dd (definition description) with docstring and details
        dd = dl.find("dd", recursive=False)
        if not dd:
            # Some items might not have a description
            return ApiItem(kind=kind, qualname=qualname, signature=signature)

        # Extract docstring (first paragraph)
        docstring = self._extract_docstring(dd)

        # Extract parameters, returns, raises (pass signature types to merge)
        parameters = self._extract_parameters(dd, sig_param_types)
        returns = self._extract_returns(dd)
        raises = self._extract_raises(dd)

        # Extract members (for classes and exceptions)
        members = None
        if kind in ["class", "exception"]:
            members = self._extract_members(dd)

        return ApiItem(
            kind=kind,
            qualname=qualname,
            signature=signature,
            parameters=parameters if parameters else None,
            docstring=docstring,
            returns=returns if returns else None,
            raises=raises if raises else None,
            members=members if members else None,
        )

    def _extract_types_from_signature(self, dt: Tag) -> dict[str, str]:
        """
        Extract parameter types from the signature in a dt element.

        Args:
            dt: The dt tag containing the signature

        Returns:
            Dictionary mapping parameter names to their types
        """
        param_types = {}

        # Find all sig-param elements
        for sig_param in dt.find_all("em", class_="sig-param"):
            # Extract parameter name
            name_span = sig_param.find("span", class_="n")
            if name_span:
                param_name = name_span.get_text(strip=True)

                # Extract type annotation (comes after the colon)
                # Look for the type which is in a span after the colon
                type_spans = sig_param.find_all("span", class_="n")
                if len(type_spans) > 1:
                    # First is parameter name, rest might be type
                    # Get all text after the parameter name
                    full_text = sig_param.get_text(strip=True)
                    if ":" in full_text:
                        parts = full_text.split(":", 1)
                        if len(parts) > 1:
                            # Remove default value if present
                            type_str = parts[1].split("=")[0].strip()
                            param_types[param_name] = type_str

        return param_types

    def _extract_signature(self, dt: Tag) -> Optional[str]:
        """
        Extract the signature from a dt element.

        Args:
            dt: The dt tag containing the signature

        Returns:
            Signature string or None
        """
        # Try to find sig element
        sig = dt.find("em", class_="sig")
        if sig:
            return sig.get_text(strip=True)

        # Try to construct from sig-name and sig-paren
        sig_name = dt.find("span", class_="sig-name")
        if sig_name:
            name = sig_name.get_text(strip=True)

            # Find parameters in signature
            sig_paren = dt.find("span", class_="sig-paren")
            if sig_paren:
                # Get all parameter text
                params_span = dt.find("em", class_="sig-param")
                if params_span:
                    # Collect all sig-param elements
                    all_params = dt.find_all("em", class_="sig-param")
                    param_strs = [p.get_text(strip=True) for p in all_params]
                    params = ", ".join(param_strs)
                    return f"{name}({params})"
                else:
                    return f"{name}()"

            return name

        # Fallback: get text from entire dt, cleaned up
        text = dt.get_text(separator=" ", strip=True)
        # Remove the permalink symbol if present
        text = text.replace("¶", "").strip()
        return text if text else None

    def _extract_docstring(self, dd: Tag) -> Optional[str]:
        """
        Extract the main docstring from a dd element.

        Args:
            dd: The dd tag containing documentation

        Returns:
            Docstring text or None
        """
        # Look for the first paragraph that's not inside a special section
        for p in dd.find_all("p", recursive=False):
            text = p.get_text(strip=True)
            if text:
                return text

        return None

    def _extract_parameters(self, dd: Tag, sig_param_types: dict[str, str] = None) -> List[Param]:
        """
        Extract parameters from a numpydoc Parameters section.

        Args:
            dd: The dd tag containing documentation
            sig_param_types: Dictionary mapping parameter names to types from signature

        Returns:
            List of Param objects
        """
        if sig_param_types is None:
            sig_param_types = {}

        parameters = []

        # First try: Look for field-list structure (used in numpydoc-style methods)
        field_list = dd.find("dl", class_="field-list")
        if field_list:
            # Find the Parameters dt/dd pair
            for dt_field in field_list.find_all("dt", recursive=False):
                if "parameter" in dt_field.get_text(strip=True).lower():
                    # Get the corresponding dd
                    dd_field = dt_field.find_next_sibling("dd")
                    if dd_field:
                        # Now find the nested dl with actual parameters
                        param_dl = dd_field.find("dl", recursive=False)
                        if param_dl:
                            for dt, dd_param in zip(
                                param_dl.find_all("dt", recursive=False),
                                param_dl.find_all("dd", recursive=False),
                            ):
                                param = self._parse_parameter(dt, dd_param)
                                if param:
                                    parameters.append(param)
                        break

        # Second try: Look for Google-style Args section (dl.simple)
        if not parameters:
            parameters = self._extract_google_style_section(
                dd, "Args", is_param=True, sig_param_types=sig_param_types
            )

        # Third try: Look for rubric-style (used in class docstrings)
        if not parameters:
            param_section = self._find_section(dd, "Parameters")
            if param_section:
                dl = param_section.find_next_sibling("dl")
                if dl:
                    for dt, dd_param in zip(
                        dl.find_all("dt", recursive=False), dl.find_all("dd", recursive=False)
                    ):
                        param = self._parse_parameter(dt, dd_param)
                        if param:
                            parameters.append(param)

        return parameters

    def _parse_parameter(self, dt: Tag, dd: Tag) -> Optional[Param]:
        """
        Parse a single parameter from dt and dd tags.

        Args:
            dt: Parameter name/type tag
            dd: Parameter description tag

        Returns:
            Param object or None
        """
        # Extract name
        strong = dt.find("strong")
        if not strong:
            # Try to get text directly from dt
            name = dt.get_text(strip=True)
            if not name:
                return None
        else:
            name = strong.get_text(strip=True)

        # Extract type from classifier span
        param_type = None
        classifier = dt.find("span", class_="classifier")
        if classifier:
            param_type = classifier.get_text(strip=True)

        # Extract description
        desc = dd.get_text(strip=True) if dd else None

        return Param(name=name, type=param_type, desc=desc)

    def _extract_returns(self, dd: Tag) -> List[Returns]:
        """
        Extract return information from Returns section.

        Args:
            dd: The dd tag containing documentation

        Returns:
            List of Returns objects
        """
        returns_list = []

        # First try: Look for field-list structure (used in numpydoc methods)
        field_list = dd.find("dl", class_="field-list")
        if field_list:
            # Find the Returns dt/dd pair
            for dt_field in field_list.find_all("dt", recursive=False):
                if "return" in dt_field.get_text(strip=True).lower():
                    # Get the corresponding dd
                    dd_field = dt_field.find_next_sibling("dd")
                    if dd_field:
                        # Now find the nested dl with actual return info
                        ret_dl = dd_field.find("dl", recursive=False)
                        if ret_dl:
                            for dt, dd_ret in zip(
                                ret_dl.find_all("dt", recursive=False),
                                ret_dl.find_all("dd", recursive=False),
                            ):
                                ret_type = dt.get_text(strip=True)
                                desc = dd_ret.get_text(strip=True) if dd_ret else None
                                returns_list.append(Returns(type=ret_type, desc=desc))
                        break

        # Second try: Look for Google-style Returns section (dl.simple)
        if not returns_list:
            returns_list = self._extract_google_style_section(dd, "Returns", is_param=False)

        # Third try: Look for rubric-style (used in class docstrings)
        if not returns_list:
            returns_section = self._find_section(dd, "Returns")
            if returns_section:
                dl = returns_section.find_next_sibling("dl")
                if dl:
                    for dt, dd_ret in zip(
                        dl.find_all("dt", recursive=False), dl.find_all("dd", recursive=False)
                    ):
                        ret_type = dt.get_text(strip=True)
                        desc = dd_ret.get_text(strip=True) if dd_ret else None
                        returns_list.append(Returns(type=ret_type, desc=desc))
                else:
                    next_p = returns_section.find_next_sibling("p")
                    if next_p:
                        text = next_p.get_text(strip=True)
                        returns_list.append(Returns(text=text))

        return returns_list

    def _extract_raises(self, dd: Tag) -> List[Raises]:
        """
        Extract exception information from Raises section.

        Args:
            dd: The dd tag containing documentation

        Returns:
            List of Raises objects
        """
        raises_list = []

        # First try: Look for field-list structure (used in numpydoc methods)
        field_list = dd.find("dl", class_="field-list")
        if field_list:
            # Find the Raises dt/dd pair
            for dt_field in field_list.find_all("dt", recursive=False):
                if "raise" in dt_field.get_text(strip=True).lower():
                    # Get the corresponding dd
                    dd_field = dt_field.find_next_sibling("dd")
                    if dd_field:
                        # Now find the nested dl with actual exception info
                        exc_dl = dd_field.find("dl", recursive=False)
                        if exc_dl:
                            for dt, dd_exc in zip(
                                exc_dl.find_all("dt", recursive=False),
                                exc_dl.find_all("dd", recursive=False),
                            ):
                                exc_type = dt.get_text(strip=True)
                                desc = dd_exc.get_text(strip=True) if dd_exc else None
                                raises_list.append(Raises(type=exc_type, desc=desc))
                        break

        # Second try: Look for Google-style Raises section (dl.simple)
        if not raises_list:
            raises_list = self._extract_google_style_section(dd, "Raises", is_param=False)

        # Third try: Look for rubric-style (used in class docstrings)
        if not raises_list:
            raises_section = self._find_section(dd, "Raises")
            if raises_section:
                dl = raises_section.find_next_sibling("dl")
                if dl:
                    for dt, dd_exc in zip(
                        dl.find_all("dt", recursive=False), dl.find_all("dd", recursive=False)
                    ):
                        exc_type = dt.get_text(strip=True)
                        desc = dd_exc.get_text(strip=True) if dd_exc else None
                        raises_list.append(Raises(type=exc_type, desc=desc))

        return raises_list

    def _extract_google_style_section(
        self, dd: Tag, section_name: str, is_param: bool, sig_param_types: dict[str, str] = None
    ):
        """
        Extract information from Google-style docstring sections (Args, Returns, Raises).

        These are rendered by Sphinx as <dl class="simple"> with direct <dt>Section:</dt> entries.
        Class-level sections may use plain <dl> without class="simple".

        Args:
            dd: The dd tag containing documentation
            section_name: Name of section to extract (Args, Returns, Raises)
            is_param: True if extracting parameters (returns Param objects), False for Returns/Raises
            sig_param_types: Dictionary mapping parameter names to types from signature

        Returns:
            List of Param, Returns, or Raises objects
        """
        if sig_param_types is None:
            sig_param_types = {}

        results = []

        # Look for <dl class="simple"> OR plain <dl> at the immediate level only
        # We use recursive=False to avoid grabbing sections from nested methods
        for dl_elem in dd.find_all("dl", recursive=False):
            # Check if this dl contains our section
            for dt in dl_elem.find_all("dt", recursive=False):
                dt_text = dt.get_text(strip=True)
                if dt_text.lower().startswith(section_name.lower()):
                    # Found the section, get the corresponding dd
                    dd_section = dt.find_next_sibling("dd")
                    if dd_section:
                        if is_param:
                            # For parameters, each <p> or line might be a separate parameter
                            # Get all paragraphs in the dd
                            paragraphs = dd_section.find_all("p", recursive=False)
                            if paragraphs:
                                for p in paragraphs:
                                    text = p.get_text(strip=True)
                                    # Split by newlines in case multiple parameters are in one paragraph
                                    for line in text.split("\n"):
                                        line = line.strip()
                                        if ":" in line:
                                            parts = line.split(":", 1)
                                            name = parts[0].strip()
                                            desc = parts[1].strip() if len(parts) > 1 else None
                                            # Get type from signature if available
                                            param_type = sig_param_types.get(name)
                                            results.append(
                                                Param(name=name, type=param_type, desc=desc)
                                            )
                            else:
                                # Fallback: split by newlines
                                text = dd_section.get_text(strip=True)
                                for line in text.split("\n"):
                                    line = line.strip()
                                    if ":" in line:
                                        parts = line.split(":", 1)
                                        name = parts[0].strip()
                                        desc = parts[1].strip() if len(parts) > 1 else None
                                        # Get type from signature if available
                                        param_type = sig_param_types.get(name)
                                        results.append(Param(name=name, type=param_type, desc=desc))
                        else:
                            # For Returns/Raises: just the description text
                            text = dd_section.get_text(strip=True)
                            if section_name == "Returns":
                                results.append(Returns(text=text))
                            elif section_name == "Raises":
                                # Check if it starts with an exception type
                                if ":" in text:
                                    parts = text.split(":", 1)
                                    exc_type = parts[0].strip()
                                    desc = parts[1].strip() if len(parts) > 1 else None
                                    results.append(Raises(type=exc_type, desc=desc))
                                else:
                                    results.append(Raises(text=text))
                    break

            if results:
                break

        return results

    def _extract_members(self, dd: Tag) -> List[ApiItem]:
        """
        Extract class members (methods, properties, attributes).

        Args:
            dd: The dd tag containing class documentation

        Returns:
            List of ApiItem objects representing members
        """
        members = []

        # Find all nested dl elements with py class
        for nested_dl in dd.find_all("dl", class_=re.compile(r"\bpy\b"), recursive=True):
            # Make sure this is a direct member (not a member of a nested class)
            parent_dl = nested_dl.find_parent("dl", class_=re.compile(r"\bpy\b"))
            if (
                parent_dl
                and parent_dl.get("class")
                and any(c in parent_dl.get("class", []) for c in ["class", "exception"])
            ):
                # This is a direct member of our class
                member = self._parse_dl_element(nested_dl)
                if member:
                    members.append(member)

        return members

    def _find_section(self, dd: Tag, section_name: str) -> Optional[Tag]:
        """
        Find a numpydoc section by name.

        Args:
            dd: The dd tag to search in
            section_name: Name of the section (e.g., "Parameters", "Returns", "Raises")

        Returns:
            Tag for the section header or None
        """
        # Look for rubric with section name
        for rubric in dd.find_all(["p", "div", "dt"], class_="rubric"):
            if section_name.lower() in rubric.get_text(strip=True).lower():
                return rubric

        # Also check for regular headings
        for heading in dd.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
            if section_name.lower() in heading.get_text(strip=True).lower():
                return heading

        return None

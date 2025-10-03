"""HTML parsing utilities for numpydoc-formatted Sphinx output."""

from typing import List, Optional, Dict, Any
from bs4 import BeautifulSoup, Tag, NavigableString
from .models import SphinxParameter, SphinxAttribute, SphinxMethod


class NumpyDocParser:
    """Parse numpydoc-formatted HTML sections from Sphinx JSON output."""

    @staticmethod
    def extract_parameters(html: str) -> List[SphinxParameter]:
        """
        Extract parameters from numpydoc Parameters section.

        Parameters are in <dl> tags with <dt> for name/type and <dd> for description.

        Args:
            html: HTML content containing parameter definitions

        Returns:
            List of SphinxParameter objects
        """
        soup = BeautifulSoup(html, "html.parser")
        parameters = []

        # Find all definition lists
        for dl in soup.find_all("dl", class_="field-list"):
            for dt, dd in zip(dl.find_all("dt"), dl.find_all("dd")):
                param = NumpyDocParser._parse_parameter_item(dt, dd)
                if param:
                    parameters.append(param)

        # Also check for simple definition lists without field-list class
        for dl in soup.find_all("dl"):
            if "field-list" not in dl.get("class", []):
                for dt, dd in zip(dl.find_all("dt"), dl.find_all("dd")):
                    param = NumpyDocParser._parse_parameter_item(dt, dd)
                    if param:
                        parameters.append(param)

        return parameters

    @staticmethod
    def _parse_parameter_item(dt: Tag, dd: Tag) -> Optional[SphinxParameter]:
        """Parse a single parameter from <dt> and <dd> tags."""
        # Extract name from <dt>
        strong = dt.find("strong")
        if not strong:
            return None

        name = strong.get_text(strip=True)

        # Extract type from <span class="classifier">
        param_type = None
        classifier = dt.find("span", class_="classifier")
        if classifier:
            param_type = classifier.get_text(strip=True)

        # Extract description from <dd>
        description = dd.get_text(strip=True) if dd else None
        description_html = str(dd) if dd else None

        # Check if optional
        optional = "optional" in param_type.lower() if param_type else False

        # Extract default if present
        default = None
        if description and "default" in description.lower():
            # Try to extract default value from description
            import re

            match = re.search(r"default[:\s=]+([^\s,\.]+)", description, re.IGNORECASE)
            if match:
                default = match.group(1)

        return SphinxParameter(
            name=name,
            type=param_type,
            description=description,
            description_html=description_html,
            default=default,
            optional=optional,
        )

    @staticmethod
    def extract_attributes(html: str) -> List[SphinxAttribute]:
        """
        Extract attributes from numpydoc Attributes section.

        Attributes are typically in HTML tables with name, type, and description.

        Args:
            html: HTML content containing attributes table

        Returns:
            List of SphinxAttribute objects
        """
        soup = BeautifulSoup(html, "html.parser")
        attributes = []

        # Find tables (numpydoc renders attributes as tables)
        for table in soup.find_all("table", class_="docutils"):
            for row in table.find_all("tr"):
                cells = row.find_all("td")
                if len(cells) >= 2:
                    # First cell usually has name (often in <strong>)
                    name_cell = cells[0]
                    strong = name_cell.find("strong")
                    if strong:
                        name = strong.get_text(strip=True)
                    else:
                        name = name_cell.get_text(strip=True)

                    # Second cell has type and description
                    desc_cell = cells[1]
                    desc_text = desc_cell.get_text(strip=True)
                    desc_html = str(desc_cell)

                    # Try to extract type (usually in parentheses at start)
                    attr_type = None
                    import re

                    type_match = re.match(r"\(([^)]+)\)\s*(.+)", desc_text)
                    if type_match:
                        attr_type = type_match.group(1)
                        desc_text = type_match.group(2)

                    attributes.append(
                        SphinxAttribute(
                            name=name,
                            type=attr_type,
                            description=desc_text,
                            description_html=desc_html,
                        )
                    )

        return attributes

    @staticmethod
    def extract_method_summaries(html: str) -> Dict[str, str]:
        """
        Extract method summaries from numpydoc autosummary table.

        Args:
            html: HTML content containing method summary table

        Returns:
            Dictionary mapping method names to their summaries
        """
        soup = BeautifulSoup(html, "html.parser")
        summaries = {}

        # Find autosummary tables
        for table in soup.find_all("table", class_="autosummary"):
            for row in table.find_all("tr"):
                cells = row.find_all("td")
                if len(cells) >= 2:
                    # First cell has method name (with link)
                    method_cell = cells[0]
                    link = method_cell.find("a")
                    if link:
                        # Extract method name from link or text
                        method_name = link.get_text(strip=True)
                        # Remove module prefix if present
                        if "." in method_name:
                            method_name = method_name.split(".")[-1]
                        # Remove parentheses and parameters
                        if "(" in method_name:
                            method_name = method_name[: method_name.index("(")]

                        # Second cell has summary
                        summary = cells[1].get_text(strip=True)
                        summaries[method_name] = summary

        return summaries

    @staticmethod
    def extract_section(html: str, section_name: str) -> Optional[tuple[str, str]]:
        """
        Extract a specific numpydoc section (Notes, Examples, See Also).

        Args:
            html: HTML content to search
            section_name: Name of the section (e.g., "Notes", "Examples", "See Also")

        Returns:
            Tuple of (plain_text, html) if section found, None otherwise
        """
        soup = BeautifulSoup(html, "html.parser")

        # Look for rubric with matching text
        for rubric in soup.find_all(["p", "div"], class_="rubric"):
            if section_name.lower() in rubric.get_text(strip=True).lower():
                # Get the next sibling elements until we hit another rubric
                content_parts = []
                current = rubric.find_next_sibling()

                while current and not (
                    current.name in ["p", "div"] and "rubric" in current.get("class", [])
                ):
                    content_parts.append(str(current))
                    current = current.find_next_sibling()

                if content_parts:
                    html_content = "".join(content_parts)
                    text_content = BeautifulSoup(html_content, "html.parser").get_text(strip=True)
                    return text_content, html_content

        return None

    @staticmethod
    def html_to_markdown(html: str) -> str:
        """
        Convert simple HTML to Markdown for Docusaurus.

        Args:
            html: HTML content to convert

        Returns:
            Markdown string
        """
        soup = BeautifulSoup(html, "html.parser")

        # Simple conversions
        # <code> -> `code`
        for code in soup.find_all("code"):
            code.replace_with(f"`{code.get_text()}`")

        # <strong> -> **text**
        for strong in soup.find_all("strong"):
            strong.replace_with(f"**{strong.get_text()}**")

        # <em> -> *text*
        for em in soup.find_all("em"):
            em.replace_with(f"*{em.get_text()}*")

        # <a> -> [text](url)
        for a in soup.find_all("a"):
            href = a.get("href", "")
            text = a.get_text()
            a.replace_with(f"[{text}]({href})")

        return soup.get_text()

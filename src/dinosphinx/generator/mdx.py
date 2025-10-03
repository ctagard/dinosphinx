"""Generate MDX files for Docusaurus."""

import json
from pathlib import Path
from typing import Dict, Any, Optional

from jinja2 import Environment, Template

from ..transformer.docusaurus import DocusaurusData, DocusaurusPage


class MDXGenerator:
    """Generator for MDX documentation files."""

    # MDX template for API documentation pages
    MDX_TEMPLATE = """---
id: {{ page.id }}
title: {{ page.title }}
{%- if page.sidebar_label %}
sidebar_label: {{ page.sidebar_label }}
{%- endif %}
{%- if page.sidebar_position %}
sidebar_position: {{ page.sidebar_position }}
{%- endif %}
{%- if page.custom_edit_url %}
custom_edit_url: {{ page.custom_edit_url }}
{%- endif %}
{%- if page.tags %}
tags:
{%- for tag in page.tags %}
  - {{ tag }}
{%- endfor %}
{%- endif %}
{%- for key, value in page.metadata.items() %}
{{ key }}: {{ value }}
{%- endfor %}
---

{{ page.content }}
"""

    def __init__(self, output_dir: Path, config: Optional[Dict[str, Any]] = None):
        """Initialize the generator.

        Args:
            output_dir: Directory to write MDX files to
            config: Optional configuration dictionary
        """
        self.output_dir = Path(output_dir)
        self.config = config or {}
        self.jinja_env = Environment()
        self.template = self.jinja_env.from_string(self.MDX_TEMPLATE)

    def generate(self, doc_data: DocusaurusData):
        """Generate MDX files from Docusaurus data.

        Args:
            doc_data: Docusaurus documentation data
        """
        # Create output directory
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Generate pages
        for page in doc_data.pages:
            self._generate_page(page)

        # Generate sidebar configuration
        self._generate_sidebar(doc_data.sidebar)

        # Generate category metadata files
        self._generate_category_metadata(doc_data.category_metadata)

        # Generate plugin configuration if needed
        self._generate_plugin_config()

    def _generate_page(self, page: DocusaurusPage):
        """Generate a single MDX page.

        Args:
            page: Page to generate
        """
        # Determine file path based on slug
        file_path = self._get_file_path(page)

        # Ensure parent directory exists
        file_path.parent.mkdir(parents=True, exist_ok=True)

        # Render MDX content
        mdx_content = self.template.render(page=page)

        # Write to file
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(mdx_content)

    def _get_file_path(self, page: DocusaurusPage) -> Path:
        """Get the file path for a page.

        Args:
            page: Page to get path for

        Returns:
            Path object for the MDX file
        """
        # Convert slug to file path
        if page.slug:
            # Remove leading /api/ if present
            slug = page.slug.lstrip("/").replace("api/", "", 1)
            parts = slug.split("/")

            # Use .mdx extension
            if parts[-1] != "index":
                parts[-1] = f"{parts[-1]}.mdx"
            else:
                parts[-1] = "index.mdx"

            return self.output_dir / Path(*parts)
        else:
            # Fallback to ID-based naming
            return self.output_dir / f"{page.id}.mdx"

    def _generate_sidebar(self, sidebar: Dict[str, Any]):
        """Generate sidebar configuration file.

        Args:
            sidebar: Sidebar configuration
        """
        sidebar_path = self.output_dir / "sidebar.json"

        with open(sidebar_path, "w", encoding="utf-8") as f:
            json.dump(sidebar, f, indent=2)

    def _generate_category_metadata(self, category_metadata: Dict[str, Dict[str, Any]]):
        """Generate category metadata files.

        Args:
            category_metadata: Category metadata to generate
        """
        for category_path, metadata in category_metadata.items():
            category_dir = self.output_dir / category_path
            category_dir.mkdir(parents=True, exist_ok=True)

            # Create _category_.json file
            category_file = category_dir / "_category_.json"
            with open(category_file, "w", encoding="utf-8") as f:
                json.dump(metadata, f, indent=2)

    def _generate_plugin_config(self):
        """Generate plugin configuration for Docusaurus."""
        # Create a configuration file for the Docusaurus plugin
        plugin_config = {
            "api_path": str(self.output_dir),
            "theme": self.config.get("theme", {}),
            "features": {
                "search": True,
                "copy_code": True,
                "dark_mode": True,
                "expandable_sections": True,
            },
        }

        config_path = self.output_dir / "dinosphinx.config.json"
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(plugin_config, f, indent=2)

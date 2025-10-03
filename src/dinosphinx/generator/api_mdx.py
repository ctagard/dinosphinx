"""Generate MDX files compatible with PyClass.tsx component."""

from pathlib import Path
from typing import Set

from ..parser.api_models import ApiBundle


class ApiMdxGenerator:
    """
    Generate MDX files from ApiBundle data.

    Creates Docusaurus MDX files that import JSON data and render with PyClass.tsx.
    Automatically mirrors the Python package structure.
    """

    def __init__(
        self,
        output_dir: Path,
        json_import_path: str = "@site/static/api-data/api.json",
        api_subdir: str = "api"
    ):
        """
        Initialize the generator.

        Args:
            output_dir: Directory to write MDX files to
            json_import_path: Import path for the JSON file in MDX
            api_subdir: Subdirectory name for API docs (default: "api")
        """
        self.output_dir = Path(output_dir)
        self.json_import_path = json_import_path
        self.api_subdir = api_subdir

    def generate(self, bundle: ApiBundle, root_package: str | None = None):
        """
        Generate MDX files for all pages in the bundle.

        Args:
            bundle: ApiBundle containing all pages
            root_package: Root package name to strip from paths (auto-detected if None)
        """
        if not bundle.pages:
            return

        # Auto-detect root package if not provided
        if root_package is None:
            root_package = self._detect_root_package(bundle)

        # Determine which pages are packages vs modules
        package_titles = self._identify_packages(bundle)

        # Generate MDX file for each page
        for page in bundle.pages:
            mdx_path = self._get_mdx_path(page.title, root_package, package_titles)
            self._write_mdx_file(mdx_path, page.title)

    def _detect_root_package(self, bundle: ApiBundle) -> str:
        """
        Detect the root package name from page titles.

        Args:
            bundle: ApiBundle to analyze

        Returns:
            Root package name
        """
        if not bundle.pages:
            return ""

        # Find the shortest title (likely the root package)
        shortest = min(bundle.pages, key=lambda p: len(p.title.split('.')))
        return shortest.title.split('.')[0]

    def _identify_packages(self, bundle: ApiBundle) -> Set[str]:
        """
        Identify which pages represent packages (vs modules).

        A page is a package if other pages have it as a prefix.

        Args:
            bundle: ApiBundle to analyze

        Returns:
            Set of page titles that are packages
        """
        titles = [page.title for page in bundle.pages]
        packages = set()

        for title in titles:
            # Check if any other title has this as a prefix
            for other_title in titles:
                if other_title != title and other_title.startswith(title + '.'):
                    packages.add(title)
                    break

        return packages

    def _get_mdx_path(
        self,
        page_title: str,
        root_package: str,
        package_titles: Set[str]
    ) -> Path:
        """
        Convert a page title to an MDX file path.

        Args:
            page_title: Page title (e.g., "sample_library.core.pipeline")
            root_package: Root package to strip (e.g., "sample_library")
            package_titles: Set of titles that are packages

        Returns:
            Path to MDX file relative to output directory
        """
        # Remove root package prefix
        if page_title == root_package:
            # Root package itself
            return self.output_dir / self.api_subdir / "index.mdx"

        # Strip root package and leading dot
        relative_path = page_title[len(root_package) + 1:]

        # Split into parts
        parts = relative_path.split('.')

        # Determine filename
        if page_title in package_titles:
            # This is a package - use index.mdx
            filename = "index.mdx"
        else:
            # This is a module - use the last part as filename
            filename = f"{parts[-1]}.mdx"
            parts = parts[:-1]  # Remove last part from directory path

        # Build path
        path = self.output_dir / self.api_subdir
        for part in parts:
            path = path / part

        return path / filename

    def _write_mdx_file(self, mdx_path: Path, page_title: str):
        """
        Write an MDX file for a page.

        Args:
            mdx_path: Path to write MDX file
            page_title: Title of the page to reference in JSON
        """
        # Create parent directory
        mdx_path.parent.mkdir(parents=True, exist_ok=True)

        # Generate human-readable title and label
        title, label = self._generate_titles(page_title)

        # Write MDX content
        content = f"""---
title: {title}
sidebar_label: {label}
---

import ModulePage from '@site/src/components/PyClass';
import apiData from '{self.json_import_path}';

<ModulePage bundle={{{{pages: [apiData.pages.find(p => p.title === '{page_title}')]}}}} />
"""

        with open(mdx_path, 'w', encoding='utf-8') as f:
            f.write(content)

    def _generate_titles(self, page_title: str) -> tuple[str, str]:
        """
        Generate human-readable title and sidebar label from page title.

        Args:
            page_title: Page title (e.g., "sample_library.core.pipeline")

        Returns:
            Tuple of (title, sidebar_label)
        """
        parts = page_title.split('.')

        # Last part for sidebar label
        label = parts[-1]

        # Create title by capitalizing last part and adding "Module" or "Package"
        if len(parts) == 1:
            # Root package
            title = f"{label.replace('_', ' ').title()}"
        else:
            # Sub-package or module
            title = f"{label.replace('_', ' ').title()}"

        return title, label

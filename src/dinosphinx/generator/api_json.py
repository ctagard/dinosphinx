"""Generate JSON files compatible with PyClass.tsx component."""

import json
from pathlib import Path
from typing import Optional

from ..parser.api_models import ApiBundle, ApiPage


class ApiJsonGenerator:
    """
    Generate JSON files from ApiBundle data.

    Outputs JSON that can be directly consumed by the PyClass.tsx React component.
    """

    def __init__(self, output_dir: Path):
        """
        Initialize the generator.

        Args:
            output_dir: Directory to write JSON files to
        """
        self.output_dir = Path(output_dir)

    def generate(self, bundle: ApiBundle, filename: str = "api.json"):
        """
        Generate a single JSON file containing all API documentation.

        Args:
            bundle: ApiBundle to serialize
            filename: Output filename
        """
        self.output_dir.mkdir(parents=True, exist_ok=True)
        output_path = self.output_dir / filename

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(bundle.to_json_dict(), f, indent=2, ensure_ascii=False)

    def generate_per_page(self, bundle: ApiBundle):
        """
        Generate separate JSON files for each page.

        Args:
            bundle: ApiBundle to serialize
        """
        self.output_dir.mkdir(parents=True, exist_ok=True)

        for page in bundle.pages:
            # Create filename from page title
            filename = self._sanitize_filename(page.title) + '.json'
            output_path = self.output_dir / filename

            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(
                    page.model_dump(exclude_none=True, mode='json'),
                    f,
                    indent=2,
                    ensure_ascii=False
                )

    def _sanitize_filename(self, title: str) -> str:
        """
        Convert a page title to a safe filename.

        Args:
            title: Page title

        Returns:
            Sanitized filename (without extension)
        """
        # Replace special characters with underscores
        safe = title.replace(' ', '_').replace('.', '_')
        # Remove any other special characters
        safe = ''.join(c for c in safe if c.isalnum() or c == '_')
        return safe.lower()

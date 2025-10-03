# Using the SphinxApiParser

The `SphinxApiParser` provides a simpler, more direct way to parse Sphinx HTML output and generate JSON that's compatible with the PyClass.tsx React component.

## Overview

The new parser:
- Parses Sphinx HTML output (from `sphinx-build -b html`)
- Generates JSON matching the TypeScript interfaces in `PyClass.tsx`
- Simplifies testing and debugging
- Provides direct integration with Docusaurus custom components

## Quick Start

### Command Line

Parse a Sphinx HTML directory:

```bash
dinosphinx parse-html sphinx/_build/html output/
```

Parse a single HTML file:

```bash
dinosphinx parse-html sphinx/_build/html/mymodule.html output/
```

Generate separate JSON files per page:

```bash
dinosphinx parse-html sphinx/_build/html output/ --per-page
```

Include private members (starting with `_`):

```bash
dinosphinx parse-html sphinx/_build/html output/ --include-private
```

### Python API

```python
from pathlib import Path
from dinosphinx.parser import SphinxApiParser
from dinosphinx.generator import ApiJsonGenerator

# Create parser
parser = SphinxApiParser(include_private=False)

# Parse HTML directory
bundle = parser.parse_directory(Path("sphinx/_build/html"))

# Or parse a single file
page = parser.parse_html_file(Path("sphinx/_build/html/mymodule.html"))

# Generate JSON
generator = ApiJsonGenerator(Path("output"))
generator.generate(bundle, filename="api.json")

# Or generate per-page JSON files
generator.generate_per_page(bundle)
```

## JSON Output Format

The parser generates JSON that matches the TypeScript interfaces in `PyClass.tsx`:

```json
{
  "pages": [
    {
      "title": "my_module",
      "items": [
        {
          "kind": "class",
          "qualname": "mymodule.Widget",
          "signature": "Widget(name, size)",
          "parameters": [
            {"name": "name", "type": "str", "desc": "Name of the widget."},
            {"name": "size", "type": "int", "desc": "Size of the widget."}
          ],
          "docstring": "A widget class.",
          "members": [
            {
              "kind": "method",
              "qualname": "mymodule.Widget.open",
              "signature": "open(path)",
              "parameters": [...],
              "returns": [...],
              "raises": [...]
            }
          ]
        }
      ]
    }
  ]
}
```

## Supported Features

### API Item Types

- **class**: Python classes
- **exception**: Exception classes
- **function**: Module-level functions
- **method**: Class methods
- **property**: Class properties
- **attribute**: Class/module attributes
- **data**: Module-level data

### NumPy-Style Docstrings

The parser supports numpydoc-formatted documentation:

- **Parameters**: Extracted with name, type, and description
- **Returns**: Return type and description
- **Raises**: Exception types and descriptions
- **Attributes**: Class attributes
- **Methods**: Method summaries from autosummary tables

### Features

- Automatic signature extraction
- Nested class/method parsing
- Private member filtering (configurable)
- HTML to plain text conversion for descriptions
- Full support for Sphinx cross-references

## Integration with Docusaurus

### Step 1: Generate JSON

```bash
dinosphinx parse-html sphinx/_build/html website/docs/static/api/
```

### Step 2: Import in MDX

```mdx
---
title: API Reference
---

import ModulePage from '@site/src/components/PyClass';
import apiData from '@site/static/api/api.json';

<ModulePage bundle={apiData} />
```

### Step 3: Use Custom Component

The `PyClass.tsx` component will automatically render the API documentation with:
- Class signatures
- Parameter lists
- Method documentation
- Return types
- Exception information

## Testing

Run the test suite:

```bash
uv run pytest tests/test_api_parser.py -v
```

Example test:

```python
from dinosphinx.parser import SphinxApiParser

parser = SphinxApiParser(include_private=False)
page = parser.parse_html_string(html_content, title="mymodule")

assert len(page.items) == 1
assert page.items[0].kind == "class"
assert page.items[0].qualname == "mymodule.Widget"
```

## Comparison with Legacy Parser

### Legacy Approach
1. Sphinx → JSON builder (`sphinx-build -b json`)
2. Parse JSON files → Internal models
3. Transform to Docusaurus format
4. Generate MDX files

### New Approach
1. Sphinx → HTML builder (`sphinx-build -b html`)
2. Parse HTML → PyClass-compatible JSON
3. Use directly in React components

Benefits:
- **Simpler**: Direct HTML → JSON conversion
- **Testable**: Easy to test with HTML snippets
- **Compatible**: Matches TypeScript interface exactly
- **Flexible**: Use JSON in custom React components
- **Standard**: Uses standard Sphinx HTML output

## Advanced Usage

### Custom Filtering

```python
class MyParser(SphinxApiParser):
    def _parse_dl_element(self, dl):
        item = super()._parse_dl_element(dl)
        if item and item.qualname.startswith('internal'):
            return None  # Filter out internal items
        return item
```

### Custom JSON Structure

```python
bundle = parser.parse_directory(Path("html"))

# Access and modify before generating
for page in bundle.pages:
    page.title = page.title.upper()
    # Filter items
    page.items = [i for i in page.items if i.kind in ['class', 'function']]

generator.generate(bundle)
```

### Per-Module Processing

```python
parser = SphinxApiParser()

for html_file in Path("html").glob("*.html"):
    page = parser.parse_html_file(html_file)

    # Process each page individually
    json_output = page.model_dump(exclude_none=True, mode='json')

    # Write to custom location
    output_file = Path(f"api/{page.title}.json")
    with open(output_file, 'w') as f:
        json.dump(json_output, f, indent=2)
```

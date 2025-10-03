#!/usr/bin/env python3
"""Example script showing how to use the SphinxApiParser to generate PyClass.tsx-compatible JSON."""

import json
from pathlib import Path
from dinosphinx.parser import SphinxApiParser, ApiBundle
from dinosphinx.generator import ApiJsonGenerator


def main():
    """Parse Sphinx HTML output and generate JSON."""

    # Example 1: Parse HTML from a string
    html_example = """
    <dl class="py class">
        <dt id="mymodule.Widget">
            <span class="sig-name descname">Widget</span>
            <span class="sig-paren">(</span>
            <em class="sig-param">name</em>,
            <em class="sig-param">size</em>
            <span class="sig-paren">)</span>
        </dt>
        <dd>
            <p>A widget that demonstrates grouping methods under a class.</p>

            <p class="rubric">Parameters</p>
            <dl class="field-list">
                <dt><strong>name</strong><span class="classifier">str</span></dt>
                <dd><p>Name of the widget.</p></dd>
                <dt><strong>size</strong><span class="classifier">int</span></dt>
                <dd><p>Size of the widget (default 0).</p></dd>
            </dl>

            <dl class="py property">
                <dt id="mymodule.Widget.size">
                    <span class="sig-name descname">size</span>
                </dt>
                <dd>
                    <p>The current size of the widget.</p>
                </dd>
            </dl>

            <dl class="py method">
                <dt id="mymodule.Widget.open">
                    <span class="sig-name descname">open</span>
                    <span class="sig-paren">(</span>
                    <em class="sig-param">path</em>
                    <span class="sig-paren">)</span>
                </dt>
                <dd>
                    <p>Open the widget from a file.</p>

                    <p class="rubric">Parameters</p>
                    <dl class="field-list">
                        <dt><strong>path</strong><span class="classifier">str</span></dt>
                        <dd><p>Path to a file.</p></dd>
                    </dl>

                    <p class="rubric">Returns</p>
                    <dl>
                        <dt>None</dt>
                        <dd><p></p></dd>
                    </dl>

                    <p class="rubric">Raises</p>
                    <dl>
                        <dt>FileNotFoundError</dt>
                        <dd><p>If the path does not exist.</p></dd>
                    </dl>
                </dd>
            </dl>
        </dd>
    </dl>
    """

    # Create parser
    parser = SphinxApiParser(include_private=False)

    # Parse the HTML
    page = parser.parse_html_string(html_example, title="my_module")

    # Print the parsed data
    print("Parsed API Page:")
    print(f"Title: {page.title}")
    print(f"Number of items: {len(page.items)}")

    if page.items:
        cls = page.items[0]
        print(f"\nFirst item:")
        print(f"  Kind: {cls.kind}")
        print(f"  Qualname: {cls.qualname}")
        print(f"  Signature: {cls.signature}")
        print(f"  Docstring: {cls.docstring}")
        print(f"  Parameters: {len(cls.parameters) if cls.parameters else 0}")
        print(f"  Members: {len(cls.members) if cls.members else 0}")

    # Convert to JSON
    json_output = page.model_dump(exclude_none=True, mode='json')
    print("\n" + "="*80)
    print("JSON Output (compatible with PyClass.tsx):")
    print("="*80)
    print(json.dumps(json_output, indent=2))

    # Example 2: Create a bundle and use the generator
    bundle = ApiBundle(pages=[page])

    # Generate JSON file
    output_dir = Path("output")
    generator = ApiJsonGenerator(output_dir)
    generator.generate(bundle, filename="example_api.json")

    print(f"\n\nJSON file written to: {output_dir / 'example_api.json'}")

    # Example 3: Parse from a directory (if you have Sphinx HTML output)
    # bundle = parser.parse_directory(Path("path/to/sphinx/_build/html"))
    # generator.generate(bundle)


if __name__ == "__main__":
    main()

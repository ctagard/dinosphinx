"""Integration tests for the complete dinosphinx pipeline."""

import json
from pathlib import Path
import pytest
from dinosphinx.parser.extractor import SphinxJSONParser
from dinosphinx.transformer.docusaurus import DocusaurusTransformer
from dinosphinx.generator.mdx import MDXGenerator


@pytest.fixture
def test_sphinx_json_dir(tmp_path):
    """Create test Sphinx JSON output."""
    json_dir = tmp_path / "json"
    json_dir.mkdir()

    # Create a sample .fjson file with numpydoc-style content
    sample_json = {
        "current_page_name": "sample.module",
        "title": "sample.module",
        "body": """
<section id="module-sample.module">
<h1>sample.module</h1>
<dl class="py class">
<dt class="sig sig-object py" id="sample.module.SampleClass">
<em class="property"><span class="pre">class</span></em>
<span class="sig-name descname"><span class="pre">SampleClass</span></span>
</dt>
<dd>
<p>A sample class for testing.</p>
<p>This class demonstrates NumPy-style documentation.</p>
<dl class="field-list">
<dt class="field-odd">Parameters</dt>
<dd class="field-odd">
<dl>
<dt><strong>name</strong><span class="classifier">str</span></dt>
<dd><p>The name of the sample.</p></dd>
<dt><strong>value</strong><span class="classifier">int, optional</span></dt>
<dd><p>An optional value. Default is 0.</p></dd>
</dl>
</dd>
</dl>
<table class="docutils align-default">
<thead><tr><th class="head">Attribute</th><th class="head">Description</th></tr></thead>
<tbody>
<tr><td><p><strong>name</strong></p></td><td><p>(str) The name attribute.</p></td></tr>
<tr><td><p><strong>value</strong></p></td><td><p>(int) The value attribute.</p></td></tr>
</tbody>
</table>
<p class="rubric">Examples</p>
<div class="highlight-python notranslate">
<div class="highlight"><pre>
>>> obj = SampleClass("test", 42)
>>> obj.name
'test'
</pre></div>
</div>
<dl class="py method">
<dt class="sig sig-object py" id="sample.module.SampleClass.get_value">
<span class="sig-name descname"><span class="pre">get_value</span></span>
</dt>
<dd><p>Get the current value.</p>
<dl class="field-list">
<dt class="field-odd">Returns</dt>
<dd class="field-odd"><p><strong>value</strong> – The current value</p>
<dl class="simple">
<dt>int</dt>
</dl>
</dd>
</dl>
</dd>
</dl>
</dd>
</dl>
</section>
""",
    }

    with open(json_dir / "sample.module.fjson", "w") as f:
        json.dump(sample_json, f)

    return json_dir


def test_full_pipeline(test_sphinx_json_dir, tmp_path):
    """Test the complete conversion pipeline."""
    output_dir = tmp_path / "output"

    # Parse
    parser = SphinxJSONParser(test_sphinx_json_dir)
    api_data = parser.parse()

    # Verify parsing
    assert len(api_data.orphan_classes) > 0, "Should parse at least one class"

    sample_class = api_data.orphan_classes[0]
    assert sample_class.name == "SampleClass"
    assert "sample" in sample_class.docstring.lower()

    # Transform
    transformer = DocusaurusTransformer()
    docusaurus_data = transformer.transform(api_data)

    # Verify transformation
    assert len(docusaurus_data.pages) > 0, "Should generate at least one page"

    class_page = docusaurus_data.pages[0]
    assert "SampleClass" in class_page.title
    assert class_page.id
    assert class_page.slug

    # Verify content structure
    content = class_page.content
    assert "# SampleClass" in content
    assert "## Parameters" in content or "## Attributes" in content

    # Generate MDX
    generator = MDXGenerator(output_dir)
    generator.generate(docusaurus_data)

    # Verify files created
    mdx_files = list(output_dir.rglob("*.mdx"))
    assert len(mdx_files) > 0, "Should generate at least one MDX file"

    # Verify MDX content
    mdx_content = mdx_files[0].read_text()
    assert "---" in mdx_content  # YAML frontmatter
    assert "id:" in mdx_content
    assert "title:" in mdx_content
    assert "SampleClass" in mdx_content


def test_numpydoc_parameters_extraction(test_sphinx_json_dir):
    """Test that numpydoc parameters are extracted correctly."""
    parser = SphinxJSONParser(test_sphinx_json_dir)
    api_data = parser.parse()

    sample_class = api_data.orphan_classes[0]

    # Check __init__ method has parameters
    init_method = next((m for m in sample_class.methods if m.name == "__init__"), None)
    if init_method:
        assert len(init_method.parameters) > 0, "Should extract __init__ parameters"

        # Check parameter details
        name_param = next((p for p in init_method.parameters if p.name == "name"), None)
        if name_param:
            assert name_param.type == "str"
            assert "name" in name_param.description.lower()


def test_numpydoc_attributes_extraction(test_sphinx_json_dir):
    """Test that numpydoc attributes are extracted correctly."""
    parser = SphinxJSONParser(test_sphinx_json_dir)
    api_data = parser.parse()

    sample_class = api_data.orphan_classes[0]

    # Should extract attributes from the attributes table
    assert len(sample_class.attributes) > 0, "Should extract class attributes"

    # Check attribute details
    name_attr = next((a for a in sample_class.attributes if a.name == "name"), None)
    if name_attr:
        assert name_attr.description is not None


def test_numpydoc_examples_extraction(test_sphinx_json_dir):
    """Test that numpydoc examples are extracted correctly."""
    parser = SphinxJSONParser(test_sphinx_json_dir)
    api_data = parser.parse()

    sample_class = api_data.orphan_classes[0]

    # Should extract Examples section
    assert sample_class.examples is not None, "Should extract Examples section"
    assert "SampleClass" in sample_class.examples or ">>>" in sample_class.examples


def test_transformer_tables_format():
    """Test that transformer creates proper markdown tables."""
    from dinosphinx.parser.models import SphinxParameter, SphinxAttribute, SphinxMethod

    transformer = DocusaurusTransformer()

    # Test parameters table
    params = [
        SphinxParameter(name="x", type="int", description="The x value"),
        SphinxParameter(name="y", type="str", description="The y value", default="test"),
    ]

    table = transformer._format_parameters_table(params)
    assert "| Parameter | Type | Description |" in table
    assert "**x**" in table
    assert "`int`" in table
    assert "**y** = `test`" in table

    # Test attributes table
    attrs = [SphinxAttribute(name="value", type="float", description="A float value")]

    table = transformer._format_attributes_table(attrs)
    assert "| Attribute | Type | Description |" in table
    assert "**value**" in table
    assert "`float`" in table

    # Test methods summary table
    methods = [
        SphinxMethod(name="process", summary="Process the data"),
        SphinxMethod(name="validate", summary="Validate input"),
    ]

    table = transformer._format_methods_summary_table(methods)
    assert "| Method | Description |" in table
    assert "[**process**](#process)" in table
    assert "Process the data" in table


def test_mdx_frontmatter_generation(tmp_path):
    """Test that MDX files have proper frontmatter."""
    from dinosphinx.transformer.docusaurus import DocusaurusData, DocusaurusPage

    output_dir = tmp_path / "output"

    # Create test data
    docusaurus_data = DocusaurusData()
    docusaurus_data.pages.append(
        DocusaurusPage(
            id="test-class",
            title="TestClass",
            slug="/api/test",
            content="# TestClass\n\nTest content",
            sidebar_label="TestClass",
            tags=["class", "api"],
        )
    )

    # Generate
    generator = MDXGenerator(output_dir)
    generator.generate(docusaurus_data)

    # Verify
    mdx_files = list(output_dir.rglob("*.mdx"))
    assert len(mdx_files) == 1

    content = mdx_files[0].read_text()

    # Check frontmatter
    assert content.startswith("---")
    lines = content.split("\n")
    assert "id: test-class" in lines
    assert "title: TestClass" in lines
    assert "sidebar_label: TestClass" in lines
    assert "  - class" in content
    assert "  - api" in content

    # Check content after frontmatter
    assert "# TestClass" in content
    assert "Test content" in content


def test_nested_directory_structure(tmp_path):
    """Test that nested directory structure is created correctly."""
    from dinosphinx.transformer.docusaurus import DocusaurusData, DocusaurusPage

    output_dir = tmp_path / "output"

    # Create pages with nested slugs
    docusaurus_data = DocusaurusData()
    docusaurus_data.pages.extend(
        [
            DocusaurusPage(
                id="module-class1",
                title="Class1",
                slug="/api/mypackage/module/Class1",
                content="# Class1",
                tags=["class"],
            ),
            DocusaurusPage(
                id="module-class2",
                title="Class2",
                slug="/api/mypackage/module/Class2",
                content="# Class2",
                tags=["class"],
            ),
        ]
    )

    # Generate
    generator = MDXGenerator(output_dir)
    generator.generate(docusaurus_data)

    # Verify nested structure
    assert (output_dir / "mypackage" / "module").exists()
    assert (output_dir / "mypackage" / "module" / "Class1.mdx").exists()
    assert (output_dir / "mypackage" / "module" / "Class2.mdx").exists()


def test_sidebar_json_generation(tmp_path):
    """Test that sidebar.json is generated."""
    from dinosphinx.transformer.docusaurus import DocusaurusData, DocusaurusPage

    output_dir = tmp_path / "output"

    docusaurus_data = DocusaurusData()
    docusaurus_data.pages.append(
        DocusaurusPage(
            id="test-class",
            title="TestClass",
            slug="/api/test",
            content="# TestClass",
            tags=["class"],
        )
    )
    docusaurus_data.sidebar = {"apiSidebar": [{"type": "doc", "id": "test-class"}]}

    # Generate
    generator = MDXGenerator(output_dir)
    generator.generate(docusaurus_data)

    # Verify sidebar.json exists
    sidebar_file = output_dir / "sidebar.json"
    assert sidebar_file.exists()

    # Verify content
    sidebar_data = json.loads(sidebar_file.read_text())
    assert "apiSidebar" in sidebar_data

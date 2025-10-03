"""Tests for the SphinxApiParser that generates PyClass.tsx-compatible JSON."""

import pytest
from dinosphinx.parser.api_parser import SphinxApiParser
from dinosphinx.parser.api_models import ApiItem, ApiPage, Param


class TestSphinxApiParser:
    """Test suite for SphinxApiParser."""

    @pytest.fixture
    def parser(self):
        """Create a parser instance."""
        return SphinxApiParser(include_private=False)

    def test_parse_simple_function(self, parser):
        """Test parsing a simple function definition."""
        html = """
        <dl class="py function">
            <dt id="mymodule.greet">
                <span class="sig-name descname">greet</span>
                <span class="sig-paren">(</span>
                <em class="sig-param">name</em>
                <span class="sig-paren">)</span>
            </dt>
            <dd>
                <p>Greet a person by name.</p>
            </dd>
        </dl>
        """
        page = parser.parse_html_string(html, title="mymodule")

        assert page.title == "mymodule"
        assert len(page.items) == 1

        item = page.items[0]
        assert item.kind == "function"
        assert item.qualname == "mymodule.greet"
        assert item.signature is not None
        assert "greet" in item.signature
        assert item.docstring == "Greet a person by name."

    def test_parse_class_with_methods(self, parser):
        """Test parsing a class with methods."""
        html = """
        <dl class="py class">
            <dt id="mymodule.Widget">
                <span class="sig-name descname">Widget</span>
            </dt>
            <dd>
                <p>A simple widget class.</p>

                <dl class="py method">
                    <dt id="mymodule.Widget.open">
                        <span class="sig-name descname">open</span>
                        <span class="sig-paren">(</span>
                        <em class="sig-param">path</em>
                        <span class="sig-paren">)</span>
                    </dt>
                    <dd>
                        <p>Open the widget from a file.</p>
                    </dd>
                </dl>
            </dd>
        </dl>
        """
        page = parser.parse_html_string(html, title="mymodule")

        assert len(page.items) == 1

        cls = page.items[0]
        assert cls.kind == "class"
        assert cls.qualname == "mymodule.Widget"
        assert cls.docstring == "A simple widget class."
        assert cls.members is not None
        assert len(cls.members) == 1

        method = cls.members[0]
        assert method.kind == "method"
        assert method.qualname == "mymodule.Widget.open"
        assert "open" in method.signature
        assert method.docstring == "Open the widget from a file."

    def test_parse_parameters_section(self, parser):
        """Test parsing numpydoc Parameters section."""
        html = """
        <dl class="py function">
            <dt id="mymodule.add">
                <span class="sig-name descname">add</span>
            </dt>
            <dd>
                <p>Add two numbers.</p>

                <p class="rubric">Parameters</p>
                <dl class="field-list">
                    <dt><strong>a</strong><span class="classifier">int</span></dt>
                    <dd><p>First number to add.</p></dd>
                    <dt><strong>b</strong><span class="classifier">int</span></dt>
                    <dd><p>Second number to add.</p></dd>
                </dl>
            </dd>
        </dl>
        """
        page = parser.parse_html_string(html, title="mymodule")

        assert len(page.items) == 1

        func = page.items[0]
        assert func.parameters is not None
        assert len(func.parameters) == 2

        assert func.parameters[0].name == "a"
        assert func.parameters[0].type == "int"
        assert "First number" in func.parameters[0].desc

        assert func.parameters[1].name == "b"
        assert func.parameters[1].type == "int"
        assert "Second number" in func.parameters[1].desc

    def test_parse_returns_section(self, parser):
        """Test parsing numpydoc Returns section."""
        html = """
        <dl class="py function">
            <dt id="mymodule.calculate">
                <span class="sig-name descname">calculate</span>
            </dt>
            <dd>
                <p>Perform a calculation.</p>

                <p class="rubric">Returns</p>
                <dl>
                    <dt>int</dt>
                    <dd><p>The calculated result.</p></dd>
                </dl>
            </dd>
        </dl>
        """
        page = parser.parse_html_string(html, title="mymodule")

        func = page.items[0]
        assert func.returns is not None
        assert len(func.returns) == 1
        assert func.returns[0].type == "int"
        assert "calculated result" in func.returns[0].desc

    def test_parse_raises_section(self, parser):
        """Test parsing numpydoc Raises section."""
        html = """
        <dl class="py function">
            <dt id="mymodule.risky_operation">
                <span class="sig-name descname">risky_operation</span>
            </dt>
            <dd>
                <p>A risky operation.</p>

                <p class="rubric">Raises</p>
                <dl>
                    <dt>ValueError</dt>
                    <dd><p>If the input is invalid.</p></dd>
                    <dt>RuntimeError</dt>
                    <dd><p>If something goes wrong.</p></dd>
                </dl>
            </dd>
        </dl>
        """
        page = parser.parse_html_string(html, title="mymodule")

        func = page.items[0]
        assert func.raises is not None
        assert len(func.raises) == 2

        assert func.raises[0].type == "ValueError"
        assert "invalid" in func.raises[0].desc

        assert func.raises[1].type == "RuntimeError"
        assert "goes wrong" in func.raises[1].desc

    def test_exclude_private_members(self, parser):
        """Test that private members are excluded by default."""
        html = """
        <dl class="py function">
            <dt id="mymodule._private_func">
                <span class="sig-name descname">_private_func</span>
            </dt>
            <dd><p>A private function.</p></dd>
        </dl>
        <dl class="py function">
            <dt id="mymodule.public_func">
                <span class="sig-name descname">public_func</span>
            </dt>
            <dd><p>A public function.</p></dd>
        </dl>
        """
        page = parser.parse_html_string(html, title="mymodule")

        # Should only include the public function
        assert len(page.items) == 1
        assert page.items[0].qualname == "mymodule.public_func"

    def test_include_private_members(self):
        """Test including private members when configured."""
        parser = SphinxApiParser(include_private=True)
        html = """
        <dl class="py function">
            <dt id="mymodule._private_func">
                <span class="sig-name descname">_private_func</span>
            </dt>
            <dd><p>A private function.</p></dd>
        </dl>
        """
        page = parser.parse_html_string(html, title="mymodule")

        assert len(page.items) == 1
        assert page.items[0].qualname == "mymodule._private_func"

    def test_parse_exception_class(self, parser):
        """Test parsing an exception class."""
        html = """
        <dl class="py exception">
            <dt id="mymodule.CustomError">
                <span class="sig-name descname">CustomError</span>
            </dt>
            <dd>
                <p>A custom error type.</p>
            </dd>
        </dl>
        """
        page = parser.parse_html_string(html, title="mymodule")

        assert len(page.items) == 1
        exc = page.items[0]
        assert exc.kind == "exception"
        assert exc.qualname == "mymodule.CustomError"
        assert exc.docstring == "A custom error type."

    def test_parse_property(self, parser):
        """Test parsing a property."""
        html = """
        <dl class="py class">
            <dt id="mymodule.Widget">
                <span class="sig-name descname">Widget</span>
            </dt>
            <dd>
                <p>A widget.</p>

                <dl class="py property">
                    <dt id="mymodule.Widget.size">
                        <span class="sig-name descname">size</span>
                    </dt>
                    <dd>
                        <p>The widget size.</p>
                    </dd>
                </dl>
            </dd>
        </dl>
        """
        page = parser.parse_html_string(html, title="mymodule")

        cls = page.items[0]
        assert cls.members is not None
        assert len(cls.members) == 1

        prop = cls.members[0]
        assert prop.kind == "property"
        assert prop.qualname == "mymodule.Widget.size"
        assert prop.docstring == "The widget size."

    def test_json_serialization(self, parser):
        """Test that the parsed data can be serialized to JSON."""
        html = """
        <dl class="py function">
            <dt id="mymodule.test">
                <span class="sig-name descname">test</span>
            </dt>
            <dd><p>Test function.</p></dd>
        </dl>
        """
        page = parser.parse_html_string(html, title="mymodule")

        # Should be able to convert to JSON dict
        json_dict = page.model_dump(exclude_none=True, mode="json")

        assert json_dict["title"] == "mymodule"
        assert len(json_dict["items"]) == 1
        assert json_dict["items"][0]["kind"] == "function"
        assert json_dict["items"][0]["qualname"] == "mymodule.test"

    def test_empty_html(self, parser):
        """Test parsing empty HTML."""
        page = parser.parse_html_string("", title="empty")
        assert page.title == "empty"
        assert len(page.items) == 0

    def test_nested_classes_not_included_as_top_level(self, parser):
        """Test that nested class definitions are not included at top level."""
        html = """
        <dl class="py class">
            <dt id="mymodule.Outer">
                <span class="sig-name descname">Outer</span>
            </dt>
            <dd>
                <p>Outer class.</p>

                <dl class="py class">
                    <dt id="mymodule.Outer.Inner">
                        <span class="sig-name descname">Inner</span>
                    </dt>
                    <dd><p>Inner class.</p></dd>
                </dl>
            </dd>
        </dl>
        """
        page = parser.parse_html_string(html, title="mymodule")

        # Should only have the outer class at top level
        assert len(page.items) == 1
        assert page.items[0].qualname == "mymodule.Outer"

        # Inner class should be a member
        assert page.items[0].members is not None
        inner_classes = [m for m in page.items[0].members if m.kind == "class"]
        assert len(inner_classes) == 1
        assert inner_classes[0].qualname == "mymodule.Outer.Inner"

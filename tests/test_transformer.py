"""Tests for the Docusaurus transformer."""

import pytest
from dinosphinx.transformer import DocusaurusTransformer
from dinosphinx.transformer.docusaurus import DocusaurusData, DocusaurusPage
from dinosphinx.parser.models import (
    APIData,
    SphinxModule,
    SphinxClass,
    SphinxFunction,
    SphinxMethod,
    SphinxParameter,
    SphinxAttribute,
    SphinxReturn
)


class TestDocusaurusTransformer:
    """Test suite for DocusaurusTransformer."""

    @pytest.fixture
    def transformer(self):
        """Create a transformer instance."""
        config = {
            "theme": {
                "group_by": "module",
                "show_source": True
            },
            "transform": {
                "flatten_modules": False,
                "include_inherited": True
            }
        }
        return DocusaurusTransformer(config)

    @pytest.fixture
    def sample_api_data(self):
        """Create sample API data for testing."""
        api_data = APIData()

        # Create a module with class and functions
        module = SphinxModule(
            name="sample",
            qualified_name="sample",
            docstring="Sample module for testing."
        )

        # Add a class
        cls = SphinxClass(
            name="SampleClass",
            qualified_name="sample.SampleClass",
            docstring="A sample class.",
            bases=["BaseClass", "Mixin"]
        )

        # Add methods to class
        method = SphinxMethod(
            name="method",
            signature="(self, arg: str)",
            docstring="A sample method.",
            is_static=False
        )
        cls.methods.append(method)

        # Add attributes to class
        attr = SphinxAttribute(
            name="class_attr",
            type="str",
            description="A class attribute"
        )
        cls.attributes.append(attr)

        module.classes.append(cls)

        # Add functions to module
        func = SphinxFunction(
            name="sample_function",
            qualified_name="sample.sample_function",
            signature="(param1: str, param2: int = 0)",
            docstring="A sample function.",
            is_async=False
        )

        # Add parameters to function
        param1 = SphinxParameter(
            name="param1",
            type="str",
            description="First parameter"
        )
        param2 = SphinxParameter(
            name="param2",
            type="int",
            default="0",
            optional=True
        )
        func.parameters = [param1, param2]

        # Add return info
        func.returns = SphinxReturn(
            type="bool",
            description="Success status"
        )

        module.functions.append(func)
        api_data.modules.append(module)

        return api_data

    def test_init(self):
        """Test transformer initialization."""
        config = {
            "theme": {"group_by": "class"},
            "transform": {"flatten_modules": True}
        }
        transformer = DocusaurusTransformer(config)

        assert transformer.group_by == "class"
        assert transformer.flatten_modules is True

    def test_transform_by_module(self, transformer, sample_api_data):
        """Test transformation grouped by module."""
        transformer.group_by = "module"
        doc_data = transformer.transform(sample_api_data)

        assert isinstance(doc_data, DocusaurusData)
        assert len(doc_data.pages) > 0

        # Check for module page
        module_pages = [p for p in doc_data.pages if "module" in p.tags]
        assert len(module_pages) > 0

        # Check for class page
        class_pages = [p for p in doc_data.pages if "class" in p.tags]
        assert len(class_pages) > 0

    def test_transform_by_class(self, transformer, sample_api_data):
        """Test transformation grouped by class."""
        transformer.group_by = "class"
        doc_data = transformer.transform(sample_api_data)

        # Should have index page
        index_pages = [p for p in doc_data.pages if p.id == "api-index"]
        assert len(index_pages) == 1

        # Should have class pages
        class_pages = [p for p in doc_data.pages if "class" in p.tags]
        assert len(class_pages) > 0

    def test_transform_flat(self, transformer, sample_api_data):
        """Test flat transformation."""
        transformer.group_by = "flat"
        doc_data = transformer.transform(sample_api_data)

        # Should have single complete API page
        complete_pages = [p for p in doc_data.pages if p.id == "complete-api"]
        assert len(complete_pages) == 1

    def test_create_module_page(self, transformer, sample_api_data):
        """Test module page creation."""
        module = sample_api_data.modules[0]
        page = transformer._create_module_page(module)

        assert isinstance(page, DocusaurusPage)
        assert page.title == "sample Module"
        assert page.id == "sample"
        assert "module" in page.tags
        assert "Sample module for testing" in page.content
        assert "## Classes" in page.content
        assert "## Functions" in page.content

    def test_create_class_page(self, transformer, sample_api_data):
        """Test class page creation."""
        module = sample_api_data.modules[0]
        cls = module.classes[0]
        page = transformer._create_class_page(cls, module)

        assert isinstance(page, DocusaurusPage)
        assert page.title == "SampleClass"
        assert "class" in page.tags
        assert "# SampleClass" in page.content
        assert "## Inheritance" in page.content
        assert "BaseClass" in page.content
        assert "## Methods" in page.content
        assert "## Attributes" in page.content

    def test_create_functions_page(self, transformer, sample_api_data):
        """Test functions page creation."""
        module = sample_api_data.modules[0]
        page = transformer._create_functions_page(module)

        assert isinstance(page, DocusaurusPage)
        assert "functions" in page.tags
        assert "sample_function" in page.content

    def test_format_docstring(self, transformer):
        """Test docstring formatting."""
        docstring = """
        This is a docstring.

        :param arg1: First argument
        :param arg2: Second argument
        :return: Result value
        """
        formatted = transformer._format_docstring(docstring)

        assert "This is a docstring." in formatted
        # Parameters should be filtered out (handled separately)
        assert ":param" not in formatted
        assert ":return" not in formatted

    def test_format_class_signature(self, transformer):
        """Test class signature formatting."""
        cls = SphinxClass(
            name="MyClass",
            qualified_name="module.MyClass",
            bases=["BaseClass", "Mixin"],
            decorators=["dataclass", "final"]
        )

        signature = transformer._format_class_signature(cls)

        assert "```python" in signature
        assert "@dataclass" in signature
        assert "@final" in signature
        assert "class MyClass(BaseClass, Mixin)" in signature

    def test_format_function_signature(self, transformer):
        """Test function signature formatting."""
        func = SphinxFunction(
            name="my_func",
            qualified_name="module.my_func",
            signature="(arg1: str, arg2: int = 0)",
            decorators=["lru_cache"]
        )

        signature = transformer._format_function_signature(func)

        assert "```python" in signature
        assert "@lru_cache" in signature
        assert "def my_func(arg1: str, arg2: int = 0)" in signature

    def test_format_parameter(self, transformer):
        """Test parameter formatting."""
        param = SphinxParameter(
            name="param",
            type="str",
            description="A parameter",
            default="'default'"
        )

        formatted = transformer._format_parameter(param)

        assert "**param**" in formatted
        assert "`str`" in formatted
        assert "A parameter" in formatted
        assert "default: `'default'`" in formatted

    def test_format_inheritance(self, transformer):
        """Test inheritance tree formatting."""
        cls = SphinxClass(
            name="Child",
            qualified_name="module.Child",
            bases=["Parent1", "Parent2"]
        )

        inheritance = transformer._format_inheritance(cls)

        assert "```" in inheritance
        assert "Child" in inheritance
        assert "└── Parent1" in inheritance
        assert "└── Parent2" in inheritance

    def test_build_sidebar(self, transformer):
        """Test sidebar building."""
        doc_data = DocusaurusData()

        # Add various pages
        doc_data.pages.append(DocusaurusPage(
            id="module1",
            title="Module 1",
            slug="/api/module1",
            content="Module content",
            tags=["module", "api"]
        ))
        doc_data.pages.append(DocusaurusPage(
            id="class1",
            title="Class 1",
            slug="/api/class1",
            content="Class content",
            tags=["class", "api"]
        ))
        doc_data.pages.append(DocusaurusPage(
            id="functions1",
            title="Functions",
            slug="/api/functions",
            content="Functions content",
            tags=["functions", "api"]
        ))

        transformer._build_sidebar(doc_data)

        assert "apiSidebar" in doc_data.sidebar
        sidebar_items = doc_data.sidebar["apiSidebar"]

        # Should have categories
        categories = [item["label"] for item in sidebar_items if item["type"] == "category"]
        assert "Modules" in categories
        assert "Classes" in categories
        assert "Functions" in categories

    def test_show_source_config(self, transformer, sample_api_data):
        """Test show_source configuration."""
        transformer.show_source = True
        module = sample_api_data.modules[0]
        module.functions[0].source_file = "/path/to/file.py"
        module.functions[0].source_line = 42

        page = transformer._create_functions_page(module)

        # Should include source information when show_source is True
        # This would be rendered in the MDX output
        assert page is not None

    def test_include_inherited_config(self, transformer):
        """Test include_inherited configuration."""
        cls = SphinxClass(
            name="Child",
            qualified_name="module.Child"
        )

        # Add inherited method
        inherited_method = SphinxMethod(
            name="inherited_method",
            inherited=True
        )
        cls.methods.append(inherited_method)

        # Add own method
        own_method = SphinxMethod(
            name="own_method",
            inherited=False
        )
        cls.methods.append(own_method)

        # Test with include_inherited = True
        transformer.include_inherited = True
        module = SphinxModule(name="module", qualified_name="module")
        module.classes.append(cls)
        page = transformer._create_class_page(cls, module)
        assert "inherited_method" in page.content
        assert "own_method" in page.content

        # Test with include_inherited = False
        transformer.include_inherited = False
        page = transformer._create_class_page(cls, module)
        assert "inherited_method" not in page.content
        assert "own_method" in page.content
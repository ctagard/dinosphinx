"""Tests for the Sphinx JSON parser."""

import json
import pytest
from pathlib import Path
from unittest.mock import Mock, patch, mock_open

from dinosphinx.parser import SphinxJSONParser
from dinosphinx.parser.models import (
    SphinxModule,
    SphinxClass,
    SphinxFunction,
    SphinxParameter,
    APIData
)


class TestSphinxJSONParser:
    """Test suite for SphinxJSONParser."""

    @pytest.fixture
    def parser(self, tmp_path):
        """Create a parser instance with temporary directory."""
        return SphinxJSONParser(tmp_path)

    @pytest.fixture
    def sample_module_json(self):
        """Sample Sphinx module JSON data."""
        return {
            "module": {
                "name": "sample_module",
                "docstring": "This is a sample module.",
                "source_file": "/path/to/module.py",
                "is_package": False,
                "functions": [
                    {
                        "name": "sample_function",
                        "qualified_name": "sample_module.sample_function",
                        "signature": "(param1: str, param2: int = 0)",
                        "docstring": "A sample function.",
                        "parameters": [
                            {"name": "param1", "type": "str", "description": "First parameter"},
                            {"name": "param2", "type": "int", "default": "0", "optional": True}
                        ],
                        "returns": {"type": "bool", "description": "Success status"}
                    }
                ],
                "classes": [
                    {
                        "name": "SampleClass",
                        "qualified_name": "sample_module.SampleClass",
                        "bases": ["BaseClass"],
                        "docstring": "A sample class.",
                        "methods": [
                            {
                                "name": "__init__",
                                "signature": "(self)",
                                "docstring": "Initialize the class."
                            },
                            {
                                "name": "method",
                                "signature": "(self, arg: str)",
                                "is_static": False,
                                "parameters": [
                                    {"name": "arg", "type": "str"}
                                ]
                            }
                        ],
                        "attributes": [
                            {
                                "name": "attribute",
                                "type": "str",
                                "description": "A class attribute"
                            }
                        ]
                    }
                ],
                "attributes": []
            },
            "current_page_name": "sample_module"
        }

    def test_init(self, tmp_path):
        """Test parser initialization."""
        config = {"exclude": ["*.test.json"], "transform": {"include_private": True}}
        parser = SphinxJSONParser(tmp_path, config)

        assert parser.source_dir == tmp_path
        assert parser.config == config
        assert parser.exclude_patterns == ["*.test.json"]
        assert parser.include_private is True

    def test_filter_files(self, parser, tmp_path):
        """Test file filtering based on exclude patterns."""
        # Create test files
        (tmp_path / "module.json").touch()
        (tmp_path / "test_module.json").touch()
        (tmp_path / "internal" / "private.json").mkdir(parents=True, exist_ok=True)
        (tmp_path / "internal" / "private.json").touch()

        parser.exclude_patterns = ["test_*.json", "internal/**"]
        files = list(tmp_path.rglob("*.json"))
        filtered = parser._filter_files(files)

        assert len(filtered) == 1
        assert filtered[0].name == "module.json"

    def test_parse_module(self, parser, sample_module_json):
        """Test parsing a module from JSON."""
        module_data = sample_module_json["module"]
        module = parser._extract_module(module_data, "sample_module")

        assert module is not None
        assert module.name == "sample_module"
        assert module.qualified_name == "sample_module"
        assert module.docstring == "This is a sample module."
        assert len(module.functions) == 1
        assert len(module.classes) == 1

    def test_parse_class(self, parser, sample_module_json):
        """Test parsing a class from JSON."""
        class_data = sample_module_json["module"]["classes"][0]
        cls = parser._extract_class(class_data)

        assert cls is not None
        assert cls.name == "SampleClass"
        assert cls.qualified_name == "sample_module.SampleClass"
        assert cls.bases == ["BaseClass"]
        assert len(cls.methods) == 2
        assert len(cls.attributes) == 1

    def test_parse_function(self, parser, sample_module_json):
        """Test parsing a function from JSON."""
        func_data = sample_module_json["module"]["functions"][0]
        func = parser._extract_function(func_data)

        assert func is not None
        assert func.name == "sample_function"
        assert func.signature == "(param1: str, param2: int = 0)"
        assert len(func.parameters) == 2
        assert func.returns is not None
        assert func.returns.type == "bool"

    def test_parse_parameter(self, parser):
        """Test parsing parameter information."""
        # Test simple string parameter
        param1 = parser._extract_parameter("param_name")
        assert param1.name == "param_name"

        # Test dict parameter with full info
        param_data = {
            "name": "param",
            "type": "str",
            "description": "A parameter",
            "default": "'default'",
            "optional": True
        }
        param2 = parser._extract_parameter(param_data)
        assert param2.name == "param"
        assert param2.type == "str"
        assert param2.description == "A parameter"
        assert param2.default == "'default'"
        assert param2.optional is True

    def test_exclude_private_members(self, parser):
        """Test exclusion of private members."""
        parser.include_private = False

        # Test private function exclusion
        private_func = {"name": "_private_func"}
        assert parser._extract_function(private_func) is None

        # Test private class exclusion
        private_class = {"name": "_PrivateClass"}
        assert parser._extract_class(private_class) is None

        # Test private attribute exclusion
        private_attr = {"name": "_private_attr"}
        assert parser._extract_attribute(private_attr) is None

        # Test that dunder methods are kept
        dunder_method = {"name": "__init__"}
        assert parser._extract_method(dunder_method) is not None

    def test_parse_sphinx_page(self, parser, tmp_path, sample_module_json):
        """Test parsing a complete Sphinx page."""
        json_file = tmp_path / "module.json"
        with open(json_file, "w") as f:
            json.dump(sample_module_json, f)

        parser._parse_file(json_file)

        assert len(parser.api_data.modules) == 1
        module = parser.api_data.modules[0]
        assert module.name == "sample_module"

    def test_build_cross_references(self, parser):
        """Test building cross-reference index."""
        # Add sample data
        module = SphinxModule(
            name="test_module",
            qualified_name="test_module"
        )
        cls = SphinxClass(
            name="TestClass",
            qualified_name="test_module.TestClass",
            bases=["BaseClass"]
        )
        module.classes.append(cls)
        parser.api_data.modules.append(module)

        # Build cross-references
        parser._build_cross_references()

        # Check index
        assert "test_module" in parser.api_data.index
        assert "TestClass" in parser.api_data.index
        assert parser.api_data.index["TestClass"] == "test_module.TestClass"

        # Check cross-references
        assert "BaseClass" in parser.api_data.cross_references
        assert "test_module.TestClass" in parser.api_data.cross_references["BaseClass"]

    def test_parse_complete(self, parser, tmp_path, sample_module_json):
        """Test complete parsing workflow."""
        # Create test JSON file
        json_file = tmp_path / "module.json"
        with open(json_file, "w") as f:
            json.dump(sample_module_json, f)

        # Parse all files
        api_data = parser.parse()

        assert isinstance(api_data, APIData)
        assert len(api_data.modules) == 1
        assert "SampleClass" in api_data.index

    @pytest.mark.parametrize("json_data,expected_type", [
        ({"current_page_name": "test", "module": {}}, "sphinx_page"),
        ({"body": "<html>content</html>"}, "api_doc"),
        ({}, "unknown")
    ])
    def test_json_type_detection(self, parser, tmp_path, json_data, expected_type):
        """Test detection of different JSON file types."""
        json_file = tmp_path / f"{expected_type}.json"
        with open(json_file, "w") as f:
            json.dump(json_data, f)

        with patch.object(parser, '_parse_sphinx_page') as mock_sphinx:
            with patch.object(parser, '_parse_api_doc') as mock_api:
                parser._parse_file(json_file)

                if expected_type == "sphinx_page":
                    mock_sphinx.assert_called_once()
                elif expected_type == "api_doc":
                    mock_api.assert_called_once()
                else:
                    mock_sphinx.assert_not_called()
                    mock_api.assert_not_called()
"""Extract and parse data from Sphinx JSON output."""

import json
import re
from pathlib import Path
from typing import Dict, Any, List, Optional, Union
from bs4 import BeautifulSoup

from .models import (
    SphinxModule,
    SphinxClass,
    SphinxFunction,
    SphinxMethod,
    SphinxParameter,
    SphinxAttribute,
    SphinxReturn,
    APIData
)
from .html_parser import NumpyDocParser


class SphinxJSONParser:
    """Parser for Sphinx JSON output."""

    def __init__(self, source_dir: Path, config: Optional[Dict[str, Any]] = None):
        """Initialize the parser.

        Args:
            source_dir: Path to Sphinx JSON build directory
            config: Optional configuration dictionary
        """
        self.source_dir = Path(source_dir)
        self.config = config or {}
        self.exclude_patterns = self.config.get('exclude', [])
        self.include_private = self.config.get('transform', {}).get('include_private', False)
        self.api_data = APIData()

    def parse(self) -> APIData:
        """Parse all JSON files in the source directory.

        Returns:
            APIData object containing all parsed documentation
        """
        # Find all JSON files (both .json and .fjson from Sphinx)
        json_files = list(self.source_dir.rglob('*.json'))
        json_files.extend(self.source_dir.rglob('*.fjson'))

        # Filter excluded files
        json_files = self._filter_files(json_files)

        # Parse each file
        for json_file in json_files:
            self._parse_file(json_file)

        # Build cross-references
        self._build_cross_references()

        return self.api_data

    def _filter_files(self, files: List[Path]) -> List[Path]:
        """Filter files based on exclude patterns.

        Args:
            files: List of file paths to filter

        Returns:
            Filtered list of file paths
        """
        filtered = []
        for file in files:
            relative = file.relative_to(self.source_dir)
            if not self._is_excluded(str(relative)):
                filtered.append(file)
        return filtered

    def _is_excluded(self, path: str) -> bool:
        """Check if a path matches any exclude pattern.

        Args:
            path: Path to check

        Returns:
            True if path should be excluded
        """
        import fnmatch
        for pattern in self.exclude_patterns:
            if fnmatch.fnmatch(path, pattern):
                return True
        return False

    def _parse_file(self, file_path: Path):
        """Parse a single JSON file.

        Args:
            file_path: Path to JSON file to parse
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # Determine the type of documentation
        if 'current_page_name' in data:
            # This is a Sphinx page/module documentation
            self._parse_sphinx_page(data, file_path)
        elif 'body' in data:
            # This might be a generated API doc
            self._parse_api_doc(data, file_path)

    def _parse_sphinx_page(self, data: Dict[str, Any], file_path: Path):
        """Parse a Sphinx documentation page.

        Args:
            data: JSON data from Sphinx
            file_path: Path to the source file
        """
        page_name = data.get('current_page_name', '')

        # Look for module information
        if 'module' in data:
            module = self._extract_module(data['module'], page_name)
            if module:
                self.api_data.modules.append(module)

        # Look for class definitions
        if 'classes' in data:
            for class_data in data['classes']:
                cls = self._extract_class(class_data)
                if cls:
                    self.api_data.orphan_classes.append(cls)

        # Look for function definitions
        if 'functions' in data:
            for func_data in data['functions']:
                func = self._extract_function(func_data)
                if func:
                    self.api_data.orphan_functions.append(func)

        # Also parse HTML body if it exists (numpydoc format)
        if 'body' in data:
            self._parse_api_doc(data, file_path)

    def _parse_api_doc(self, data: Dict[str, Any], file_path: Path):
        """Parse an API documentation file.

        Args:
            data: JSON data from API doc
            file_path: Path to the source file
        """
        # Extract from HTML body
        body = data.get('body', '')
        if not body:
            return

        soup = BeautifulSoup(body, 'html.parser')

        # Find all class/function definitions in the HTML
        # Look for dl elements with class "py class", "py function", etc.
        for dl in soup.find_all('dl'):
            classes = dl.get('class', [])

            if 'py' in classes and 'class' in classes:
                # This is a class definition
                cls = self._extract_class_from_html(dl)
                if cls:
                    self.api_data.orphan_classes.append(cls)

            elif 'py' in classes and 'function' in classes:
                # This is a function definition
                func = self._extract_function_from_html(dl)
                if func:
                    self.api_data.orphan_functions.append(func)

            elif 'py' in classes and 'method' in classes:
                # Standalone method (unusual but possible)
                pass

    def _extract_module(self, module_data: Dict[str, Any], name: str) -> Optional[SphinxModule]:
        """Extract module information.

        Args:
            module_data: Module data from JSON
            name: Module name

        Returns:
            SphinxModule object or None
        """
        if not self.include_private and name.startswith('_'):
            return None

        module = SphinxModule(
            name=name.split('.')[-1],
            qualified_name=name,
            docstring=module_data.get('docstring', ''),
            source_file=module_data.get('source_file'),
            is_package=module_data.get('is_package', False)
        )

        # Extract functions
        for func_data in module_data.get('functions', []):
            func = self._extract_function(func_data)
            if func:
                module.functions.append(func)

        # Extract classes
        for class_data in module_data.get('classes', []):
            cls = self._extract_class(class_data)
            if cls:
                module.classes.append(cls)

        # Extract attributes
        for attr_data in module_data.get('attributes', []):
            attr = self._extract_attribute(attr_data)
            if attr:
                module.attributes.append(attr)

        return module

    def _extract_class(self, class_data: Dict[str, Any]) -> Optional[SphinxClass]:
        """Extract class information.

        Args:
            class_data: Class data from JSON

        Returns:
            SphinxClass object or None
        """
        name = class_data.get('name', '')
        if not name:
            return None

        if not self.include_private and name.startswith('_'):
            return None

        cls = SphinxClass(
            name=name,
            qualified_name=class_data.get('qualified_name', name),
            bases=class_data.get('bases', []),
            docstring=class_data.get('docstring', ''),
            is_exception=class_data.get('is_exception', False),
            is_abstract=class_data.get('is_abstract', False),
            source_file=class_data.get('source_file'),
            source_line=class_data.get('source_line'),
            decorators=class_data.get('decorators', []),
            metaclass=class_data.get('metaclass')
        )

        # Extract methods
        for method_data in class_data.get('methods', []):
            method = self._extract_method(method_data)
            if method:
                cls.methods.append(method)

        # Extract attributes
        for attr_data in class_data.get('attributes', []):
            attr = self._extract_attribute(attr_data)
            if attr:
                cls.attributes.append(attr)

        return cls

    def _extract_function(self, func_data: Dict[str, Any]) -> Optional[SphinxFunction]:
        """Extract function information.

        Args:
            func_data: Function data from JSON

        Returns:
            SphinxFunction object or None
        """
        name = func_data.get('name', '')
        if not name:
            return None

        if not self.include_private and name.startswith('_'):
            return None

        func = SphinxFunction(
            name=name,
            qualified_name=func_data.get('qualified_name', name),
            signature=func_data.get('signature'),
            docstring=func_data.get('docstring', ''),
            decorators=func_data.get('decorators', []),
            source_file=func_data.get('source_file'),
            source_line=func_data.get('source_line'),
            is_async=func_data.get('is_async', False)
        )

        # Extract parameters
        for param_data in func_data.get('parameters', []):
            param = self._extract_parameter(param_data)
            if param:
                func.parameters.append(param)

        # Extract return info
        if 'returns' in func_data:
            func.returns = self._extract_return(func_data['returns'])

        return func

    def _extract_method(self, method_data: Dict[str, Any]) -> Optional[SphinxMethod]:
        """Extract method information.

        Args:
            method_data: Method data from JSON

        Returns:
            SphinxMethod object or None
        """
        name = method_data.get('name', '')
        if not name:
            return None

        # Check for special methods
        if not self.include_private and name.startswith('_') and not name.startswith('__'):
            return None

        method = SphinxMethod(
            name=name,
            signature=method_data.get('signature'),
            docstring=method_data.get('docstring', ''),
            is_static=method_data.get('is_static', False),
            is_classmethod=method_data.get('is_classmethod', False),
            is_property=method_data.get('is_property', False),
            is_abstract=method_data.get('is_abstract', False),
            decorators=method_data.get('decorators', []),
            source_file=method_data.get('source_file'),
            source_line=method_data.get('source_line'),
            inherited=method_data.get('inherited', False)
        )

        # Extract parameters
        for param_data in method_data.get('parameters', []):
            param = self._extract_parameter(param_data)
            if param:
                method.parameters.append(param)

        # Extract return info
        if 'returns' in method_data:
            method.returns = self._extract_return(method_data['returns'])

        return method

    def _extract_parameter(self, param_data: Union[Dict[str, Any], str]) -> Optional[SphinxParameter]:
        """Extract parameter information.

        Args:
            param_data: Parameter data from JSON

        Returns:
            SphinxParameter object or None
        """
        if isinstance(param_data, str):
            # Simple parameter name
            return SphinxParameter(name=param_data)

        return SphinxParameter(
            name=param_data.get('name', ''),
            type=param_data.get('type'),
            description=param_data.get('description'),
            default=param_data.get('default'),
            optional=param_data.get('optional', False)
        )

    def _extract_attribute(self, attr_data: Dict[str, Any]) -> Optional[SphinxAttribute]:
        """Extract attribute information.

        Args:
            attr_data: Attribute data from JSON

        Returns:
            SphinxAttribute object or None
        """
        name = attr_data.get('name', '')
        if not name:
            return None

        if not self.include_private and name.startswith('_'):
            return None

        return SphinxAttribute(
            name=name,
            type=attr_data.get('type'),
            description=attr_data.get('description'),
            value=attr_data.get('value'),
            inherited=attr_data.get('inherited', False)
        )

    def _extract_return(self, return_data: Dict[str, Any]) -> SphinxReturn:
        """Extract return information.

        Args:
            return_data: Return data from JSON

        Returns:
            SphinxReturn object
        """
        return SphinxReturn(
            type=return_data.get('type'),
            description=return_data.get('description')
        )

    def _parse_toc_structure(self, toc_data: Any):
        """Parse table of contents structure.

        Args:
            toc_data: TOC data from JSON
        """
        # Implementation depends on specific Sphinx output format
        pass

    def _extract_class_from_html(self, dl_element: Any) -> Optional[SphinxClass]:
        """Extract class information from HTML dl element.

        Args:
            dl_element: BeautifulSoup dl element with class definition

        Returns:
            SphinxClass object or None
        """
        # Find the dt with class signature
        dt = dl_element.find('dt')
        if not dt:
            return None

        # Extract class name from id or sig-name
        class_name = None
        sig_name = dt.find('span', class_='sig-name')
        if sig_name:
            class_name = sig_name.get_text(strip=True)
        elif dt.get('id'):
            # Extract from id like "sample_library.core.DataProcessor"
            class_name = dt.get('id').split('.')[-1]

        if not class_name or (not self.include_private and class_name.startswith('_')):
            return None

        # Extract qualified name
        qualified_name = dt.get('id', class_name)

        # Extract base classes
        bases = []
        sig_base = dt.find('span', class_='sig-paren')
        if sig_base:
            # Find bases between parentheses
            base_text = dt.get_text()
            import re
            base_match = re.search(r'\((.*?)\)', base_text)
            if base_match:
                bases = [b.strip() for b in base_match.group(1).split(',') if b.strip()]

        # Find the dd with description
        dd = dl_element.find('dd')
        if not dd:
            return None

        # Extract docstring (first paragraph)
        docstring = ''
        first_p = dd.find('p')
        if first_p:
            docstring = first_p.get_text(strip=True)

        # Create class object
        cls = SphinxClass(
            name=class_name,
            qualified_name=qualified_name,
            bases=bases,
            docstring=docstring
        )

        # Parse numpydoc sections from the HTML
        dd_html = str(dd)

        # Extract Parameters (for __init__)
        params = NumpyDocParser.extract_parameters(dd_html)
        if params:
            # Add to __init__ method if it exists or create one
            init_method = next((m for m in cls.methods if m.name == '__init__'), None)
            if not init_method:
                init_method = SphinxMethod(name='__init__', parameters=params)
                cls.methods.append(init_method)
            else:
                init_method.parameters = params

        # Extract Attributes
        attrs = NumpyDocParser.extract_attributes(dd_html)
        cls.attributes.extend(attrs)

        # Extract method summaries
        method_summaries = NumpyDocParser.extract_method_summaries(dd_html)

        # Find all methods in nested dl elements
        for method_dl in dd.find_all('dl', class_='py'):
            if 'method' in method_dl.get('class', []):
                method = self._extract_method_from_html(method_dl)
                if method:
                    # Add summary from method table if available
                    if method.name in method_summaries:
                        method.summary = method_summaries[method.name]
                    cls.methods.append(method)

        # Extract Notes, Examples, See Also sections
        notes = NumpyDocParser.extract_section(dd_html, 'Notes')
        if notes:
            cls.notes, cls.notes_html = notes

        examples = NumpyDocParser.extract_section(dd_html, 'Examples')
        if examples:
            cls.examples, cls.examples_html = examples

        see_also = NumpyDocParser.extract_section(dd_html, 'See Also')
        if see_also:
            cls.see_also, cls.see_also_html = see_also

        return cls

    def _extract_function_from_html(self, dl_element: Any) -> Optional[SphinxFunction]:
        """Extract function information from HTML dl element.

        Args:
            dl_element: BeautifulSoup dl element with function definition

        Returns:
            SphinxFunction object or None
        """
        # Similar to class extraction but for functions
        dt = dl_element.find('dt')
        if not dt:
            return None

        # Extract function name
        func_name = None
        sig_name = dt.find('span', class_='sig-name')
        if sig_name:
            func_name = sig_name.get_text(strip=True)
        elif dt.get('id'):
            func_name = dt.get('id').split('.')[-1]

        if not func_name or (not self.include_private and func_name.startswith('_')):
            return None

        qualified_name = dt.get('id', func_name)

        # Find dd with description
        dd = dl_element.find('dd')
        if not dd:
            return None

        docstring = ''
        first_p = dd.find('p')
        if first_p:
            docstring = first_p.get_text(strip=True)

        func = SphinxFunction(
            name=func_name,
            qualified_name=qualified_name,
            docstring=docstring
        )

        # Parse numpydoc sections
        dd_html = str(dd)

        # Extract Parameters
        params = NumpyDocParser.extract_parameters(dd_html)
        func.parameters = params

        # Extract Notes, Examples, See Also
        notes = NumpyDocParser.extract_section(dd_html, 'Notes')
        if notes:
            func.notes, func.notes_html = notes

        examples = NumpyDocParser.extract_section(dd_html, 'Examples')
        if examples:
            func.examples, func.examples_html = examples

        see_also = NumpyDocParser.extract_section(dd_html, 'See Also')
        if see_also:
            func.see_also, func.see_also_html = see_also

        return func

    def _extract_method_from_html(self, dl_element: Any) -> Optional[SphinxMethod]:
        """Extract method information from HTML dl element.

        Args:
            dl_element: BeautifulSoup dl element with method definition

        Returns:
            SphinxMethod object or None
        """
        dt = dl_element.find('dt')
        if not dt:
            return None

        # Extract method name
        method_name = None
        sig_name = dt.find('span', class_='sig-name')
        if sig_name:
            method_name = sig_name.get_text(strip=True)
        elif dt.get('id'):
            method_name = dt.get('id').split('.')[-1]

        if not method_name or (not self.include_private and method_name.startswith('_') and method_name != '__init__'):
            return None

        # Find dd with description
        dd = dl_element.find('dd')
        if not dd:
            return None

        docstring = ''
        first_p = dd.find('p')
        if first_p:
            docstring = first_p.get_text(strip=True)

        method = SphinxMethod(
            name=method_name,
            docstring=docstring
        )

        # Parse numpydoc sections
        dd_html = str(dd)

        # Extract Parameters
        params = NumpyDocParser.extract_parameters(dd_html)
        method.parameters = params

        return method

    def _build_cross_references(self):
        """Build cross-reference index."""
        # Build index of all entities
        for module in self.api_data.modules:
            self.api_data.index[module.name] = module.qualified_name

            for cls in module.classes:
                self.api_data.index[cls.name] = cls.qualified_name

                for method in cls.methods:
                    full_name = f"{cls.qualified_name}.{method.name}"
                    self.api_data.index[method.name] = full_name

            for func in module.functions:
                self.api_data.index[func.name] = func.qualified_name

        # Build cross-reference relationships
        for module in self.api_data.modules:
            for cls in module.classes:
                # Track base class relationships
                for base in cls.bases:
                    # Track all base class relationships, even for external classes
                    refs = self.api_data.cross_references.get(base, [])
                    refs.append(cls.qualified_name)
                    self.api_data.cross_references[base] = refs
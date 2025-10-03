"""Transform Sphinx data to Docusaurus format."""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field

from ..parser.models import (
    APIData,
    SphinxModule,
    SphinxClass,
    SphinxFunction,
    SphinxMethod,
    SphinxParameter,
    SphinxAttribute
)


@dataclass
class DocusaurusPage:
    """Represents a Docusaurus documentation page."""
    id: str
    title: str
    slug: str
    content: str
    sidebar_label: Optional[str] = None
    sidebar_position: Optional[int] = None
    custom_edit_url: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DocusaurusData:
    """Container for all Docusaurus documentation data."""
    pages: List[DocusaurusPage] = field(default_factory=list)
    sidebar: Dict[str, Any] = field(default_factory=dict)
    category_metadata: Dict[str, Dict[str, Any]] = field(default_factory=dict)


class DocusaurusTransformer:
    """Transform Sphinx API data to Docusaurus format."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize the transformer.

        Args:
            config: Optional configuration dictionary
        """
        self.config = config or {}
        self.theme_config = self.config.get('theme', {})
        self.transform_config = self.config.get('transform', {})
        self.group_by = self.theme_config.get('group_by', 'module')
        self.show_source = self.theme_config.get('show_source', True)
        self.flatten_modules = self.transform_config.get('flatten_modules', False)
        self.include_inherited = self.transform_config.get('include_inherited', True)

    def transform(self, api_data: APIData) -> DocusaurusData:
        """Transform Sphinx API data to Docusaurus format.

        Args:
            api_data: Parsed API data from Sphinx

        Returns:
            DocusaurusData object ready for generation
        """
        docusaurus_data = DocusaurusData()

        # Transform based on grouping strategy
        if self.group_by == 'module':
            self._transform_by_module(api_data, docusaurus_data)
        elif self.group_by == 'class':
            self._transform_by_class(api_data, docusaurus_data)
        else:
            self._transform_flat(api_data, docusaurus_data)

        # Build sidebar structure
        self._build_sidebar(docusaurus_data)

        return docusaurus_data

    def _transform_by_module(self, api_data: APIData, doc_data: DocusaurusData):
        """Transform data grouped by module.

        Args:
            api_data: Source API data
            doc_data: Target Docusaurus data
        """
        # Handle modules with classes
        for module in api_data.modules:
            # Create module overview page
            module_page = self._create_module_page(module)
            doc_data.pages.append(module_page)

            # Create pages for classes in module
            for cls in module.classes:
                class_page = self._create_class_page(cls, module)
                doc_data.pages.append(class_page)

            # Create pages for standalone functions if significant
            if len(module.functions) > 10:  # Threshold for separate page
                functions_page = self._create_functions_page(module)
                doc_data.pages.append(functions_page)

        # Handle orphan classes (classes not in modules)
        for cls in api_data.orphan_classes:
            # Extract module from qualified name
            module_name = '.'.join(cls.qualified_name.split('.')[:-1]) if '.' in cls.qualified_name else 'root'

            # Create a minimal module object for the class
            from ..parser.models import SphinxModule
            pseudo_module = SphinxModule(
                name=module_name.split('.')[-1],
                qualified_name=module_name
            )

            class_page = self._create_class_page(cls, pseudo_module)
            doc_data.pages.append(class_page)

        # Handle orphan functions
        if api_data.orphan_functions:
            from ..parser.models import SphinxModule
            pseudo_module = SphinxModule(name='functions', qualified_name='functions')
            pseudo_module.functions = api_data.orphan_functions
            functions_page = self._create_functions_page(pseudo_module)
            doc_data.pages.append(functions_page)

    def _transform_by_class(self, api_data: APIData, doc_data: DocusaurusData):
        """Transform data grouped by class.

        Args:
            api_data: Source API data
            doc_data: Target Docusaurus data
        """
        # Create index page
        index_page = self._create_index_page(api_data)
        doc_data.pages.append(index_page)

        # Create page for each class
        for module in api_data.modules:
            for cls in module.classes:
                class_page = self._create_detailed_class_page(cls, module)
                doc_data.pages.append(class_page)

        # Create pages for module functions
        for module in api_data.modules:
            if module.functions:
                functions_page = self._create_functions_page(module)
                doc_data.pages.append(functions_page)

    def _transform_flat(self, api_data: APIData, doc_data: DocusaurusData):
        """Transform data in flat structure.

        Args:
            api_data: Source API data
            doc_data: Target Docusaurus data
        """
        # Create single page with all documentation
        all_api_page = self._create_complete_api_page(api_data)
        doc_data.pages.append(all_api_page)

    def _create_module_page(self, module: SphinxModule) -> DocusaurusPage:
        """Create a documentation page for a module.

        Args:
            module: Module to document

        Returns:
            DocusaurusPage object
        """
        content_parts = []

        # Add module docstring
        if module.docstring:
            content_parts.append(self._format_docstring(module.docstring))
            content_parts.append('')

        # Add module attributes
        if module.attributes:
            content_parts.append('## Module Attributes\n')
            for attr in module.attributes:
                content_parts.append(self._format_attribute(attr))
            content_parts.append('')

        # Add classes overview
        if module.classes:
            content_parts.append('## Classes\n')
            for cls in module.classes:
                content_parts.append(self._format_class_summary(cls))
            content_parts.append('')

        # Add functions
        if module.functions and len(module.functions) <= 10:
            content_parts.append('## Functions\n')
            for func in module.functions:
                content_parts.append(self._format_function(func))
            content_parts.append('')

        # Add submodules
        if module.submodules:
            content_parts.append('## Submodules\n')
            for submodule in module.submodules:
                content_parts.append(f'- [{submodule.name}](./{submodule.name})')
            content_parts.append('')

        return DocusaurusPage(
            id=module.qualified_name.replace('.', '-'),
            title=f'{module.name} Module',
            slug=f'/api/{module.qualified_name.replace(".", "/")}',
            content='\n'.join(content_parts),
            sidebar_label=module.name,
            tags=['module', 'api']
        )

    def _create_class_page(self, cls: SphinxClass, module: SphinxModule) -> DocusaurusPage:
        """Create a documentation page for a class with nested structure.

        Args:
            cls: Class to document
            module: Parent module

        Returns:
            DocusaurusPage object
        """
        content_parts = []

        # Add class signature
        content_parts.append(f'# {cls.name}\n')
        content_parts.append(self._format_class_signature(cls))
        content_parts.append('')

        # Add class docstring
        if cls.docstring:
            content_parts.append(self._format_docstring(cls.docstring))
            content_parts.append('')

        # Add inheritance diagram if applicable
        if cls.bases:
            content_parts.append('## Inheritance\n')
            content_parts.append(self._format_inheritance(cls))
            content_parts.append('')

        # Add __init__ parameters if present (numpydoc style)
        init_method = next((m for m in cls.methods if m.name == '__init__'), None)
        if init_method and init_method.parameters:
            content_parts.append('## Parameters\n')
            content_parts.append(self._format_parameters_table(init_method.parameters))
            content_parts.append('')

        # Add attributes table (numpydoc style)
        if cls.attributes:
            content_parts.append('## Attributes\n')
            content_parts.append(self._format_attributes_table(cls.attributes))
            content_parts.append('')

        # Add methods summary table (numpydoc style)
        if cls.methods:
            non_init_methods = [m for m in cls.methods if m.name != '__init__']
            if non_init_methods:
                content_parts.append('## Methods\n')
                content_parts.append(self._format_methods_summary_table(non_init_methods))
                content_parts.append('')

        # Add See Also section if present
        if cls.see_also:
            content_parts.append('## See Also\n')
            content_parts.append(cls.see_also)
            content_parts.append('')

        # Add Notes section if present
        if cls.notes:
            content_parts.append('## Notes\n')
            content_parts.append(cls.notes)
            content_parts.append('')

        # Add Examples section if present
        if cls.examples:
            content_parts.append('## Examples\n')
            content_parts.append(self._format_examples(cls.examples))
            content_parts.append('')

        # Add detailed method documentation
        if cls.methods:
            content_parts.append('## Method Details\n')
            for method in cls.methods:
                if self.include_inherited or not method.inherited:
                    content_parts.append(self._format_method_detailed(method))
            content_parts.append('')

        return DocusaurusPage(
            id=f'{module.qualified_name}-{cls.name}'.replace('.', '-'),
            title=cls.name,
            slug=f'/api/{module.qualified_name.replace(".", "/")}/{cls.name}',
            content='\n'.join(content_parts),
            sidebar_label=cls.name,
            tags=['class', 'api', module.name]
        )

    def _create_functions_page(self, module: SphinxModule) -> DocusaurusPage:
        """Create a page for module functions.

        Args:
            module: Module containing functions

        Returns:
            DocusaurusPage object
        """
        content_parts = [f'# {module.name} Functions\n']

        for func in module.functions:
            content_parts.append(self._format_function(func))
            content_parts.append('')

        return DocusaurusPage(
            id=f'{module.qualified_name}-functions'.replace('.', '-'),
            title=f'{module.name} Functions',
            slug=f'/api/{module.qualified_name.replace(".", "/")}/functions',
            content='\n'.join(content_parts),
            sidebar_label='Functions',
            tags=['functions', 'api', module.name]
        )

    def _create_detailed_class_page(self, cls: SphinxClass, module: SphinxModule) -> DocusaurusPage:
        """Create a detailed class documentation page.

        Args:
            cls: Class to document
            module: Parent module

        Returns:
            DocusaurusPage object
        """
        # Similar to _create_class_page but with more detail
        return self._create_class_page(cls, module)

    def _create_index_page(self, api_data: APIData) -> DocusaurusPage:
        """Create an index page for all API documentation.

        Args:
            api_data: All API data

        Returns:
            DocusaurusPage object
        """
        content_parts = ['# API Reference\n']
        content_parts.append('## Modules\n')

        for module in api_data.modules:
            content_parts.append(f'### [{module.name}](./{module.name})')
            if module.docstring:
                # First line of docstring as summary
                summary = module.docstring.split('\n')[0]
                content_parts.append(f'{summary}\n')

        return DocusaurusPage(
            id='api-index',
            title='API Reference',
            slug='/api',
            content='\n'.join(content_parts),
            sidebar_label='Overview',
            sidebar_position=1,
            tags=['api', 'index']
        )

    def _create_complete_api_page(self, api_data: APIData) -> DocusaurusPage:
        """Create a single page with all API documentation.

        Args:
            api_data: All API data

        Returns:
            DocusaurusPage object
        """
        content_parts = ['# Complete API Reference\n']

        for module in api_data.modules:
            content_parts.append(f'## {module.name}\n')
            if module.docstring:
                content_parts.append(self._format_docstring(module.docstring))

            for cls in module.classes:
                content_parts.append(f'### {cls.name}\n')
                content_parts.append(self._format_class_signature(cls))
                if cls.docstring:
                    content_parts.append(self._format_docstring(cls.docstring))

            for func in module.functions:
                content_parts.append(f'### {func.name}\n')
                content_parts.append(self._format_function_signature(func))

        return DocusaurusPage(
            id='complete-api',
            title='API Reference',
            slug='/api/complete',
            content='\n'.join(content_parts),
            tags=['api', 'complete']
        )

    def _format_docstring(self, docstring: str) -> str:
        """Format a docstring for Docusaurus.

        Args:
            docstring: Raw docstring text

        Returns:
            Formatted docstring
        """
        # Clean up docstring formatting
        lines = docstring.strip().split('\n')
        formatted_lines = []

        for line in lines:
            # Handle special docstring sections
            if line.strip().startswith(':param'):
                # Convert to parameter documentation
                continue
            elif line.strip().startswith(':return'):
                # Convert to return documentation
                continue
            else:
                formatted_lines.append(line)

        return '\n'.join(formatted_lines)

    def _format_class_signature(self, cls: SphinxClass) -> str:
        """Format a class signature.

        Args:
            cls: Class to format

        Returns:
            Formatted signature
        """
        parts = ['```python']

        # Add decorators
        for decorator in cls.decorators:
            parts.append(f'@{decorator}')

        # Build class declaration
        class_decl = f'class {cls.name}'
        if cls.bases:
            class_decl += f'({", ".join(cls.bases)})'
        else:
            class_decl += ':'

        parts.append(class_decl)
        parts.append('```')

        return '\n'.join(parts)

    def _format_function_signature(self, func: SphinxFunction) -> str:
        """Format a function signature.

        Args:
            func: Function to format

        Returns:
            Formatted signature
        """
        parts = ['```python']

        # Add decorators
        for decorator in func.decorators:
            parts.append(f'@{decorator}')

        # Build function declaration
        if func.signature:
            parts.append(f'def {func.name}{func.signature}')
        else:
            parts.append(f'def {func.name}()')

        parts.append('```')

        return '\n'.join(parts)

    def _format_class_summary(self, cls: SphinxClass) -> str:
        """Format a class summary for overview pages.

        Args:
            cls: Class to summarize

        Returns:
            Formatted summary
        """
        summary = f'### [{cls.name}](./{cls.name})\n'

        if cls.docstring:
            # Get first line of docstring
            first_line = cls.docstring.split('\n')[0]
            summary += f'{first_line}\n'

        return summary

    def _format_function(self, func: SphinxFunction) -> str:
        """Format complete function documentation.

        Args:
            func: Function to document

        Returns:
            Formatted documentation
        """
        parts = [f'### {func.name}\n']
        parts.append(self._format_function_signature(func))

        if func.docstring:
            parts.append('')
            parts.append(self._format_docstring(func.docstring))

        if func.parameters:
            parts.append('')
            parts.append('**Parameters:**')
            for param in func.parameters:
                parts.append(self._format_parameter(param))

        if func.returns:
            parts.append('')
            parts.append('**Returns:**')
            parts.append(self._format_return(func.returns))

        return '\n'.join(parts)

    def _format_method(self, method: SphinxMethod) -> str:
        """Format method documentation.

        Args:
            method: Method to document

        Returns:
            Formatted documentation
        """
        parts = [f'### {method.name}\n']

        # Format signature
        parts.append('```python')
        for decorator in method.decorators:
            parts.append(f'@{decorator}')
        if method.signature:
            parts.append(f'{method.name}{method.signature}')
        else:
            parts.append(f'{method.name}()')
        parts.append('```')

        if method.docstring:
            parts.append('')
            parts.append(self._format_docstring(method.docstring))

        return '\n'.join(parts)

    def _format_attribute(self, attr: SphinxAttribute) -> str:
        """Format attribute documentation.

        Args:
            attr: Attribute to document

        Returns:
            Formatted documentation
        """
        parts = [f'### {attr.name}']

        if attr.type:
            parts[0] += f': `{attr.type}`'

        if attr.description:
            parts.append('')
            parts.append(attr.description)

        if attr.value:
            parts.append('')
            parts.append(f'Default: `{attr.value}`')

        return '\n'.join(parts)

    def _format_parameter(self, param: SphinxParameter) -> str:
        """Format parameter documentation.

        Args:
            param: Parameter to document

        Returns:
            Formatted documentation
        """
        param_str = f'- **{param.name}**'

        if param.type:
            param_str += f' (`{param.type}`)'

        if param.description:
            param_str += f': {param.description}'

        if param.default:
            param_str += f' (default: `{param.default}`)'

        return param_str

    def _format_return(self, returns: Any) -> str:
        """Format return value documentation.

        Args:
            returns: Return value info

        Returns:
            Formatted documentation
        """
        if hasattr(returns, 'type') and returns.type:
            ret_str = f'`{returns.type}`'
            if hasattr(returns, 'description') and returns.description:
                ret_str += f' - {returns.description}'
            return ret_str
        return str(returns)

    def _format_inheritance(self, cls: SphinxClass) -> str:
        """Format inheritance information.

        Args:
            cls: Class with inheritance

        Returns:
            Formatted inheritance tree
        """
        parts = ['```']
        parts.append(cls.name)
        for base in cls.bases:
            parts.append(f'  └── {base}')
        parts.append('```')
        return '\n'.join(parts)

    def _build_sidebar(self, doc_data: DocusaurusData):
        """Build sidebar configuration.

        Args:
            doc_data: Docusaurus data to build sidebar for
        """
        sidebar_items = []

        # Group pages by category
        categories = {}
        for page in doc_data.pages:
            # Extract category from slug or tags
            if 'module' in page.tags:
                category = 'Modules'
            elif 'class' in page.tags:
                category = 'Classes'
            elif 'functions' in page.tags:
                category = 'Functions'
            else:
                category = 'API'

            if category not in categories:
                categories[category] = []

            categories[category].append({
                'type': 'doc',
                'id': page.id,
                'label': page.sidebar_label or page.title
            })

        # Build sidebar structure
        for category, items in categories.items():
            sidebar_items.append({
                'type': 'category',
                'label': category,
                'items': items
            })

        doc_data.sidebar = {
            'apiSidebar': sidebar_items
        }

    def _format_parameters_table(self, parameters: List[SphinxParameter]) -> str:
        """Format parameters as a table (numpydoc style).

        Args:
            parameters: List of parameters

        Returns:
            Formatted markdown table
        """
        if not parameters:
            return ''

        parts = ['| Parameter | Type | Description |', '|-----------|------|-------------|']

        for param in parameters:
            name = f'**{param.name}**'
            if param.default:
                name += f' = `{param.default}`'

            param_type = param.type or 'Any'
            description = param.description or ''

            parts.append(f'| {name} | `{param_type}` | {description} |')

        return '\n'.join(parts)

    def _format_attributes_table(self, attributes: List[SphinxAttribute]) -> str:
        """Format attributes as a table (numpydoc style).

        Args:
            attributes: List of attributes

        Returns:
            Formatted markdown table
        """
        if not attributes:
            return ''

        parts = ['| Attribute | Type | Description |', '|-----------|------|-------------|']

        for attr in attributes:
            name = f'**{attr.name}**'
            attr_type = attr.type or 'Any'
            description = attr.description or ''

            parts.append(f'| {name} | `{attr_type}` | {description} |')

        return '\n'.join(parts)

    def _format_methods_summary_table(self, methods: List[SphinxMethod]) -> str:
        """Format methods as a summary table (numpydoc style).

        Args:
            methods: List of methods

        Returns:
            Formatted markdown table
        """
        if not methods:
            return ''

        parts = ['| Method | Description |', '|--------|-------------|']

        for method in methods:
            # Create link to detailed method docs
            method_link = f'[**{method.name}**](#{method.name.lower()})'

            # Use summary if available, otherwise first line of docstring
            description = method.summary or ''
            if not description and method.docstring:
                description = method.docstring.split('\n')[0]

            parts.append(f'| {method_link} | {description} |')

        return '\n'.join(parts)

    def _format_method_detailed(self, method: SphinxMethod) -> str:
        """Format detailed method documentation.

        Args:
            method: Method to document

        Returns:
            Formatted documentation
        """
        parts = [f'### {method.name}\n']

        # Format signature
        parts.append('```python')
        if method.signature:
            parts.append(f'def {method.name}{method.signature}')
        else:
            params_str = ', '.join([p.name for p in method.parameters])
            parts.append(f'def {method.name}({params_str})')
        parts.append('```\n')

        # Add docstring
        if method.docstring:
            parts.append(self._format_docstring(method.docstring))
            parts.append('')

        # Add parameters table
        if method.parameters:
            parts.append('**Parameters:**\n')
            parts.append(self._format_parameters_table(method.parameters))
            parts.append('')

        # Add returns info
        if method.returns:
            parts.append('**Returns:**\n')
            parts.append(self._format_return(method.returns))
            parts.append('')

        return '\n'.join(parts)

    def _format_examples(self, examples: str) -> str:
        """Format examples section for Docusaurus.

        Args:
            examples: Examples text (may contain doctest code)

        Returns:
            Formatted examples
        """
        if not examples:
            return ''

        # Wrap in code blocks if not already
        if '```' not in examples:
            # Check if it looks like doctest format (>>> lines)
            if '>>>' in examples:
                return f'```python\n{examples}\n```'
            else:
                return examples

        return examples
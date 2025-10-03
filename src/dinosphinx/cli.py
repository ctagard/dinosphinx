"""Command-line interface for dinosphinx."""

import json
import time
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from .parser import SphinxJSONParser, SphinxApiParser
from .transformer import DocusaurusTransformer
from .generator import MDXGenerator, ApiJsonGenerator, ApiMdxGenerator

console = Console()


@click.group()
@click.version_option()
def cli():
    """Convert Sphinx API documentation to Docusaurus format."""
    pass


@cli.command()
@click.argument('source', type=click.Path(exists=True, path_type=Path))
@click.argument('output', type=click.Path(path_type=Path))
@click.option('--config', '-c', type=click.Path(exists=True, path_type=Path),
              help='Path to configuration file')
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose output')
@click.option('--clean', is_flag=True, help='Clean output directory before conversion')
def convert(source: Path, output: Path, config: Optional[Path], verbose: bool, clean: bool):
    """Convert Sphinx JSON output to Docusaurus format.

    SOURCE: Path to Sphinx JSON build directory
    OUTPUT: Path to Docusaurus documentation directory
    """
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        # Load configuration
        task_config = progress.add_task("Loading configuration...", total=None)
        config_data = {}
        if config:
            with open(config, 'r') as f:
                config_data = json.load(f)
        progress.update(task_config, completed=True)

        # Clean output directory if requested
        if clean and output.exists():
            task_clean = progress.add_task("Cleaning output directory...", total=None)
            import shutil
            shutil.rmtree(output)
            progress.update(task_clean, completed=True)

        # Create output directory
        output.mkdir(parents=True, exist_ok=True)

        # Parse Sphinx JSON
        task_parse = progress.add_task("Parsing Sphinx JSON...", total=None)
        parser = SphinxJSONParser(source, config=config_data)
        api_data = parser.parse()
        progress.update(task_parse, completed=True)

        # Transform to Docusaurus format
        task_transform = progress.add_task("Transforming data...", total=None)
        transformer = DocusaurusTransformer(config=config_data)
        docusaurus_data = transformer.transform(api_data)
        progress.update(task_transform, completed=True)

        # Generate MDX files
        task_generate = progress.add_task("Generating MDX files...", total=None)
        generator = MDXGenerator(output, config=config_data)
        generator.generate(docusaurus_data)
        progress.update(task_generate, completed=True)

    console.print(f"[green]✓[/green] Conversion complete! Output written to {output}")


@cli.command()
@click.argument('source', type=click.Path(exists=True, path_type=Path))
@click.option('--output', '-o', type=click.Path(path_type=Path), required=True,
              help='Output directory for Docusaurus files')
@click.option('--config', '-c', type=click.Path(exists=True, path_type=Path),
              help='Path to configuration file')
def watch(source: Path, output: Path, config: Optional[Path]):
    """Watch Sphinx JSON directory for changes and auto-convert.

    SOURCE: Path to Sphinx JSON build directory
    """
    console.print(f"[yellow]👁[/yellow]  Watching {source} for changes...")

    class ConversionHandler(FileSystemEventHandler):
        def on_modified(self, event):
            if event.is_directory:
                return
            if Path(event.src_path).suffix == '.json':
                console.print(f"[blue]↻[/blue] Detected change in {event.src_path}")
                # Trigger conversion
                ctx = click.Context(convert)
                ctx.invoke(convert, source=source, output=output,
                          config=config, verbose=False, clean=False)

    event_handler = ConversionHandler()
    observer = Observer()
    observer.schedule(event_handler, str(source), recursive=True)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        console.print("\n[red]✗[/red] Watch mode stopped")
    observer.join()


@cli.command()
@click.argument('source', type=click.Path(exists=True, path_type=Path))
@click.argument('output', type=click.Path(path_type=Path))
@click.option('--pattern', '-p', default='*.html',
              help='Glob pattern for HTML files (default: *.html)')
@click.option('--include-private', is_flag=True,
              help='Include private members (starting with _)')
@click.option('--per-page', is_flag=True,
              help='Generate separate JSON file for each page')
@click.option('--generate-mdx', is_flag=True,
              help='Generate MDX files for Docusaurus')
@click.option('--mdx-output', type=click.Path(path_type=Path),
              help='Output directory for MDX files (default: same as JSON output)')
@click.option('--json-import-path', default='@site/static/api-data/api.json',
              help='Import path for JSON in MDX files')
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose output')
def parse_html(source: Path, output: Path, pattern: str, include_private: bool,
               per_page: bool, generate_mdx: bool, mdx_output: Optional[Path],
               json_import_path: str, verbose: bool):
    """Parse Sphinx HTML output to PyClass.tsx-compatible JSON.

    SOURCE: Path to Sphinx HTML build directory or single HTML file
    OUTPUT: Path to output directory for JSON files
    """
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        # Parse HTML
        task_parse = progress.add_task("Parsing Sphinx HTML...", total=None)
        parser = SphinxApiParser(include_private=include_private)

        if source.is_file():
            # Parse single file
            bundle_data = parser.parse_html_file(source)
            from .parser.api_models import ApiBundle
            bundle = ApiBundle(pages=[bundle_data])
        else:
            # Parse directory
            bundle = parser.parse_directory(source, pattern=pattern)

        progress.update(task_parse, completed=True)

        if verbose:
            console.print(f"[blue]ℹ[/blue] Found {len(bundle.pages)} page(s)")
            total_items = sum(len(page.items) for page in bundle.pages)
            console.print(f"[blue]ℹ[/blue] Parsed {total_items} API item(s)")

        # Generate JSON
        task_generate = progress.add_task("Generating JSON files...", total=None)
        generator = ApiJsonGenerator(output)

        if per_page:
            generator.generate_per_page(bundle)
        else:
            generator.generate(bundle, filename="api.json")

        progress.update(task_generate, completed=True)

        # Generate MDX files if requested
        if generate_mdx:
            task_mdx = progress.add_task("Generating MDX files...", total=None)
            mdx_dir = mdx_output if mdx_output else output.parent
            mdx_generator = ApiMdxGenerator(mdx_dir, json_import_path=json_import_path)
            mdx_generator.generate(bundle)
            progress.update(task_mdx, completed=True)

    if per_page:
        console.print(f"[green]✓[/green] Generated {len(bundle.pages)} JSON file(s) in {output}")
    else:
        console.print(f"[green]✓[/green] Generated api.json in {output}")

    if generate_mdx:
        mdx_dir = mdx_output if mdx_output else output.parent
        console.print(f"[green]✓[/green] Generated {len(bundle.pages)} MDX file(s) in {mdx_dir}")


@cli.command()
@click.option('--output', '-o', type=click.Path(path_type=Path),
              default=Path('dinosphinx.yaml'),
              help='Output path for configuration file')
def init(output: Path):
    """Initialize a new dinosphinx configuration file."""
    config_template = {
        "source": "./sphinx/_build/json",
        "output": "./docs/api",
        "theme": {
            "style": "minimal",
            "show_source": True,
            "group_by": "module",
            "syntax_theme": "github-dark"
        },
        "exclude": [
            "**/test_*.json",
            "**/internal/**"
        ],
        "transform": {
            "flatten_modules": False,
            "include_private": False,
            "include_inherited": True
        }
    }

    import yaml

    with open(output, 'w') as f:
        yaml.dump(config_template, f, default_flow_style=False)

    console.print(f"[green]✓[/green] Created configuration file at {output}")
    console.print("\nNext steps:")
    console.print("1. Edit the configuration file to match your project")
    console.print("2. Run: dinosphinx convert <source> <output>")
    console.print("\nOr use the new HTML parser:")
    console.print("  dinosphinx parse-html <sphinx-html-dir> <output-dir>")


def main():
    """Main entry point for the CLI."""
    cli()


if __name__ == '__main__':
    main()
"""Tests for the CLI module."""

import json
import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from click.testing import CliRunner

from dinosphinx.cli import cli, convert, init, watch


class TestCLI:
    """Test suite for CLI commands."""

    @pytest.fixture
    def runner(self):
        """Create a CLI test runner."""
        return CliRunner()

    @pytest.fixture
    def mock_parser(self):
        """Create a mock parser."""
        with patch('dinosphinx.cli.SphinxJSONParser') as mock:
            parser_instance = Mock()
            parser_instance.parse.return_value = Mock()  # Mock APIData
            mock.return_value = parser_instance
            yield mock

    @pytest.fixture
    def mock_transformer(self):
        """Create a mock transformer."""
        with patch('dinosphinx.cli.DocusaurusTransformer') as mock:
            transformer_instance = Mock()
            transformer_instance.transform.return_value = Mock()  # Mock DocusaurusData
            mock.return_value = transformer_instance
            yield mock

    @pytest.fixture
    def mock_generator(self):
        """Create a mock generator."""
        with patch('dinosphinx.cli.MDXGenerator') as mock:
            generator_instance = Mock()
            generator_instance.generate.return_value = None
            mock.return_value = generator_instance
            yield mock

    def test_cli_version(self, runner):
        """Test version command."""
        result = runner.invoke(cli, ['--version'])
        assert result.exit_code == 0
        assert 'version' in result.output.lower()

    def test_cli_help(self, runner):
        """Test help command."""
        result = runner.invoke(cli, ['--help'])
        assert result.exit_code == 0
        assert 'Convert Sphinx API documentation' in result.output

    def test_convert_command(
        self, runner, tmp_path, mock_parser, mock_transformer, mock_generator
    ):
        """Test convert command."""
        # Create source directory
        source_dir = tmp_path / "source"
        source_dir.mkdir()
        (source_dir / "test.json").write_text('{}')

        # Create output directory
        output_dir = tmp_path / "output"

        # Run convert command
        result = runner.invoke(convert, [
            str(source_dir),
            str(output_dir)
        ])

        assert result.exit_code == 0
        assert "Conversion complete!" in result.output
        assert output_dir.exists()

        # Verify mock calls
        mock_parser.assert_called_once()
        mock_transformer.assert_called_once()
        mock_generator.assert_called_once()

    def test_convert_with_config(
        self, runner, tmp_path, mock_parser, mock_transformer, mock_generator
    ):
        """Test convert command with configuration file."""
        # Create config file
        config_file = tmp_path / "config.json"
        config_data = {"theme": {"style": "detailed"}}
        config_file.write_text(json.dumps(config_data))

        # Create source and output directories
        source_dir = tmp_path / "source"
        source_dir.mkdir()
        output_dir = tmp_path / "output"

        # Run convert with config
        result = runner.invoke(convert, [
            str(source_dir),
            str(output_dir),
            '--config', str(config_file)
        ])

        assert result.exit_code == 0

        # Verify config was passed to components
        parser_call = mock_parser.call_args
        assert parser_call[1]['config'] == config_data

    def test_convert_with_clean(
        self, runner, tmp_path, mock_parser, mock_transformer, mock_generator
    ):
        """Test convert command with clean option."""
        # Create source directory
        source_dir = tmp_path / "source"
        source_dir.mkdir()

        # Create existing output directory with file
        output_dir = tmp_path / "output"
        output_dir.mkdir()
        (output_dir / "existing.txt").write_text("existing content")

        # Run convert with clean
        result = runner.invoke(convert, [
            str(source_dir),
            str(output_dir),
            '--clean'
        ])

        assert result.exit_code == 0
        # Output directory should be recreated (empty)
        assert output_dir.exists()
        assert not (output_dir / "existing.txt").exists()

    def test_convert_nonexistent_source(self, runner, tmp_path):
        """Test convert with nonexistent source directory."""
        source_dir = tmp_path / "nonexistent"
        output_dir = tmp_path / "output"

        result = runner.invoke(convert, [
            str(source_dir),
            str(output_dir)
        ])

        assert result.exit_code != 0

    def test_init_command(self, runner, tmp_path):
        """Test init command."""
        config_file = tmp_path / "dinosphinx.yaml"

        result = runner.invoke(init, ['--output', str(config_file)])

        assert result.exit_code == 0
        assert "Created configuration file" in result.output
        assert config_file.exists()

        # Verify config content
        import yaml
        with open(config_file) as f:
            config = yaml.safe_load(f)

        assert "source" in config
        assert "output" in config
        assert "theme" in config
        assert "exclude" in config
        assert "transform" in config

    def test_init_default_output(self, runner):
        """Test init command with default output."""
        with runner.isolated_filesystem():
            result = runner.invoke(init)

            assert result.exit_code == 0
            assert Path("dinosphinx.yaml").exists()

    @patch('dinosphinx.cli.Observer')
    @patch('dinosphinx.cli.time.sleep')
    def test_watch_command(
        self, mock_sleep, mock_observer_class, runner, tmp_path,
        mock_parser, mock_transformer, mock_generator
    ):
        """Test watch command."""
        # Setup
        source_dir = tmp_path / "source"
        source_dir.mkdir()
        output_dir = tmp_path / "output"
        output_dir.mkdir()

        # Mock observer
        mock_observer = Mock()
        mock_observer_class.return_value = mock_observer

        # Simulate KeyboardInterrupt after first iteration
        mock_sleep.side_effect = KeyboardInterrupt()

        # Run watch command
        result = runner.invoke(watch, [
            str(source_dir),
            '--output', str(output_dir)
        ])

        # Watch should handle KeyboardInterrupt gracefully
        assert "Watch mode stopped" in result.output

        # Verify observer was set up
        mock_observer.schedule.assert_called_once()
        mock_observer.start.assert_called_once()
        mock_observer.stop.assert_called_once()

    @patch('dinosphinx.cli.Observer')
    def test_watch_file_change(
        self, mock_observer_class, runner, tmp_path,
        mock_parser, mock_transformer, mock_generator
    ):
        """Test watch command handling file changes."""
        from watchdog.events import FileModifiedEvent

        source_dir = tmp_path / "source"
        source_dir.mkdir()
        output_dir = tmp_path / "output"
        output_dir.mkdir()

        # Create a JSON file
        json_file = source_dir / "test.json"
        json_file.write_text('{}')

        # Mock observer
        mock_observer = Mock()
        mock_observer_class.return_value = mock_observer

        # Capture the event handler
        handler = None
        def capture_handler(h, *args, **kwargs):
            nonlocal handler
            handler = h
        mock_observer.schedule.side_effect = capture_handler

        # Start watch (will be interrupted)
        with patch('dinosphinx.cli.time.sleep', side_effect=KeyboardInterrupt()):
            result = runner.invoke(watch, [
                str(source_dir),
                '--output', str(output_dir)
            ])

        # Simulate file modification event
        if handler:
            event = FileModifiedEvent(str(json_file))
            with patch('dinosphinx.cli.click.Context'):
                handler.on_modified(event)

    def test_convert_verbose(
        self, runner, tmp_path, mock_parser, mock_transformer, mock_generator
    ):
        """Test convert command with verbose flag."""
        source_dir = tmp_path / "source"
        source_dir.mkdir()
        output_dir = tmp_path / "output"

        result = runner.invoke(convert, [
            str(source_dir),
            str(output_dir),
            '--verbose'
        ])

        assert result.exit_code == 0

    def test_watch_with_config(
        self, runner, tmp_path, mock_parser, mock_transformer, mock_generator
    ):
        """Test watch command with configuration file."""
        # Create config file
        config_file = tmp_path / "config.json"
        config_file.write_text('{"theme": {"style": "minimal"}}')

        source_dir = tmp_path / "source"
        source_dir.mkdir()
        output_dir = tmp_path / "output"

        with patch('dinosphinx.cli.Observer'):
            with patch('dinosphinx.cli.time.sleep', side_effect=KeyboardInterrupt()):
                result = runner.invoke(watch, [
                    str(source_dir),
                    '--output', str(output_dir),
                    '--config', str(config_file)
                ])

        assert "Watching" in result.output
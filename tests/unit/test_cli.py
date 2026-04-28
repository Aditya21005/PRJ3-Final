"""Unit tests for CLI interface.

Tests argument parsing, file path validation, and output format selection.
Requirements: 11.5
"""

import pytest
import sys
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from io import StringIO

from src.cli import (
    parse_arguments,
    validate_input_file,
    validate_output_formats,
    main,
    CLIError
)


class TestArgumentParsing:
    """Test command-line argument parsing."""
    
    def test_parse_arguments_with_input_file_only(self):
        """Test parsing with only required input file argument (legacy mode)."""
        args = parse_arguments(['data/transactions.csv'])
        
        assert args.input_file == 'data/transactions.csv'
        assert args.command == 'budget'
        assert args.output_dir == './output'
        assert args.output_formats == ['json', 'markdown']
        assert args.verbose is False
    
    def test_parse_arguments_with_all_options(self):
        """Test parsing with all command-line options (legacy mode)."""
        args = parse_arguments([
            'data/transactions.json',
            '--output-dir', 'reports',
            '--output-formats', 'json', 'csv',
            '--verbose'
        ])
        
        assert args.input_file == 'data/transactions.json'
        assert args.command == 'budget'
        assert args.output_dir == 'reports'
        assert args.output_formats == ['json', 'csv']
        assert args.verbose is True
    
    def test_parse_arguments_with_short_options(self):
        """Test parsing with short option flags (legacy mode)."""
        args = parse_arguments([
            'transactions.csv',
            '-o', 'output',
            '-f', 'markdown',
            '-v'
        ])
        
        assert args.input_file == 'transactions.csv'
        assert args.command == 'budget'
        assert args.output_dir == 'output'
        assert args.output_formats == ['markdown']
        assert args.verbose is True
    
    def test_parse_arguments_multiple_output_formats(self):
        """Test parsing with multiple output formats (legacy mode)."""
        args = parse_arguments([
            'data.csv',
            '-f', 'json', 'markdown', 'csv'
        ])
        
        assert args.command == 'budget'
        assert set(args.output_formats) == {'json', 'markdown', 'csv'}
    
    def test_parse_arguments_missing_input_file(self):
        """Test that missing input file and command shows help."""
        # With no arguments, argparse will not raise SystemExit
        # It will just parse with defaults
        args = parse_arguments([])
        # Command should be None when no subcommand or input file provided
        assert args.command is None
    
    def test_parse_arguments_help_flag(self):
        """Test that help flag exits gracefully."""
        with pytest.raises(SystemExit) as exc_info:
            parse_arguments(['--help'])
        
        assert exc_info.value.code == 0
    
    def test_parse_arguments_version_flag(self):
        """Test that version flag exits gracefully."""
        with pytest.raises(SystemExit) as exc_info:
            parse_arguments(['--version'])
        
        assert exc_info.value.code == 0


class TestFilePathValidation:
    """Test input file path validation."""
    
    def test_validate_existing_csv_file(self, tmp_path):
        """Test validation of existing CSV file."""
        csv_file = tmp_path / "transactions.csv"
        csv_file.write_text("date,amount,description\n2024-01-01,100.00,Test")
        
        # Should not raise exception
        validate_input_file(str(csv_file))
    
    def test_validate_existing_json_file(self, tmp_path):
        """Test validation of existing JSON file."""
        json_file = tmp_path / "transactions.json"
        json_file.write_text('{"transactions": []}')
        
        # Should not raise exception
        validate_input_file(str(json_file))
    
    def test_validate_nonexistent_file(self):
        """Test that non-existent file raises CLIError."""
        with pytest.raises(CLIError) as exc_info:
            validate_input_file("nonexistent.csv")
        
        assert "does not exist" in str(exc_info.value)
    
    def test_validate_unsupported_file_extension(self, tmp_path):
        """Test that unsupported file extension raises CLIError."""
        txt_file = tmp_path / "data.txt"
        txt_file.write_text("some data")
        
        with pytest.raises(CLIError) as exc_info:
            validate_input_file(str(txt_file))
        
        assert "Unsupported file format" in str(exc_info.value)
    
    def test_validate_directory_instead_of_file(self, tmp_path):
        """Test that directory path raises CLIError."""
        with pytest.raises(CLIError) as exc_info:
            validate_input_file(str(tmp_path))
        
        assert "not a file" in str(exc_info.value)
    
    def test_validate_empty_file_path(self):
        """Test that empty file path raises CLIError."""
        with pytest.raises(CLIError) as exc_info:
            validate_input_file("")
        
        # Empty path is treated as current directory, which is not a file
        assert "not a file" in str(exc_info.value) or "does not exist" in str(exc_info.value)


class TestOutputFormatValidation:
    """Test output format validation."""
    
    def test_validate_single_valid_format(self):
        """Test validation of single valid format."""
        formats = validate_output_formats(['json'])
        assert formats == ['json']
    
    def test_validate_multiple_valid_formats(self):
        """Test validation of multiple valid formats."""
        formats = validate_output_formats(['json', 'markdown', 'csv'])
        assert set(formats) == {'json', 'markdown', 'csv'}
    
    def test_validate_invalid_format(self):
        """Test that invalid format raises CLIError."""
        with pytest.raises(CLIError) as exc_info:
            validate_output_formats(['xml'])
        
        assert "Invalid output format" in str(exc_info.value)
        assert "xml" in str(exc_info.value)
    
    def test_validate_mixed_valid_invalid_formats(self):
        """Test that mix of valid and invalid formats raises CLIError."""
        with pytest.raises(CLIError) as exc_info:
            validate_output_formats(['json', 'pdf', 'markdown'])
        
        assert "Invalid output format" in str(exc_info.value)
        assert "pdf" in str(exc_info.value)
    
    def test_validate_empty_format_list(self):
        """Test that empty format list raises CLIError."""
        with pytest.raises(CLIError) as exc_info:
            validate_output_formats([])
        
        assert "At least one output format" in str(exc_info.value)
    
    def test_validate_duplicate_formats(self):
        """Test that duplicate formats are deduplicated."""
        formats = validate_output_formats(['json', 'json', 'markdown'])
        assert formats == ['json', 'markdown']
    
    def test_validate_case_insensitive_formats(self):
        """Test that format validation is case-insensitive."""
        formats = validate_output_formats(['JSON', 'MarkDown', 'CSV'])
        assert set(formats) == {'json', 'markdown', 'csv'}


class TestMainFunction:
    """Test main CLI function."""
    
    @patch('src.cli.MainController')
    def test_main_successful_execution(self, mock_controller_class, tmp_path):
        """Test successful execution of main function."""
        # Create test input file
        csv_file = tmp_path / "test.csv"
        csv_file.write_text("date,amount,description\n2024-01-01,100.00,Test")
        
        # Mock controller with properly structured report
        mock_controller = Mock()
        mock_report = Mock()
        mock_report.transaction_count = 10
        mock_report.total_spending = 1000.0
        mock_report.analysis.anomalies = []
        mock_report.recommendations = []
        mock_controller.process_transactions.return_value = mock_report
        mock_controller_class.return_value = mock_controller
        
        # Run main
        exit_code = main([
            str(csv_file),
            '--output-dir', str(tmp_path / 'output')
        ])
        
        assert exit_code == 0
        mock_controller.process_transactions.assert_called_once()
    
    @patch('src.cli.MainController')
    def test_main_with_verbose_logging(self, mock_controller_class, tmp_path, caplog):
        """Test main function with verbose logging enabled."""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text("date,amount,description\n2024-01-01,100.00,Test")
        
        mock_controller = Mock()
        mock_report = Mock()
        mock_report.transaction_count = 5
        mock_report.total_spending = 500.0
        mock_report.analysis.anomalies = []
        mock_report.recommendations = []
        mock_controller.process_transactions.return_value = mock_report
        mock_controller_class.return_value = mock_controller
        
        exit_code = main([
            str(csv_file),
            '--verbose'
        ])
        
        assert exit_code == 0
    
    def test_main_with_invalid_input_file(self):
        """Test main function with invalid input file (legacy mode)."""
        exit_code = main(['nonexistent.csv'])
        
        assert exit_code == 1
    
    def test_main_with_invalid_output_format(self, tmp_path):
        """Test main function with invalid output format."""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text("date,amount,description\n2024-01-01,100.00,Test")
        
        # argparse will raise SystemExit(2) for invalid choices
        with pytest.raises(SystemExit) as exc_info:
            main([
                str(csv_file),
                '--output-formats', 'xml'
            ])
        
        assert exc_info.value.code == 2
    
    @patch('src.cli.MainController')
    def test_main_handles_processing_exception(self, mock_controller_class, tmp_path):
        """Test main function handles processing exceptions."""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text("date,amount,description\n2024-01-01,100.00,Test")
        
        mock_controller = Mock()
        mock_controller.process_transactions.side_effect = Exception("Processing failed")
        mock_controller_class.return_value = mock_controller
        
        exit_code = main([str(csv_file)])
        
        assert exit_code == 1
    
    @patch('src.cli.MainController')
    @patch('src.cli.signal')
    def test_main_handles_keyboard_interrupt(self, mock_signal, mock_controller_class, tmp_path):
        """Test main function handles keyboard interrupt gracefully."""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text("date,amount,description\n2024-01-01,100.00,Test")
        
        mock_controller = Mock()
        mock_controller.process_transactions.side_effect = KeyboardInterrupt()
        mock_controller_class.return_value = mock_controller
        
        exit_code = main([str(csv_file)])
        
        assert exit_code == 130  # Standard exit code for SIGINT
    
    @patch('src.cli.MainController')
    def test_main_with_custom_output_directory(self, mock_controller_class, tmp_path):
        """Test main function with custom output directory."""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text("date,amount,description\n2024-01-01,100.00,Test")
        
        output_dir = tmp_path / "custom_output"
        
        mock_controller = Mock()
        mock_report = Mock()
        mock_report.transaction_count = 10
        mock_report.total_spending = 1000.0
        mock_report.analysis.anomalies = []
        mock_report.recommendations = []
        mock_controller.process_transactions.return_value = mock_report
        mock_controller_class.return_value = mock_controller
        
        exit_code = main([
            str(csv_file),
            '--output-dir', str(output_dir)
        ])
        
        assert exit_code == 0
        call_args = mock_controller.process_transactions.call_args
        assert call_args[1]['output_dir'] == str(output_dir)
    
    @patch('src.cli.MainController')
    def test_main_with_multiple_output_formats(self, mock_controller_class, tmp_path):
        """Test main function with multiple output formats."""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text("date,amount,description\n2024-01-01,100.00,Test")
        
        mock_controller = Mock()
        mock_report = Mock()
        mock_report.transaction_count = 10
        mock_report.total_spending = 1000.0
        mock_report.analysis.anomalies = []
        mock_report.recommendations = []
        mock_controller.process_transactions.return_value = mock_report
        mock_controller_class.return_value = mock_controller
        
        exit_code = main([
            str(csv_file),
            '--output-formats', 'json', 'csv', 'markdown'
        ])
        
        assert exit_code == 0
        call_args = mock_controller.process_transactions.call_args
        assert set(call_args[1]['output_formats']) == {'json', 'csv', 'markdown'}


class TestCLIError:
    """Test CLIError exception."""
    
    def test_cli_error_message(self):
        """Test CLIError stores message correctly."""
        error = CLIError("Test error message")
        assert str(error) == "Test error message"
    
    def test_cli_error_is_exception(self):
        """Test CLIError is an Exception subclass."""
        error = CLIError("Test")
        assert isinstance(error, Exception)
    
    def test_cli_error_can_be_raised(self):
        """Test CLIError can be raised and caught."""
        with pytest.raises(CLIError) as exc_info:
            raise CLIError("Custom error")
        
        assert "Custom error" in str(exc_info.value)

"""End-to-end integration tests for Smart Budget and Expense Advisor.

Tests the complete flow from transaction input to final report generation,
verifying all agents communicate correctly via A2A protocol and that
ADK and CrewAI interoperability works as expected.

Requirements: All
"""

import pytest
import json
import csv
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any

from src.main_controller import MainController
from src.models.financial_models import (
    FinalReport,
    TransactionCategory,
    Currency,
)


class TestEndToEndFlow:
    """Test complete system flow from input to output."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for test files."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def sample_csv_file(self, temp_dir):
        """Create sample CSV transaction file."""
        csv_file = temp_dir / "transactions.csv"
        
        with open(csv_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['id', 'date', 'description', 'amount', 'currency', 'merchant'])
            
            # Write sample transactions
            transactions = [
                ['txn_001', '2024-01-05T10:30:00', 'Whole Foods Market - Weekly Groceries', '125.50', 'USD', 'Whole Foods'],
                ['txn_002', '2024-01-06T14:20:00', 'Starbucks Coffee - Morning Latte', '5.75', 'USD', 'Starbucks'],
                ['txn_003', '2024-01-07T09:15:00', 'Shell Gas Station - Fuel', '45.00', 'USD', 'Shell'],
                ['txn_004', '2024-01-08T19:45:00', 'Netflix Subscription - Monthly', '15.99', 'USD', 'Netflix'],
                ['txn_005', '2024-01-10T12:00:00', 'Target Shopping - Household Items', '89.99', 'USD', 'Target'],
                ['txn_006', '2024-01-12T08:30:00', 'Uber Ride to Airport', '32.50', 'USD', 'Uber'],
                ['txn_007', '2024-01-15T18:45:00', 'Olive Garden - Dinner', '67.80', 'USD', 'Olive Garden'],
                ['txn_008', '2024-01-18T11:20:00', 'CVS Pharmacy - Prescription', '25.00', 'USD', 'CVS'],
                ['txn_009', '2024-01-20T16:00:00', 'Amazon - Electronics', '199.99', 'USD', 'Amazon'],
                ['txn_010', '2024-01-22T10:15:00', 'Trader Joes - Groceries', '78.45', 'USD', 'Trader Joes'],
                ['txn_011', '2024-02-01T09:00:00', 'Electric Bill - Monthly', '95.50', 'USD', 'Pacific Gas Electric'],
                ['txn_012', '2024-02-03T14:30:00', 'Safeway - Groceries', '112.30', 'USD', 'Safeway'],
                ['txn_013', '2024-02-08T17:20:00', 'Shell Gas Station - Fuel', '48.75', 'USD', 'Shell'],
                ['txn_014', '2024-02-10T10:00:00', 'Spotify Premium - Monthly', '9.99', 'USD', 'Spotify'],
                ['txn_015', '2024-02-12T19:30:00', 'Red Lobster - Dinner', '85.60', 'USD', 'Red Lobster'],
            ]
            
            for txn in transactions:
                writer.writerow(txn)
        
        return csv_file
    
    @pytest.fixture
    def sample_json_file(self, temp_dir):
        """Create sample JSON transaction file."""
        json_file = temp_dir / "transactions.json"
        
        transactions = [
            {
                "id": "txn_001",
                "date": "2024-01-05T10:30:00",
                "description": "Whole Foods Market - Weekly Groceries",
                "amount": 125.50,
                "currency": "USD",
                "merchant": "Whole Foods"
            },
            {
                "id": "txn_002",
                "date": "2024-01-06T14:20:00",
                "description": "Starbucks Coffee - Morning Latte",
                "amount": 5.75,
                "currency": "USD",
                "merchant": "Starbucks"
            },
            {
                "id": "txn_003",
                "date": "2024-01-07T09:15:00",
                "description": "Shell Gas Station - Fuel",
                "amount": 45.00,
                "currency": "USD",
                "merchant": "Shell"
            },
            {
                "id": "txn_004",
                "date": "2024-01-08T19:45:00",
                "description": "Netflix Subscription - Monthly",
                "amount": 15.99,
                "currency": "USD",
                "merchant": "Netflix"
            },
            {
                "id": "txn_005",
                "date": "2024-01-10T12:00:00",
                "description": "Target Shopping - Household Items",
                "amount": 89.99,
                "currency": "USD",
                "merchant": "Target"
            },
        ]
        
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(transactions, f, indent=2)
        
        return json_file
    
    def test_complete_flow_with_csv_input(self, sample_csv_file, temp_dir):
        """
        Test complete system with CSV transaction data.
        
        Verifies:
        - Transaction parsing and classification
        - Spending analysis
        - Budget recommendations
        - Final report generation
        - All agents communicate correctly
        - Callbacks log all activities
        
        Requirements: All
        """
        # Create output directory
        output_dir = temp_dir / "output"
        log_file = temp_dir / "test_logs.log"
        
        # Initialize controller
        controller = MainController(log_file=log_file)
        
        # Process transactions
        final_report = controller.process_transactions(
            input_file=str(sample_csv_file),
            output_dir=str(output_dir),
            output_formats=['json', 'markdown', 'csv']
        )
        
        # Verify final report structure
        assert isinstance(final_report, FinalReport), "Should return FinalReport object"
        assert final_report.transaction_count > 0, "Should process transactions"
        assert final_report.total_spending > 0, "Should calculate total spending"
        
        # Verify report has all required sections
        assert hasattr(final_report, 'summary'), "Report should have summary"
        assert hasattr(final_report, 'analysis'), "Report should have analysis"
        assert hasattr(final_report, 'recommendations'), "Report should have recommendations"
        assert hasattr(final_report, 'forecast'), "Report should have forecast"
        assert hasattr(final_report, 'generated_at'), "Report should have timestamp"
        assert hasattr(final_report, 'data_period'), "Report should have data period"
        
        # Verify analysis section
        analysis = final_report.analysis
        assert hasattr(analysis, 'stats'), "Analysis should have stats"
        assert hasattr(analysis, 'anomalies'), "Analysis should have anomalies"
        assert hasattr(analysis, 'monthly_trends'), "Analysis should have monthly trends"
        
        # Verify spending stats
        stats = analysis.stats
        assert len(stats.category_totals) > 0, "Should have category totals"
        assert len(stats.category_averages) > 0, "Should have category averages"
        assert len(stats.transaction_counts) > 0, "Should have transaction counts"
        assert stats.total_spending > 0, "Should have total spending"
        
        # Verify recommendations
        assert isinstance(final_report.recommendations, list), "Recommendations should be a list"
        # Recommendations may be empty if no savings opportunities
        
        # Verify forecast
        forecast = final_report.forecast
        assert len(forecast.monthly_projections) == 3, "Forecast should cover 3 months"
        assert len(forecast.confidence_intervals) == 3, "Should have confidence intervals for 3 months"
        assert len(forecast.assumptions) > 0, "Should have forecast assumptions"
        
        # Verify output files were created
        assert output_dir.exists(), "Output directory should be created"
        
        json_files = list(output_dir.glob("budget_report_*.json"))
        assert len(json_files) > 0, "JSON report should be created"
        
        markdown_files = list(output_dir.glob("budget_report_*.md"))
        assert len(markdown_files) > 0, "Markdown report should be created"
        
        csv_files = list(output_dir.glob("budget_summary_*.csv"))
        assert len(csv_files) > 0, "CSV summary should be created"
        
        # Verify JSON report content
        with open(json_files[0], 'r', encoding='utf-8') as f:
            json_data = json.load(f)
            assert 'transaction_count' in json_data
            assert 'total_spending' in json_data
            assert 'analysis' in json_data
            assert 'recommendations' in json_data
            assert 'forecast' in json_data
        
        # Verify Markdown report content
        with open(markdown_files[0], 'r', encoding='utf-8') as f:
            markdown_content = f.read()
            assert "# Personal Budget and Expense Analysis Report" in markdown_content
            assert "## Executive Summary" in markdown_content
            assert "## Spending Breakdown by Category" in markdown_content
            assert "## Budget Recommendations" in markdown_content
            assert "## 3-Month Expense Forecast" in markdown_content
            assert "|" in markdown_content  # Should have tables
            assert "$" in markdown_content  # Should have monetary values
        
        # Verify CSV summary content
        with open(csv_files[0], 'r', encoding='utf-8') as f:
            csv_reader = csv.reader(f)
            rows = list(csv_reader)
            assert len(rows) > 0, "CSV should have content"
            # Check for expected metrics
            metrics = [row[0] for row in rows if len(row) > 0]
            assert 'Generated At' in metrics
            assert 'Total Spending' in metrics
            assert 'Transaction Count' in metrics
        
        # Verify callbacks logged all agent activities
        logs = controller.get_logs()
        assert len(logs) > 0, "Should have logged activities"
        
        # Check for logs from all three agents
        agent_names = set(log['agent_name'] for log in logs if 'agent_name' in log)
        assert 'TransactionClassifierAgent' in agent_names, "Should log Transaction Classifier"
        assert 'SpendingAnalyzerAgent' in agent_names, "Should log Spending Analyzer"
        assert 'BudgetAdvisorAgent' in agent_names, "Should log Budget Advisor"
        
        # Check for lifecycle events
        event_types = set(log['event_type'] for log in logs if 'event_type' in log)
        assert 'agent_start' in event_types, "Should log agent starts"
        assert 'agent_complete' in event_types, "Should log agent completions"
        
        # Verify log file was created
        assert log_file.exists(), "Log file should be created"
        assert log_file.stat().st_size > 0, "Log file should have content"
    
    def test_complete_flow_with_json_input(self, sample_json_file, temp_dir):
        """
        Test complete system with JSON transaction data.
        
        Verifies system works with JSON input format.
        
        Requirements: All
        """
        output_dir = temp_dir / "output"
        log_file = temp_dir / "test_logs.log"
        
        controller = MainController(log_file=log_file)
        
        final_report = controller.process_transactions(
            input_file=str(sample_json_file),
            output_dir=str(output_dir),
            output_formats=['json']
        )
        
        # Verify basic report structure
        assert isinstance(final_report, FinalReport)
        assert final_report.transaction_count > 0
        assert final_report.total_spending > 0
        
        # Verify JSON output was created
        json_files = list(output_dir.glob("budget_report_*.json"))
        assert len(json_files) > 0, "JSON report should be created"
    
    def test_adk_crewai_interoperability(self, sample_csv_file, temp_dir):
        """
        Test ADK and CrewAI interoperability.
        
        Verifies that:
        - Transaction Classifier (ADK) can pass data to Spending Analyzer (CrewAI)
        - Spending Analyzer (CrewAI) can pass data to Budget Advisor (CrewAI)
        - Data flows correctly through shared state
        
        Requirements: 8.1, 8.2, 8.3
        """
        output_dir = temp_dir / "output"
        log_file = temp_dir / "test_logs.log"
        
        controller = MainController(log_file=log_file)
        
        # Process transactions
        final_report = controller.process_transactions(
            input_file=str(sample_csv_file),
            output_dir=str(output_dir)
        )
        
        # Verify data was passed through state
        categorized_txns = controller.state_manager.get("categorized_transactions")
        assert categorized_txns is not None, "Categorized transactions should be in state"
        assert len(categorized_txns) > 0, "Should have categorized transactions"
        
        analysis_report = controller.state_manager.get("analysis_report")
        assert analysis_report is not None, "Analysis report should be in state"
        
        final_report_dict = controller.state_manager.get("final_report")
        assert final_report_dict is not None, "Final report should be in state"
        
        # Verify all agents completed successfully
        logs = controller.get_logs()
        completed_agents = [
            log['agent_name'] for log in logs
            if log.get('event_type') == 'agent_complete'
        ]
        
        assert 'TransactionClassifierAgent' in completed_agents
        assert 'SpendingAnalyzerAgent' in completed_agents
        assert 'BudgetAdvisorAgent' in completed_agents
    
    def test_various_transaction_datasets(self, temp_dir):
        """
        Test with various transaction datasets.
        
        Verifies system handles different data characteristics:
        - Small dataset (few transactions)
        - Large dataset (many transactions)
        - Dataset with multiple currencies
        - Dataset with anomalies
        
        Requirements: All
        """
        output_dir = temp_dir / "output"
        log_file = temp_dir / "test_logs.log"
        
        # Test 1: Small dataset
        small_csv = temp_dir / "small.csv"
        with open(small_csv, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['id', 'date', 'description', 'amount', 'currency', 'merchant'])
            writer.writerow(['txn_001', '2024-01-05T10:30:00', 'Grocery Store', '50.00', 'USD', 'Store'])
            writer.writerow(['txn_002', '2024-01-06T14:20:00', 'Coffee Shop', '5.00', 'USD', 'Cafe'])
        
        controller = MainController(log_file=log_file)
        report = controller.process_transactions(
            input_file=str(small_csv),
            output_dir=str(output_dir)
        )
        
        assert report.transaction_count == 2
        assert report.total_spending > 0
        
        # Clear state for next test
        controller.clear_state()
        
        # Test 2: Dataset with USD and INR currencies
        multi_currency_csv = temp_dir / "multi_currency.csv"
        with open(multi_currency_csv, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['id', 'date', 'description', 'amount', 'currency', 'merchant'])
            writer.writerow(['txn_001', '2024-01-05T10:30:00', 'Grocery Store', '50.00', 'USD', 'Store'])
            writer.writerow(['txn_002', '2024-01-06T14:20:00', 'Coffee Shop', '500.00', 'INR', 'Cafe'])
            writer.writerow(['txn_003', '2024-01-07T09:15:00', 'Gas Station', '40.00', 'USD', 'Shell'])
        
        controller2 = MainController(log_file=log_file)
        report2 = controller2.process_transactions(
            input_file=str(multi_currency_csv),
            output_dir=str(output_dir)
        )
        
        assert report2.transaction_count == 3
        # Verify currency normalization occurred
        categorized_txns = controller2.state_manager.get("categorized_transactions")
        for txn in categorized_txns:
            assert 'normalized_amount_usd' in txn
            assert txn['normalized_amount_usd'] > 0
    
    def test_all_output_formats_generated(self, sample_csv_file, temp_dir):
        """
        Test that all output formats are generated correctly.
        
        Verifies:
        - JSON format is valid and complete
        - Markdown format is properly formatted
        - CSV format contains summary data
        
        Requirements: 9.5, 11.5
        """
        output_dir = temp_dir / "output"
        log_file = temp_dir / "test_logs.log"
        
        controller = MainController(log_file=log_file)
        
        final_report = controller.process_transactions(
            input_file=str(sample_csv_file),
            output_dir=str(output_dir),
            output_formats=['json', 'markdown', 'csv']
        )
        
        # Verify all three formats were created
        json_files = list(output_dir.glob("budget_report_*.json"))
        markdown_files = list(output_dir.glob("budget_report_*.md"))
        csv_files = list(output_dir.glob("budget_summary_*.csv"))
        
        assert len(json_files) == 1, "Should create exactly one JSON file"
        assert len(markdown_files) == 1, "Should create exactly one Markdown file"
        assert len(csv_files) == 1, "Should create exactly one CSV file"
        
        # Verify JSON is valid
        with open(json_files[0], 'r', encoding='utf-8') as f:
            json_data = json.load(f)
            # Should be able to parse without errors
            assert isinstance(json_data, dict)
            assert 'transaction_count' in json_data
        
        # Verify Markdown has proper structure
        with open(markdown_files[0], 'r', encoding='utf-8') as f:
            md_content = f.read()
            # Check for headers
            assert md_content.count('#') >= 5, "Should have multiple headers"
            # Check for tables
            assert md_content.count('|') >= 10, "Should have table formatting"
            # Check for monetary values
            assert '$' in md_content
        
        # Verify CSV has data
        with open(csv_files[0], 'r', encoding='utf-8') as f:
            csv_reader = csv.reader(f)
            rows = list(csv_reader)
            assert len(rows) >= 5, "Should have multiple rows of data"
            # First row should be header
            assert rows[0][0] == 'Metric'
    
    def test_callback_logging_completeness(self, sample_csv_file, temp_dir):
        """
        Test that callbacks log all agent activities comprehensively.
        
        Verifies:
        - All agents log start events
        - All agents log output events
        - All agents log complete events
        - Errors are logged if they occur
        - Log entries have required fields
        
        Requirements: 7.1, 7.2, 7.3, 7.4, 7.5
        """
        output_dir = temp_dir / "output"
        log_file = temp_dir / "test_logs.log"
        
        controller = MainController(log_file=log_file)
        
        final_report = controller.process_transactions(
            input_file=str(sample_csv_file),
            output_dir=str(output_dir)
        )
        
        # Get all logs
        logs = controller.get_logs()
        
        assert len(logs) > 0, "Should have logged activities"
        
        # Verify each agent has start, output, and complete events
        agents = ['TransactionClassifierAgent', 'SpendingAnalyzerAgent', 'BudgetAdvisorAgent']
        
        for agent_name in agents:
            agent_logs = [log for log in logs if log.get('agent_name') == agent_name]
            assert len(agent_logs) > 0, f"Should have logs for {agent_name}"
            
            events = [log.get('event_type') for log in agent_logs]
            assert 'agent_start' in events, f"{agent_name} should log start"
            assert 'agent_output' in events, f"{agent_name} should log output"
            assert 'agent_complete' in events, f"{agent_name} should log completion"
        
        # Verify log entries have required fields
        for log in logs:
            assert 'timestamp' in log, "Log should have timestamp"
            assert 'agent_name' in log, "Log should have agent name"
            assert 'event_type' in log, "Log should have event type"
        
        # Verify log file was written
        assert log_file.exists(), "Log file should exist"
        with open(log_file, 'r', encoding='utf-8') as f:
            log_content = f.read()
            assert len(log_content) > 0, "Log file should have content"
            # Check for agent names in log
            for agent_name in agents:
                assert agent_name in log_content, f"Log should mention {agent_name}"
    
    def test_state_management_across_agents(self, sample_csv_file, temp_dir):
        """
        Test that state is properly managed and shared across agents.
        
        Verifies:
        - Transaction Classifier stores categorized transactions
        - Spending Analyzer retrieves and stores analysis
        - Budget Advisor retrieves analysis and stores final report
        - State can be cleared
        
        Requirements: 12.1, 12.2, 12.3, 12.4
        """
        output_dir = temp_dir / "output"
        log_file = temp_dir / "test_logs.log"
        
        controller = MainController(log_file=log_file)
        
        # Process transactions
        final_report = controller.process_transactions(
            input_file=str(sample_csv_file),
            output_dir=str(output_dir)
        )
        
        # Verify state contains expected data
        state_manager = controller.state_manager
        
        # Check categorized transactions
        categorized_txns = state_manager.get("categorized_transactions")
        assert categorized_txns is not None, "Should have categorized transactions in state"
        assert isinstance(categorized_txns, list), "Categorized transactions should be a list"
        assert len(categorized_txns) > 0, "Should have at least one transaction"
        
        # Check analysis report
        analysis_report = state_manager.get("analysis_report")
        assert analysis_report is not None, "Should have analysis report in state"
        assert isinstance(analysis_report, dict), "Analysis report should be a dict"
        assert 'stats' in analysis_report, "Analysis should have stats"
        
        # Check final report
        final_report_dict = state_manager.get("final_report")
        assert final_report_dict is not None, "Should have final report in state"
        assert isinstance(final_report_dict, dict), "Final report should be a dict"
        assert 'summary' in final_report_dict, "Final report should have summary"
        
        # Check markdown report
        report_markdown = state_manager.get("report_markdown")
        assert report_markdown is not None, "Should have markdown report in state"
        assert isinstance(report_markdown, str), "Markdown report should be a string"
        assert len(report_markdown) > 0, "Markdown report should not be empty"
        
        # Test state clearing
        controller.clear_state()
        
        # Verify state is cleared
        assert state_manager.get("categorized_transactions") is None, "State should be cleared"
        assert state_manager.get("analysis_report") is None, "State should be cleared"
        assert state_manager.get("final_report") is None, "State should be cleared"
    
    def test_error_handling_with_invalid_data(self, temp_dir):
        """
        Test error handling with invalid transaction data.
        
        Verifies:
        - System handles validation errors gracefully
        - Partial results are still generated
        - Errors are logged appropriately
        
        Requirements: 13.1, 13.2, 13.5
        """
        output_dir = temp_dir / "output"
        log_file = temp_dir / "test_logs.log"
        
        # Create CSV with some invalid transactions
        invalid_csv = temp_dir / "invalid.csv"
        with open(invalid_csv, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['id', 'date', 'description', 'amount', 'currency', 'merchant'])
            # Valid transaction
            writer.writerow(['txn_001', '2024-01-05T10:30:00', 'Grocery Store', '50.00', 'USD', 'Store'])
            # Invalid: negative amount
            writer.writerow(['txn_002', '2024-01-06T14:20:00', 'Coffee Shop', '-5.00', 'USD', 'Cafe'])
            # Invalid: missing amount
            writer.writerow(['txn_003', '2024-01-07T09:15:00', 'Gas Station', '', 'USD', 'Shell'])
            # Valid transaction
            writer.writerow(['txn_004', '2024-01-08T11:00:00', 'Restaurant', '30.00', 'USD', 'Diner'])
        
        controller = MainController(log_file=log_file)
        
        # Process should complete despite errors
        final_report = controller.process_transactions(
            input_file=str(invalid_csv),
            output_dir=str(output_dir)
        )
        
        # Should have processed valid transactions
        assert final_report.transaction_count >= 2, "Should process valid transactions"
        
        # Check if validation errors were logged
        validation_errors = controller.state_manager.get("validation_errors")
        if validation_errors:
            assert 'total_errors' in validation_errors
            assert validation_errors['total_errors'] > 0, "Should have logged validation errors"
    
    def test_performance_with_large_dataset(self, temp_dir):
        """
        Test system performance with a larger dataset.
        
        Verifies system can handle a reasonable number of transactions
        without timing out or crashing.
        
        Requirements: All
        """
        output_dir = temp_dir / "output"
        log_file = temp_dir / "test_logs.log"
        
        # Create CSV with 100 transactions
        large_csv = temp_dir / "large.csv"
        with open(large_csv, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['id', 'date', 'description', 'amount', 'currency', 'merchant'])
            
            categories = [
                ('Grocery Store', 'Store'),
                ('Coffee Shop', 'Cafe'),
                ('Gas Station', 'Shell'),
                ('Restaurant', 'Diner'),
                ('Online Shopping', 'Amazon'),
            ]
            
            for i in range(100):
                day = (i % 28) + 1
                month = ((i // 28) % 3) + 1
                desc, merchant = categories[i % len(categories)]
                amount = 10.00 + (i % 50) * 2.5
                
                writer.writerow([
                    f'txn_{i:03d}',
                    f'2024-{month:02d}-{day:02d}T10:30:00',
                    f'{desc} - Purchase {i}',
                    f'{amount:.2f}',
                    'USD',
                    merchant
                ])
        
        controller = MainController(log_file=log_file)
        
        # Process should complete in reasonable time
        import time
        start_time = time.time()
        
        final_report = controller.process_transactions(
            input_file=str(large_csv),
            output_dir=str(output_dir)
        )
        
        elapsed_time = time.time() - start_time
        
        # Verify processing completed
        assert final_report.transaction_count == 100, "Should process all 100 transactions"
        assert final_report.total_spending > 0, "Should calculate total spending"
        
        # Performance check: should complete in under 30 seconds
        assert elapsed_time < 30, f"Processing took {elapsed_time:.2f}s, should be under 30s"
        
        # Verify all output was generated
        json_files = list(output_dir.glob("budget_report_*.json"))
        assert len(json_files) > 0, "Should generate output files"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])

"""Main orchestration controller for the Smart Budget and Expense Advisor.

This module coordinates all three agents (Transaction Classifier, Spending Analyzer,
and Budget Advisor) to provide end-to-end financial analysis.

Requirements: 9.5, 11.1, 11.2, 11.3, 11.4, 11.5
"""

import logging
import json
import csv
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime

from src.agents.transaction_classifier import TransactionClassifierAgent
from src.agents.spending_analyzer import SpendingAnalyzerAgent
from src.agents.budget_advisor import BudgetAdvisorAgent, format_money, normalize_output_currency
from src.agents.investment_advisor import InvestmentAdvisorAgent
from src.utils.state_manager import StateManager
from src.utils.a2a_protocol import A2AProtocolHandler
from src.utils.callback_monitor import CallbackMonitor
from src.tools.mcp_tools import NLPCategorizationTool, VisualizationTool, CalculatorTool
from src.models.financial_models import (
    FinalReport,
    PartialReport,
    ErrorDetail,
    CategorizedTransaction,
)
from src.models.investment_models import InvestmentProfile, InvestmentReport


logger = logging.getLogger(__name__)


class MainController:
    """Main orchestration controller for the budget advisor system.
    
    Coordinates the execution of all four agents in sequence:
    1. Transaction Classifier Agent - parses and categorizes transactions
    2. Spending Analyzer Agent - analyzes spending patterns and detects anomalies
    3. Budget Advisor Agent - generates recommendations and forecasts
    4. Investment Advisor Agent - provides personalized investment recommendations
    
    Attributes:
        state_manager: Shared state manager for inter-agent communication
        a2a_handler: A2A protocol handler for agent messaging
        callback_monitor: Callback monitor for logging agent activities
        transaction_classifier: Transaction classifier agent instance
        spending_analyzer: Spending analyzer agent instance
        budget_advisor: Budget advisor agent instance
        investment_advisor: Investment advisor agent instance
    """
    
    def __init__(
        self,
        log_file: Optional[Path] = None,
        categorization_tool: Optional[NLPCategorizationTool] = None,
        visualization_tool: Optional[VisualizationTool] = None,
        calculator_tool: Optional[CalculatorTool] = None,
        market_data_tool: Optional[Any] = None
    ):
        """Initialize the main controller with all components.
        
        Args:
            log_file: Optional path to log file for callback monitor
            categorization_tool: Optional NLP categorization tool
            visualization_tool: Optional visualization tool
            calculator_tool: Optional calculator tool
            market_data_tool: Optional market data MCP tool for investment advisor
        """
        # Initialize core components
        self.state_manager = StateManager()
        self.a2a_handler = A2AProtocolHandler()
        self.callback_monitor = CallbackMonitor(log_file=log_file)
        
        # Initialize agents
        self.transaction_classifier = TransactionClassifierAgent(
            state_manager=self.state_manager,
            callback_monitor=self.callback_monitor,
            categorization_tool=categorization_tool
        )
        
        self.spending_analyzer = SpendingAnalyzerAgent(
            state_manager=self.state_manager,
            callback_monitor=self.callback_monitor,
            a2a_handler=self.a2a_handler,
            visualization_tool=visualization_tool
        )
        
        self.budget_advisor = BudgetAdvisorAgent(
            state_manager=self.state_manager,
            callback_monitor=self.callback_monitor,
            a2a_handler=self.a2a_handler,
            calculator_tool=calculator_tool
        )
        
        self.investment_advisor = InvestmentAdvisorAgent(
            state_manager=self.state_manager,
            callback_monitor=self.callback_monitor,
            mcp_tool=market_data_tool
        )
        
        logger.info("Main controller initialized successfully with Investment Advisor")

    def process_transactions(
        self,
        input_file: str,
        output_dir: Optional[str] = None,
        output_formats: Optional[List[str]] = None,
        investment_profile: Optional[InvestmentProfile] = None,
        output_currency: str = "USD",
        monthly_salary_usd: Optional[float] = None
    ) -> FinalReport:
        """Process transactions through the complete pipeline.
        
        Executes all agents in sequence to provide comprehensive
        financial analysis and recommendations. Optionally includes
        investment recommendations if investment_profile is provided.
        
        Args:
            input_file: Path to transaction data file (CSV or JSON)
            output_dir: Optional directory for saving reports (default: ./output)
            output_formats: Optional list of output formats (default: ['json', 'markdown'])
            investment_profile: Optional investment profile for generating investment recommendations
            output_currency: Currency used for generated report text (USD or INR)
            monthly_salary_usd: Monthly salary converted to internal USD for budget limits
            
        Returns:
            FinalReport with complete analysis results
            
        Raises:
            Exception: If critical error occurs during processing
            
        Requirements: 9.5, 11.1, 11.2, 11.3, 11.4, 11.5
        """
        start_time = datetime.now()
        output_dir = output_dir or "./output"
        output_formats = output_formats or ['json', 'markdown']
        
        logger.info(f"Starting transaction processing pipeline for {input_file}")
        
        try:
            # Step 1: Transaction Classification
            logger.info("Step 1: Classifying transactions")
            categorized_transactions = self.transaction_classifier.process_all(input_file)
            
            if not categorized_transactions:
                raise ValueError("No valid transactions were processed")
            
            logger.info(f"Classified {len(categorized_transactions)} transactions")
            
            # Step 2: Spending Analysis
            logger.info("Step 2: Analyzing spending patterns")
            analysis_report = self.spending_analyzer.process_from_state()
            logger.info("Spending analysis complete")
            
            # Step 3: Budget Advisory
            logger.info("Step 3: Generating budget recommendations")
            final_report = self.budget_advisor.process_from_state(
                output_currency=output_currency,
                monthly_salary_usd=monthly_salary_usd
            )
            logger.info("Budget advisory complete")
            
            # Step 4: Investment Advisory (optional)
            investment_report = None
            if investment_profile is not None:
                logger.info("Step 4: Generating investment recommendations")
                try:
                    investment_report = self.investment_advisor.advise(
                        profile=investment_profile,
                        income=investment_profile.monthly_income,
                        existing_portfolio=None,
                        a2a_handler=self.a2a_handler
                    )
                    logger.info("Investment advisory complete")
                    
                    # Save investment report
                    investment_report_path = self._save_investment_report(
                        investment_report,
                        output_dir
                    )
                    logger.info(f"Investment report saved to: {investment_report_path}")
                    
                except Exception as inv_error:
                    logger.error(f"Investment advisory failed: {str(inv_error)}")
                    # Continue with budget report even if investment advisory fails
                    logger.info("Continuing with budget report despite investment advisory failure")
            
            # Save reports in requested formats
            report_paths = self._save_reports(
                final_report,
                output_dir,
                output_formats,
                output_currency
            )
            
            duration = (datetime.now() - start_time).total_seconds()
            logger.info(
                f"Pipeline complete in {duration:.2f}s. "
                f"Reports saved to: {', '.join(report_paths)}"
            )
            
            return final_report
            
        except Exception as e:
            logger.error(f"Pipeline execution failed: {str(e)}")
            
            # Attempt to generate partial report
            try:
                partial_report = self._generate_partial_report(e)
                
                # Save partial report
                self._save_partial_report(partial_report, output_dir)
                
                logger.info("Partial report generated with available data")
                raise
                
            except Exception as partial_error:
                logger.error(f"Failed to generate partial report: {str(partial_error)}")
                raise e

    def _save_reports(
        self,
        final_report: FinalReport,
        output_dir: str,
        output_formats: List[str],
        output_currency: str = "USD"
    ) -> List[str]:
        """Save final report in multiple formats.
        
        Args:
            final_report: FinalReport to save
            output_dir: Directory to save reports
            output_formats: List of formats ('json', 'markdown', 'csv')
            
        Returns:
            List of file paths where reports were saved
            
        Requirements: 9.5, 11.5
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        output_currency = normalize_output_currency(output_currency)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        saved_paths = []
        
        # Save JSON format
        if 'json' in output_formats:
            json_path = output_path / f"budget_report_{timestamp}.json"
            with open(json_path, 'w', encoding='utf-8') as f:
                json_str = final_report.model_dump_json(indent=2)
                f.write(json_str)
            saved_paths.append(str(json_path))
            logger.info(f"Saved JSON report to {json_path}")
        
        # Save Markdown format
        if 'markdown' in output_formats:
            markdown_path = output_path / f"budget_report_{timestamp}.md"
            markdown_content = self.state_manager.get("report_markdown")
            
            if markdown_content:
                with open(markdown_path, 'w', encoding='utf-8') as f:
                    f.write(markdown_content)
                saved_paths.append(str(markdown_path))
                logger.info(f"Saved Markdown report to {markdown_path}")
        
        # Save CSV format (summary data)
        if 'csv' in output_formats:
            csv_path = output_path / f"budget_summary_{timestamp}.csv"
            self._save_csv_summary(final_report, csv_path, output_currency)
            saved_paths.append(str(csv_path))
            logger.info(f"Saved CSV summary to {csv_path}")
        
        return saved_paths

    def _save_csv_summary(self, final_report: FinalReport, csv_path: Path, output_currency: str = "USD") -> None:
        """Save report summary as CSV.
        
        Args:
            final_report: FinalReport to save
            csv_path: Path to save CSV file
        """
        def sanitize_string(value: str) -> str:
            """Remove problematic characters from strings for CSV."""
            # Replace null bytes and other control characters with spaces
            return ''.join(c if c.isprintable() or c in '\t\n\r' else ' ' for c in value)

        output_currency = normalize_output_currency(output_currency)

        with open(csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f, escapechar='\\', quoting=csv.QUOTE_MINIMAL)
            
            # Write header
            writer.writerow(['Metric', 'Value'])
            
            # Write summary metrics
            writer.writerow(['Generated At', final_report.generated_at.isoformat()])
            writer.writerow(['Data Period', sanitize_string(final_report.data_period)])
            writer.writerow(['Transaction Count', final_report.transaction_count])
            writer.writerow(['Total Spending', format_money(final_report.total_spending, output_currency)])
            writer.writerow(['Anomalies Detected', len(final_report.analysis.anomalies)])
            writer.writerow(['Recommendations', len(final_report.recommendations)])

            # Calculate total potential savings
            total_savings = sum(r.potential_savings for r in final_report.recommendations)
            writer.writerow(['Potential Savings', format_money(total_savings, output_currency)])
            
            # Write blank row
            writer.writerow([])
            
            # Write category breakdown
            writer.writerow(['Category', 'Total Spent', 'Recommended Limit', 'Potential Savings'])
            for rec in final_report.recommendations:
                writer.writerow([
                    rec.category.value,
                    format_money(rec.current_spending, output_currency),
                    format_money(rec.recommended_limit, output_currency),
                    format_money(rec.potential_savings, output_currency)
                ])

    def _generate_partial_report(self, error: Exception) -> PartialReport:
        """Generate a partial report when errors occur.
        
        Collects available data from state and creates a partial report
        with error details.
        
        Args:
            error: The exception that caused the failure
            
        Returns:
            PartialReport with available data and error information
            
        Requirements: 13.2
        """
        logger.info("Generating partial report with available data")
        
        # Collect error details
        error_detail = ErrorDetail(
            error_type=type(error).__name__,
            message=str(error),
            timestamp=datetime.now(),
            context={"stage": "pipeline_execution"}
        )
        
        # Try to retrieve whatever data is available
        categorized_txns = self.state_manager.get("categorized_transactions", [])
        analysis_dict = self.state_manager.get("analysis_report")
        final_report_dict = self.state_manager.get("final_report")
        
        # Determine what sections are missing
        missing_sections = []
        
        if not categorized_txns:
            missing_sections.append("Transaction Classification")
        
        if not analysis_dict:
            missing_sections.append("Spending Analysis")
        
        if not final_report_dict:
            missing_sections.append("Budget Recommendations")
            missing_sections.append("Expense Forecast")
        
        # Create a minimal final report with available data
        if final_report_dict:
            available_report = FinalReport(**final_report_dict)
        else:
            # Create minimal report structure
            from src.models.financial_models import (
                SpendingStats, AnalysisReport, ForecastReport
            )
            
            minimal_stats = SpendingStats(
                period_start=datetime.now(),
                period_end=datetime.now(),
                total_spending=0.0,
                category_totals={},
                category_averages={},
                transaction_counts={},
                top_merchants=[]
            )
            
            minimal_analysis = AnalysisReport(
                stats=minimal_stats,
                anomalies=[],
                monthly_trends={},
                generated_at=datetime.now()
            )
            
            minimal_forecast = ForecastReport(
                forecast_period="Next 3 months",
                monthly_projections={},
                confidence_intervals={},
                assumptions=["Forecast unavailable due to processing error"]
            )
            
            available_report = FinalReport(
                summary="Partial report - processing incomplete",
                transaction_count=len(categorized_txns),
                total_spending=0.0,
                analysis=minimal_analysis,
                recommendations=[],
                forecast=minimal_forecast,
                generated_at=datetime.now(),
                data_period="Unknown"
            )
        
        return PartialReport(
            status="partial",
            errors=[error_detail],
            available_data=available_report,
            missing_sections=missing_sections
        )

    def _save_partial_report(self, partial_report: PartialReport, output_dir: str) -> None:
        """Save partial report to file.
        
        Args:
            partial_report: PartialReport to save
            output_dir: Directory to save report
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        partial_path = output_path / f"partial_report_{timestamp}.json"
        
        with open(partial_path, 'w', encoding='utf-8') as f:
            json_str = partial_report.model_dump_json(indent=2)
            f.write(json_str)
        
        logger.info(f"Saved partial report to {partial_path}")
    
    def generate_investment_recommendations(
        self,
        investment_profile: InvestmentProfile,
        output_dir: Optional[str] = None
    ) -> InvestmentReport:
        """Generate investment recommendations based on spending analysis.
        
        Executes the Investment Advisor Agent after ensuring spending analysis
        is available in shared state. Integrates with Budget Advisor results
        for comprehensive financial planning.
        
        Args:
            investment_profile: User's investment profile with risk tolerance and goals
            output_dir: Optional directory for saving investment reports (default: ./output)
            
        Returns:
            InvestmentReport with personalized investment recommendations
            
        Raises:
            ValueError: If spending analysis is not available in shared state
            Exception: If critical error occurs during investment recommendation generation
            
        Requirements: 9.1, 9.5
        """
        start_time = datetime.now()
        output_dir = output_dir or "./output"
        
        logger.info("Starting Investment Advisor Agent")
        
        try:
            # Ensure spending analysis is available in shared state (Requirement 9.1)
            spending_analysis = self.state_manager.get('spending_analysis')
            if spending_analysis is None:
                logger.warning("Spending analysis not found in shared state")
                raise ValueError(
                    "Spending analysis must be completed before generating investment recommendations. "
                    "Please run process_transactions() first."
                )
            
            logger.info("Spending analysis retrieved from shared state")
            
            # Generate investment recommendations
            investment_report = self.investment_advisor.advise(
                profile=investment_profile,
                income=investment_profile.monthly_income,
                existing_portfolio=None,  # Can be extended to accept existing portfolio
                a2a_handler=self.a2a_handler  # Configure A2A protocol (Requirement 9.5)
            )
            
            logger.info("Investment recommendations generated successfully")
            
            # Save investment report
            report_path = self._save_investment_report(investment_report, output_dir)
            logger.info(f"Investment report saved to: {report_path}")
            
            return investment_report
            
        except ValueError as e:
            # Re-raise validation errors
            logger.error(f"Validation error: {str(e)}")
            raise
            
        except Exception as e:
            # Handle Investment Advisor errors gracefully (Requirement 9.5)
            logger.error(f"Investment Advisor execution failed: {str(e)}")
            
            # Attempt to generate partial investment report
            try:
                partial_report = self._generate_partial_investment_report(e)
                
                # Save partial report
                self._save_partial_investment_report(partial_report, output_dir)
                
                logger.info("Partial investment report generated with available data")
                raise
                
            except Exception as partial_error:
                logger.error(f"Failed to generate partial investment report: {str(partial_error)}")
                raise e
    
    def _save_investment_report(
        self,
        investment_report: InvestmentReport,
        output_dir: str
    ) -> str:
        """Save investment report in Markdown format.
        
        Args:
            investment_report: InvestmentReport to save
            output_dir: Directory to save report
            
        Returns:
            File path where report was saved
        """
        from src.agents.investment_advisor import ReportFormatter
        
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_path = output_path / f"investment_report_{timestamp}.md"
        
        # Format report as Markdown
        formatter = ReportFormatter()
        markdown_content = formatter.format_as_markdown(investment_report)
        
        # Save to file
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
        
        logger.info(f"Saved investment report to {report_path}")
        return str(report_path)
    
    def _generate_partial_investment_report(self, error: Exception) -> Dict[str, Any]:
        """Generate a partial investment report when errors occur.
        
        Collects available investment data from state and creates a partial report
        with error details.
        
        Args:
            error: The exception that caused the failure
            
        Returns:
            Dictionary with partial report data and error information
        """
        logger.info("Generating partial investment report with available data")
        
        # Collect error details
        error_detail = {
            "error_type": type(error).__name__,
            "message": str(error),
            "timestamp": datetime.now().isoformat(),
            "context": {"stage": "investment_advisor_execution"}
        }
        
        # Try to retrieve whatever data is available
        savings_capacity = self.state_manager.get("savings_capacity")
        investment_report = self.state_manager.get("investment_report")
        
        # Determine what sections are missing
        missing_sections = []
        
        if not savings_capacity:
            missing_sections.append("Savings Capacity Calculation")
        
        if not investment_report:
            missing_sections.append("Portfolio Allocation")
            missing_sections.append("Investment Suggestions")
            missing_sections.append("Return Projections")
            missing_sections.append("Risk Assessment")
            missing_sections.append("Action Plan")
        
        return {
            "status": "partial",
            "error": error_detail,
            "available_data": {
                "savings_capacity": savings_capacity,
                "investment_report": investment_report
            },
            "missing_sections": missing_sections
        }
    
    def _save_partial_investment_report(
        self, 
        partial_report: Dict[str, Any], 
        output_dir: str
    ) -> None:
        """Save partial investment report to file.
        
        Args:
            partial_report: Partial report dictionary to save
            output_dir: Directory to save report
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        partial_path = output_path / f"partial_investment_report_{timestamp}.json"
        
        with open(partial_path, 'w', encoding='utf-8') as f:
            json.dump(partial_report, f, indent=2, default=str)
        
        logger.info(f"Saved partial investment report to {partial_path}")
    
    def get_logs(self) -> List[Dict[str, Any]]:
        """Retrieve all logged agent activities.
        
        Returns:
            List of log entries from callback monitor
        """
        return self.callback_monitor.get_logs()
    
    def clear_state(self) -> None:
        """Clear all shared state data.
        
        Useful for resetting between multiple processing runs.
        """
        self.state_manager.clear()
        logger.info("State cleared")

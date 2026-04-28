"""Command-line interface for Smart Budget and Expense Advisor.

Provides a user-friendly CLI for processing financial transactions and
generating budget reports.

Requirements: 11.5
"""

import argparse
import logging
import sys
import signal
from pathlib import Path
from typing import List, Optional

from src.main_controller import MainController
from src.agents.investment_advisor import InvestmentAdvisorAgent
from src.models.investment_models import (
    InvestmentProfile,
    ExistingPortfolio,
    RiskProfile,
    InvestmentGoal,
    AssetClass,
)
from src.utils.state_manager import StateManager
from src.utils.callback_monitor import CallbackMonitor
from config.logging_config import setup_logging


# Version information
__version__ = "1.0.0"


class CLIError(Exception):
    """Custom exception for CLI-related errors."""
    pass


def parse_arguments(args: Optional[List[str]] = None) -> argparse.Namespace:
    """Parse command-line arguments.
    
    Args:
        args: Optional list of arguments (for testing). If None, uses sys.argv.
        
    Returns:
        Parsed arguments namespace
        
    Requirements: 11.5, 2.1, 14.2
    """
    parser = argparse.ArgumentParser(
        prog='smart-budget-advisor',
        description='AI-powered personal finance management system',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Budget Analysis
  %(prog)s data/transactions.csv
  %(prog)s data/transactions.json --output-dir reports
  %(prog)s data/transactions.csv -f json markdown -v
  
  # Investment Advisor
  %(prog)s invest --income 5000 --risk moderate --horizon 10
  %(prog)s invest --income 8000 --risk aggressive --horizon 20 --existing-portfolio
  %(prog)s invest --manual-expenses
        """
    )
    
    # Subparsers for different commands
    subparsers = parser.add_subparsers(dest='command', help='Command to execute')
    
    # Budget analysis command (default behavior)
    budget_parser = subparsers.add_parser(
        'budget',
        help='Analyze transactions and generate budget recommendations'
    )
    budget_parser.add_argument(
        'budget_input_file',
        type=str,
        help='Path to transaction data file (CSV or JSON)'
    )
    budget_parser.add_argument(
        '-o', '--output-dir',
        type=str,
        default='./output',
        help='Directory for saving reports (default: ./output)'
    )
    budget_parser.add_argument(
        '-f', '--output-formats',
        nargs='+',
        default=['json', 'markdown'],
        choices=['json', 'markdown', 'csv'],
        help='Output format(s) for reports (default: json markdown)'
    )
    
    # Investment advisor command
    invest_parser = subparsers.add_parser(
        'invest',
        help='Get personalized investment recommendations'
    )
    invest_parser.add_argument(
        '--income',
        type=float,
        help='Monthly income (required if not using --manual-expenses)'
    )
    invest_parser.add_argument(
        '--risk',
        type=str,
        choices=['conservative', 'moderate', 'aggressive'],
        help='Risk tolerance level'
    )
    invest_parser.add_argument(
        '--horizon',
        type=int,
        help='Investment horizon in years (1-40)'
    )
    invest_parser.add_argument(
        '--emergency-fund',
        type=float,
        default=0.0,
        help='Current emergency fund balance (default: 0)'
    )
    invest_parser.add_argument(
        '--tax-bracket',
        type=str,
        choices=['low', 'medium', 'high'],
        help='Tax bracket (optional)'
    )
    invest_parser.add_argument(
        '--existing-portfolio',
        action='store_true',
        help='Prompt for existing portfolio data'
    )
    invest_parser.add_argument(
        '--manual-expenses',
        action='store_true',
        help='Manually input income and expenses (if spending data unavailable)'
    )
    invest_parser.add_argument(
        '-o', '--output-dir',
        type=str,
        default='./output',
        help='Directory for saving reports (default: ./output)'
    )
    
    # Common arguments
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose logging output'
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version=f'%(prog)s {__version__}'
    )
    
    # Handle legacy behavior: if first arg looks like a file, treat as budget command
    # Get args from sys.argv if not provided
    if args is None:
        args = sys.argv[1:]
    
    if args and len(args) > 0 and not args[0].startswith('-') and args[0] not in ['budget', 'invest', '--help', '--version']:
        # Legacy mode: file path without subcommand
        # Insert 'budget' subcommand before the file path
        args = ['budget'] + list(args)
    
    parsed_args = parser.parse_args(args)
    
    # For budget subcommand, copy budget_input_file to input_file for backward compatibility
    if parsed_args.command == 'budget' and hasattr(parsed_args, 'budget_input_file'):
        parsed_args.input_file = parsed_args.budget_input_file
    
    return parsed_args


def validate_input_file(file_path: str) -> None:
    """Validate that input file exists and has supported format.
    
    Args:
        file_path: Path to input file
        
    Raises:
        CLIError: If file doesn't exist or has unsupported format
        
    Requirements: 11.5
    """
    path = Path(file_path)
    
    # Check if file exists
    if not path.exists():
        raise CLIError(f"Input file does not exist: {file_path}")
    
    # Check if it's a file (not a directory)
    if not path.is_file():
        raise CLIError(f"Path is not a file: {file_path}")
    
    # Check file extension
    supported_extensions = {'.csv', '.json'}
    if path.suffix.lower() not in supported_extensions:
        raise CLIError(
            f"Unsupported file format: {path.suffix}. "
            f"Supported formats: {', '.join(supported_extensions)}"
        )


def validate_output_formats(formats: List[str]) -> List[str]:
    """Validate and normalize output formats.
    
    Args:
        formats: List of output format strings
        
    Returns:
        List of validated and normalized format strings
        
    Raises:
        CLIError: If any format is invalid
        
    Requirements: 11.5
    """
    if not formats:
        raise CLIError("At least one output format must be specified")
    
    valid_formats = {'json', 'markdown', 'csv'}
    normalized_formats = []
    
    for fmt in formats:
        fmt_lower = fmt.lower()
        if fmt_lower not in valid_formats:
            raise CLIError(
                f"Invalid output format: {fmt}. "
                f"Valid formats: {', '.join(sorted(valid_formats))}"
            )
        if fmt_lower not in normalized_formats:
            normalized_formats.append(fmt_lower)
    
    return normalized_formats


def setup_signal_handlers():
    """Set up signal handlers for graceful shutdown.
    
    Handles SIGINT (Ctrl+C) and SIGTERM signals.
    
    Requirements: 11.5
    """
    def signal_handler(signum, frame):
        """Handle interrupt signals gracefully."""
        print("\n\nInterrupt received. Shutting down gracefully...")
        sys.exit(130)  # Standard exit code for SIGINT
    
    signal.signal(signal.SIGINT, signal_handler)
    if hasattr(signal, 'SIGTERM'):
        signal.signal(signal.SIGTERM, signal_handler)


def print_progress(message: str, verbose: bool = False) -> None:
    """Print progress message if verbose mode is enabled.
    
    Args:
        message: Progress message to print
        verbose: Whether verbose mode is enabled
        
    Requirements: 11.5
    """
    if verbose:
        print(f"[INFO] {message}")


def print_summary(report, verbose: bool = False) -> None:
    """Print summary of processing results.
    
    Args:
        report: FinalReport object with results
        verbose: Whether to print detailed summary
        
    Requirements: 11.5
    """
    print("\n" + "="*60)
    print("PROCESSING COMPLETE")
    print("="*60)
    print(f"Transactions processed: {report.transaction_count}")
    print(f"Total spending: ${report.total_spending:,.2f}")
    print(f"Anomalies detected: {len(report.analysis.anomalies)}")
    print(f"Recommendations: {len(report.recommendations)}")
    
    if verbose and report.recommendations:
        print("\nTop Recommendations:")
        for i, rec in enumerate(report.recommendations[:3], 1):
            print(f"  {i}. {rec.category.value}: Save ${rec.potential_savings:,.2f}")
    
    print("="*60 + "\n")


def prompt_investment_profile(args: argparse.Namespace) -> InvestmentProfile:
    """Prompt user for investment profile inputs.
    
    Args:
        args: Parsed command-line arguments
        
    Returns:
        InvestmentProfile object with user inputs
        
    Requirements: 2.1
    """
    print("\n" + "="*60)
    print("INVESTMENT PROFILE")
    print("="*60)
    
    # Risk tolerance
    if args.risk:
        risk_map = {
            'conservative': RiskProfile.CONSERVATIVE,
            'moderate': RiskProfile.MODERATE,
            'aggressive': RiskProfile.AGGRESSIVE
        }
        risk_tolerance = risk_map[args.risk.lower()]
        print(f"Risk Tolerance: {risk_tolerance.value}")
    else:
        print("\nRisk Tolerance:")
        print("  1. Conservative - Prioritize capital preservation")
        print("  2. Moderate - Balance growth and stability")
        print("  3. Aggressive - Maximize growth potential")
        while True:
            choice = input("Select risk tolerance (1-3): ").strip()
            if choice == '1':
                risk_tolerance = RiskProfile.CONSERVATIVE
                break
            elif choice == '2':
                risk_tolerance = RiskProfile.MODERATE
                break
            elif choice == '3':
                risk_tolerance = RiskProfile.AGGRESSIVE
                break
            else:
                print("Invalid choice. Please enter 1, 2, or 3.")
    
    # Investment horizon
    if args.horizon:
        investment_horizon = args.horizon
        print(f"Investment Horizon: {investment_horizon} years")
    else:
        while True:
            try:
                horizon_input = input("\nInvestment horizon in years (1-40): ").strip()
                investment_horizon = int(horizon_input)
                if 1 <= investment_horizon <= 40:
                    break
                else:
                    print("Please enter a value between 1 and 40.")
            except ValueError:
                print("Invalid input. Please enter a number.")
    
    # Investment goals
    print("\nInvestment Goals (select all that apply):")
    print("  1. Retirement")
    print("  2. Wealth Building")
    print("  3. Education")
    print("  4. Home Purchase")
    print("  5. Income Generation")
    
    goals_input = input("Enter goal numbers separated by commas (e.g., 1,2,5): ").strip()
    goal_map = {
        '1': InvestmentGoal.RETIREMENT,
        '2': InvestmentGoal.WEALTH_BUILDING,
        '3': InvestmentGoal.EDUCATION,
        '4': InvestmentGoal.HOME_PURCHASE,
        '5': InvestmentGoal.INCOME_GENERATION
    }
    
    investment_goals = []
    for choice in goals_input.split(','):
        choice = choice.strip()
        if choice in goal_map:
            investment_goals.append(goal_map[choice])
    
    if not investment_goals:
        # Default to wealth building if no valid goals selected
        investment_goals = [InvestmentGoal.WEALTH_BUILDING]
        print("No valid goals selected. Defaulting to Wealth Building.")
    
    # Monthly income
    if args.income:
        monthly_income = args.income
        print(f"Monthly Income: ${monthly_income:,.2f}")
    else:
        while True:
            try:
                income_input = input("\nMonthly income: $").strip()
                monthly_income = float(income_input)
                if monthly_income > 0:
                    break
                else:
                    print("Income must be greater than 0.")
            except ValueError:
                print("Invalid input. Please enter a number.")
    
    # Emergency fund
    current_emergency_fund = args.emergency_fund
    if current_emergency_fund == 0.0:
        try:
            fund_input = input(f"\nCurrent emergency fund balance (default: $0): $").strip()
            if fund_input:
                current_emergency_fund = float(fund_input)
        except ValueError:
            print("Invalid input. Using default of $0.")
    
    # Tax bracket
    tax_bracket = args.tax_bracket
    if not tax_bracket:
        print("\nTax Bracket (optional):")
        print("  1. Low")
        print("  2. Medium")
        print("  3. High")
        print("  (Press Enter to skip)")
        choice = input("Select tax bracket (1-3 or Enter): ").strip()
        if choice == '1':
            tax_bracket = 'low'
        elif choice == '2':
            tax_bracket = 'medium'
        elif choice == '3':
            tax_bracket = 'high'
    
    print("="*60 + "\n")
    
    return InvestmentProfile(
        risk_tolerance=risk_tolerance,
        investment_horizon_years=investment_horizon,
        investment_goals=investment_goals,
        monthly_income=monthly_income,
        current_emergency_fund=current_emergency_fund,
        tax_bracket=tax_bracket
    )


def prompt_existing_portfolio() -> Optional[ExistingPortfolio]:
    """Prompt user for existing portfolio data.
    
    Returns:
        ExistingPortfolio object or None if user skips
        
    Requirements: 2.1
    """
    print("\n" + "="*60)
    print("EXISTING PORTFOLIO")
    print("="*60)
    print("\nDo you have existing investments to include?")
    choice = input("Enter 'yes' to provide portfolio data, or press Enter to skip: ").strip().lower()
    
    if choice not in ['yes', 'y']:
        return None
    
    print("\nEnter your current holdings by asset class.")
    print("Available asset classes:")
    print("  1. Stocks")
    print("  2. Bonds")
    print("  3. Gold")
    print("  4. Real Estate")
    print("  5. Cash")
    print("  6. Cryptocurrency")
    print("  7. Commodities")
    
    asset_map = {
        '1': AssetClass.STOCKS,
        '2': AssetClass.BONDS,
        '3': AssetClass.GOLD,
        '4': AssetClass.REAL_ESTATE,
        '5': AssetClass.CASH,
        '6': AssetClass.CRYPTO,
        '7': AssetClass.COMMODITIES
    }
    
    holdings = {}
    total_value = 0.0
    
    print("\nEnter holdings (press Enter with no input to finish):")
    while True:
        asset_input = input("Asset class number (1-7 or Enter to finish): ").strip()
        if not asset_input:
            break
        
        if asset_input not in asset_map:
            print("Invalid asset class. Please enter 1-7.")
            continue
        
        asset_class = asset_map[asset_input]
        
        try:
            amount_input = input(f"Amount in {asset_class.value}: $").strip()
            amount = float(amount_input)
            if amount > 0:
                holdings[asset_class] = amount
                total_value += amount
                print(f"Added ${amount:,.2f} in {asset_class.value}")
            else:
                print("Amount must be greater than 0.")
        except ValueError:
            print("Invalid amount. Skipping this entry.")
    
    if not holdings:
        print("No holdings entered.")
        return None
    
    print(f"\nTotal portfolio value: ${total_value:,.2f}")
    print("="*60 + "\n")
    
    return ExistingPortfolio(
        holdings=holdings,
        total_value=total_value
    )


def prompt_manual_expenses() -> tuple[float, float]:
    """Prompt user to manually input income and expenses.
    
    Returns:
        Tuple of (monthly_income, monthly_expenses)
        
    Requirements: 14.2
    """
    print("\n" + "="*60)
    print("MANUAL INCOME & EXPENSES")
    print("="*60)
    print("\nSince spending data is unavailable, please provide your financial information manually.")
    
    while True:
        try:
            income_input = input("\nMonthly income: $").strip()
            monthly_income = float(income_input)
            if monthly_income > 0:
                break
            else:
                print("Income must be greater than 0.")
        except ValueError:
            print("Invalid input. Please enter a number.")
    
    while True:
        try:
            expenses_input = input("Total monthly expenses: $").strip()
            monthly_expenses = float(expenses_input)
            if monthly_expenses >= 0:
                break
            else:
                print("Expenses must be 0 or greater.")
        except ValueError:
            print("Invalid input. Please enter a number.")
    
    print("="*60 + "\n")
    
    return monthly_income, monthly_expenses


def display_investment_recommendations(report, output_dir: str) -> None:
    """Display investment recommendations summary.
    
    Args:
        report: InvestmentReport object
        output_dir: Directory where report was saved
        
    Requirements: 2.1
    """
    print("\n" + "="*60)
    print("INVESTMENT RECOMMENDATIONS")
    print("="*60)
    
    # Savings capacity
    print(f"\nMonthly Income: ${report.savings_capacity.monthly_income:,.2f}")
    print(f"Monthly Expenses: ${report.savings_capacity.monthly_expenses:,.2f}")
    print(f"Disposable Income: ${report.savings_capacity.disposable_income:,.2f}")
    print(f"Investable Amount: ${report.savings_capacity.investable_amount:,.2f}/month")
    
    if report.savings_capacity.emergency_fund_allocation > 0:
        print(f"\nEmergency Fund Status:")
        print(f"  Current: ${report.savings_capacity.current_emergency_fund:,.2f}")
        print(f"  Target: ${report.savings_capacity.emergency_fund_target:,.2f}")
        print(f"  Monthly Allocation: ${report.savings_capacity.emergency_fund_allocation:,.2f}")
    
    # Portfolio allocation
    print(f"\nPortfolio Allocation:")
    print(f"  Total Investment: ${report.portfolio_allocation.total_investment:,.2f}")
    print(f"  Diversification Score: {report.portfolio_allocation.diversification_score:.2f}")
    print(f"\n  Asset Allocation:")
    for asset, pct in sorted(report.portfolio_allocation.allocations.items(), 
                             key=lambda x: x[1], reverse=True):
        amount = report.portfolio_allocation.dollar_amounts[asset]
        print(f"    {asset.value}: {pct:.1f}% (${amount:,.2f})")
    
    # Investment suggestions
    print(f"\nInvestment Suggestions ({len(report.investment_suggestions)} total):")
    for i, suggestion in enumerate(report.investment_suggestions[:5], 1):
        print(f"\n  {i}. {suggestion.asset_class.value}: {suggestion.specific_vehicle}")
        print(f"     Amount: ${suggestion.dollar_amount:,.2f} ({suggestion.allocation_percentage:.1f}%)")
        print(f"     Platforms: {', '.join(suggestion.platform_recommendations[:3])}")
    
    if len(report.investment_suggestions) > 5:
        print(f"\n  ... and {len(report.investment_suggestions) - 5} more suggestions")
    
    # Return projections
    print(f"\nReturn Projections ({report.return_projections.investment_horizon_years} years):")
    years_to_show = [1, 5, 10, report.return_projections.investment_horizon_years]
    years_to_show = [y for y in years_to_show if y <= report.return_projections.investment_horizon_years]
    years_to_show = sorted(set(years_to_show))
    
    for year in years_to_show:
        if year in report.return_projections.expected_scenario:
            conservative = report.return_projections.conservative_scenario.get(year, 0)
            expected = report.return_projections.expected_scenario.get(year, 0)
            optimistic = report.return_projections.optimistic_scenario.get(year, 0)
            print(f"  Year {year}: ${conservative:,.0f} - ${expected:,.0f} - ${optimistic:,.0f}")
    
    # Risk assessment
    print(f"\nRisk Assessment:")
    print(f"  Risk Level: {report.risk_assessment.risk_level}")
    print(f"  Portfolio Volatility: {report.risk_assessment.portfolio_volatility:.2f}%")
    if report.risk_assessment.sharpe_ratio:
        print(f"  Sharpe Ratio: {report.risk_assessment.sharpe_ratio:.2f}")
    
    if report.risk_assessment.horizon_risk_warning:
        print(f"\n  ⚠️  {report.risk_assessment.horizon_risk_warning}")
    
    # Action plan
    print(f"\nNext Steps ({len(report.action_plan.steps)} total):")
    for i, step in enumerate(report.action_plan.steps[:3], 1):
        print(f"  {i}. [{step.priority}] {step.description}")
        print(f"     Timeline: {step.timeline}")
    
    if len(report.action_plan.steps) > 3:
        print(f"\n  ... and {len(report.action_plan.steps) - 3} more steps")
    
    print("\n" + "="*60)
    print(f"\nFull report saved to: {output_dir}/")
    print("="*60 + "\n")


def run_investment_advisor(args: argparse.Namespace) -> int:
    """Run the investment advisor command.
    
    Args:
        args: Parsed command-line arguments
        
    Returns:
        Exit code (0 for success, non-zero for failure)
        
    Requirements: 2.1, 14.2
    """
    try:
        # Set up logging
        log_level = logging.DEBUG if args.verbose else logging.INFO
        setup_logging(level=log_level)
        logger = logging.getLogger(__name__)
        
        print("\n" + "="*60)
        print("INVESTMENT ADVISOR")
        print("="*60)
        
        # Prompt for investment profile
        profile = prompt_investment_profile(args)
        
        # Prompt for existing portfolio if requested
        existing_portfolio = None
        if args.existing_portfolio:
            existing_portfolio = prompt_existing_portfolio()
        
        # Handle manual expenses if needed
        manual_income = None
        manual_expenses = None
        if args.manual_expenses:
            manual_income, manual_expenses = prompt_manual_expenses()
            # Update profile with manual income if provided
            if manual_income:
                profile.monthly_income = manual_income
        
        # Initialize components
        print_progress("Initializing Investment Advisor...", args.verbose)
        log_file = Path("logs") / "agent_activities.log"
        state_manager = StateManager()
        callback_monitor = CallbackMonitor(log_file=log_file)
        
        # If manual expenses provided, create a mock spending analysis
        if manual_expenses is not None:
            from src.models.financial_models import AnalysisReport, SpendingStats, TransactionCategory
            # Create minimal spending analysis with manual expenses
            mock_stats = SpendingStats(
                total_spending=manual_expenses,
                category_totals={TransactionCategory.OTHER: manual_expenses},
                average_transaction=manual_expenses,
                transaction_count=1
            )
            mock_analysis = AnalysisReport(
                stats=mock_stats,
                trends=[],
                anomalies=[],
                insights=[]
            )
            state_manager.set_state('spending_analysis', mock_analysis)
        
        # Initialize Investment Advisor Agent
        advisor = InvestmentAdvisorAgent(
            state_manager=state_manager,
            callback_monitor=callback_monitor
        )
        
        # Generate recommendations
        print("\nGenerating investment recommendations...")
        print_progress("Analyzing savings capacity...", args.verbose)
        print_progress("Creating portfolio allocation...", args.verbose)
        print_progress("Retrieving market data...", args.verbose)
        print_progress("Generating investment suggestions...", args.verbose)
        print_progress("Calculating projections...", args.verbose)
        
        report = advisor.advise(
            profile=profile,
            income=profile.monthly_income,
            existing_portfolio=existing_portfolio
        )
        
        # Display recommendations
        display_investment_recommendations(report, args.output_dir)
        
        # Save report to file using ReportFormatter
        from src.agents.investment_advisor import ReportFormatter
        
        output_path = Path(args.output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        formatter = ReportFormatter(output_dir=str(output_path))
        report_file = formatter.save_report_to_file(report)
        
        print(f"\n✓ Full report saved to: {report_file}")
        
        if args.verbose:
            print(f"\nLogs available at: {log_file}")
        
        logger.info("Investment Advisor execution completed successfully")
        return 0
        
    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user.", file=sys.stderr)
        return 130
        
    except Exception as e:
        print(f"\nError: {e}", file=sys.stderr)
        logger = logging.getLogger(__name__)
        logger.exception("Error in Investment Advisor")
        return 1


def main(argv: Optional[List[str]] = None) -> int:
    """Main entry point for CLI.
    
    Args:
        argv: Optional command-line arguments (for testing)
        
    Returns:
        Exit code (0 for success, non-zero for failure)
        
    Requirements: 11.5, 2.1, 14.2
    """
    try:
        # Parse arguments
        args = parse_arguments(argv)
        
        # Set up signal handlers
        setup_signal_handlers()
        
        # Route to appropriate command
        if args.command == 'invest':
            return run_investment_advisor(args)
        elif args.command == 'budget' or hasattr(args, 'input_file'):
            return run_budget_analysis(args)
        else:
            print("Error: No command specified. Use 'budget' or 'invest'.", file=sys.stderr)
            return 1
        
    except CLIError as e:
        print(f"\nError: {e}", file=sys.stderr)
        return 1
        
    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user.", file=sys.stderr)
        return 130
        
    except Exception as e:
        print(f"\nUnexpected error: {e}", file=sys.stderr)
        logger = logging.getLogger(__name__)
        logger.exception("Unexpected error in CLI")
        return 1


def run_budget_analysis(args: argparse.Namespace) -> int:
    """Run the budget analysis command.
    
    Args:
        args: Parsed command-line arguments
        
    Returns:
        Exit code (0 for success, non-zero for failure)
        
    Requirements: 11.5
    """
    try:
        # Set up logging
        log_level = logging.DEBUG if args.verbose else logging.INFO
        setup_logging(level=log_level)
        logger = logging.getLogger(__name__)
        
        # Validate input file
        print_progress("Validating input file...", args.verbose)
        validate_input_file(args.input_file)
        
        # Validate output formats
        print_progress("Validating output formats...", args.verbose)
        output_formats = validate_output_formats(args.output_formats)
        
        # Print configuration
        print("\n" + "="*60)
        print("SMART BUDGET AND EXPENSE ADVISOR")
        print("="*60)
        print(f"Input file: {args.input_file}")
        print(f"Output directory: {args.output_dir}")
        print(f"Output formats: {', '.join(output_formats)}")
        print(f"Verbose mode: {'enabled' if args.verbose else 'disabled'}")
        print("="*60 + "\n")
        
        # Initialize controller
        print_progress("Initializing system...", args.verbose)
        log_file = Path("logs") / "agent_activities.log"
        controller = MainController(log_file=log_file)
        
        # Process transactions
        print("Processing transactions...")
        print_progress("Step 1: Classifying transactions", args.verbose)
        print_progress("Step 2: Analyzing spending patterns", args.verbose)
        print_progress("Step 3: Generating recommendations", args.verbose)
        
        final_report = controller.process_transactions(
            input_file=args.input_file,
            output_dir=args.output_dir,
            output_formats=output_formats
        )
        
        # Print summary
        print_summary(final_report, args.verbose)
        
        # Print output file locations
        print(f"Reports saved to: {args.output_dir}/")
        
        if args.verbose:
            print(f"\nLogs available at: {log_file}")
        
        logger.info("CLI execution completed successfully")
        return 0
        
    except CLIError as e:
        print(f"\nError: {e}", file=sys.stderr)
        return 1
        
    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user.", file=sys.stderr)
        return 130
        
    except Exception as e:
        print(f"\nUnexpected error: {e}", file=sys.stderr)
        logger = logging.getLogger(__name__)
        logger.exception("Unexpected error in CLI")
        return 1


def cli_entry_point():
    """Entry point for console script.
    
    This function is called when the package is installed and
    the 'smart-budget-advisor' command is run.
    """
    sys.exit(main())


if __name__ == '__main__':
    sys.exit(main())

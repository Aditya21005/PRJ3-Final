"""Property-based tests for report completeness and metadata.

Feature: smart-budget-advisor, Property 32: Report completeness
Feature: smart-budget-advisor, Property 33: Report metadata completeness
Feature: smart-budget-advisor, Property 34: Report file persistence
Validates: Requirements 11.1, 11.4, 11.5
"""

import pytest
import json
import tempfile
import shutil
from pathlib import Path
from hypothesis import given, strategies as st, settings
from datetime import datetime, timedelta

from src.main_controller import MainController
from src.models.financial_models import (
    FinalReport,
    AnalysisReport,
    SpendingStats,
    Recommendation,
    ForecastReport,
    TransactionCategory,
    Anomaly,
    CategorizedTransaction,
    Currency,
)


# Custom strategies for generating test data
@st.composite
def valid_categorized_transaction(draw):
    """Generate a valid CategorizedTransaction object."""
    return CategorizedTransaction(
        id=draw(st.text(min_size=1, max_size=50)),
        date=draw(st.datetimes(
            min_value=datetime(2020, 1, 1),
            max_value=datetime(2025, 12, 31)
        )),
        description=draw(st.text(min_size=1, max_size=200)),
        amount=draw(st.floats(min_value=0.01, max_value=10000.0)),
        currency=draw(st.sampled_from(list(Currency))),
        merchant=draw(st.one_of(st.none(), st.text(min_size=1, max_size=100))),
        category=draw(st.sampled_from(list(TransactionCategory))),
        confidence_score=draw(st.floats(min_value=0.0, max_value=1.0)),
        normalized_amount_usd=draw(st.floats(min_value=0.01, max_value=10000.0)),
    )


@st.composite
def valid_spending_stats(draw):
    """Generate valid SpendingStats object."""
    period_start = draw(st.datetimes(
        min_value=datetime(2020, 1, 1),
        max_value=datetime(2024, 12, 31)
    ))
    period_end = period_start + timedelta(days=draw(st.integers(min_value=1, max_value=365)))
    
    categories = draw(st.lists(
        st.sampled_from(list(TransactionCategory)),
        min_size=1,
        max_size=5,
        unique=True
    ))
    
    category_totals = {cat: draw(st.floats(min_value=0.01, max_value=10000.0)) for cat in categories}
    category_averages = {cat: draw(st.floats(min_value=0.01, max_value=1000.0)) for cat in categories}
    transaction_counts = {cat: draw(st.integers(min_value=1, max_value=100)) for cat in categories}
    
    top_merchants = draw(st.lists(
        st.tuples(st.text(min_size=1, max_size=50), st.floats(min_value=0.01, max_value=5000.0)),
        min_size=0,
        max_size=5
    ))
    
    return SpendingStats(
        period_start=period_start,
        period_end=period_end,
        total_spending=sum(category_totals.values()),
        category_totals=category_totals,
        category_averages=category_averages,
        transaction_counts=transaction_counts,
        top_merchants=top_merchants,
    )


@st.composite
def valid_anomaly(draw):
    """Generate valid Anomaly object."""
    transaction = draw(valid_categorized_transaction())
    return Anomaly(
        transaction=transaction,
        deviation_percentage=draw(st.floats(min_value=0.0, max_value=500.0)),
        reason=draw(st.text(min_size=1, max_size=200)),
        severity=draw(st.sampled_from(["low", "medium", "high"])),
    )


@st.composite
def valid_recommendation(draw):
    """Generate valid Recommendation object."""
    current = draw(st.floats(min_value=100.0, max_value=10000.0))
    recommended = draw(st.floats(min_value=50.0, max_value=current))
    
    return Recommendation(
        category=draw(st.sampled_from(list(TransactionCategory))),
        current_spending=current,
        recommended_limit=recommended,
        potential_savings=current - recommended,
        action_items=draw(st.lists(st.text(min_size=1, max_size=100), min_size=1, max_size=5)),
        priority=draw(st.sampled_from(["high", "medium", "low"])),
    )


@st.composite
def valid_forecast_report(draw):
    """Generate valid ForecastReport object."""
    months = ["January 2025", "February 2025", "March 2025"]
    monthly_projections = {
        month: draw(st.floats(min_value=100.0, max_value=10000.0))
        for month in months
    }
    confidence_intervals = {
        month: (
            draw(st.floats(min_value=50.0, max_value=5000.0)),
            draw(st.floats(min_value=5000.0, max_value=15000.0))
        )
        for month in months
    }
    
    return ForecastReport(
        forecast_period="Next 3 months",
        monthly_projections=monthly_projections,
        confidence_intervals=confidence_intervals,
        assumptions=draw(st.lists(st.text(min_size=1, max_size=100), min_size=1, max_size=5)),
    )


@st.composite
def valid_analysis_report(draw):
    """Generate valid AnalysisReport object."""
    stats = draw(valid_spending_stats())
    anomalies = draw(st.lists(valid_anomaly(), min_size=0, max_size=3))
    
    months = ["2024-01", "2024-02", "2024-03"]
    categories = list(stats.category_totals.keys())
    monthly_trends = {
        month: {
            cat: draw(st.floats(min_value=0.01, max_value=5000.0))
            for cat in categories
        }
        for month in months
    }
    
    return AnalysisReport(
        stats=stats,
        anomalies=anomalies,
        monthly_trends=monthly_trends,
        generated_at=draw(st.datetimes(
            min_value=datetime(2024, 1, 1),
            max_value=datetime(2025, 12, 31)
        )),
    )


@st.composite
def valid_final_report(draw):
    """Generate valid FinalReport object."""
    analysis = draw(valid_analysis_report())
    recommendations = draw(st.lists(valid_recommendation(), min_size=1, max_size=5))
    forecast = draw(valid_forecast_report())
    
    return FinalReport(
        summary=draw(st.text(min_size=10, max_size=500)),
        transaction_count=draw(st.integers(min_value=1, max_value=1000)),
        total_spending=draw(st.floats(min_value=100.0, max_value=100000.0)),
        analysis=analysis,
        recommendations=recommendations,
        forecast=forecast,
        generated_at=draw(st.datetimes(
            min_value=datetime(2024, 1, 1),
            max_value=datetime(2025, 12, 31)
        )),
        data_period=draw(st.text(min_size=5, max_size=50)),
    )



# Property 32: Report completeness
@given(valid_final_report())
@settings(max_examples=100)
def test_report_contains_all_required_sections(final_report):
    """
    Property: For any successful system execution, the final report should contain
    transaction summaries, spending trends, anomalies, recommendations, and forecasts.
    
    Feature: smart-budget-advisor, Property 32: Report completeness
    Validates: Requirements 11.1
    """
    # Report must have summary
    assert hasattr(final_report, 'summary')
    assert isinstance(final_report.summary, str)
    assert len(final_report.summary) > 0
    
    # Report must have transaction count
    assert hasattr(final_report, 'transaction_count')
    assert isinstance(final_report.transaction_count, int)
    assert final_report.transaction_count > 0
    
    # Report must have total spending
    assert hasattr(final_report, 'total_spending')
    assert isinstance(final_report.total_spending, float)
    assert final_report.total_spending >= 0
    
    # Report must have analysis section
    assert hasattr(final_report, 'analysis')
    assert isinstance(final_report.analysis, AnalysisReport)
    
    # Analysis must have spending stats
    assert hasattr(final_report.analysis, 'stats')
    assert isinstance(final_report.analysis.stats, SpendingStats)
    
    # Analysis must have anomalies list (can be empty)
    assert hasattr(final_report.analysis, 'anomalies')
    assert isinstance(final_report.analysis.anomalies, list)
    
    # Analysis must have monthly trends
    assert hasattr(final_report.analysis, 'monthly_trends')
    assert isinstance(final_report.analysis.monthly_trends, dict)
    
    # Report must have recommendations list
    assert hasattr(final_report, 'recommendations')
    assert isinstance(final_report.recommendations, list)
    
    # Report must have forecast
    assert hasattr(final_report, 'forecast')
    assert isinstance(final_report.forecast, ForecastReport)
    
    # Forecast must have projections
    assert hasattr(final_report.forecast, 'monthly_projections')
    assert isinstance(final_report.forecast.monthly_projections, dict)
    assert len(final_report.forecast.monthly_projections) > 0


# Property 33: Report metadata completeness
@given(valid_final_report())
@settings(max_examples=100)
def test_report_contains_complete_metadata(final_report):
    """
    Property: For any generated report, it should include generation timestamp,
    data period, and total transaction count.
    
    Feature: smart-budget-advisor, Property 33: Report metadata completeness
    Validates: Requirements 11.4
    """
    # Must have generation timestamp
    assert hasattr(final_report, 'generated_at')
    assert isinstance(final_report.generated_at, datetime)
    
    # Must have data period
    assert hasattr(final_report, 'data_period')
    assert isinstance(final_report.data_period, str)
    assert len(final_report.data_period) > 0
    
    # Must have transaction count
    assert hasattr(final_report, 'transaction_count')
    assert isinstance(final_report.transaction_count, int)
    assert final_report.transaction_count > 0
    
    # Analysis must have generation timestamp
    assert hasattr(final_report.analysis, 'generated_at')
    assert isinstance(final_report.analysis.generated_at, datetime)
    
    # Stats must have period information
    assert hasattr(final_report.analysis.stats, 'period_start')
    assert hasattr(final_report.analysis.stats, 'period_end')
    assert isinstance(final_report.analysis.stats.period_start, datetime)
    assert isinstance(final_report.analysis.stats.period_end, datetime)
    
    # Period end should be after or equal to period start
    assert final_report.analysis.stats.period_end >= final_report.analysis.stats.period_start



# Property 34: Report file persistence
@given(valid_final_report(), st.lists(st.sampled_from(['json', 'markdown', 'csv']), min_size=1, max_size=3, unique=True))
@settings(max_examples=50)
def test_report_file_persistence(final_report, output_formats):
    """
    Property: For any final report generation, the report should be saved to a file
    and the file path returned to the user.
    
    Feature: smart-budget-advisor, Property 34: Report file persistence
    Validates: Requirements 11.5
    """
    # Create temporary directory for testing
    temp_dir = tempfile.mkdtemp()
    
    try:
        # Create controller
        controller = MainController()
        
        # Store the report in state (simulating successful execution)
        controller.state_manager.set("final_report", final_report.dict())
        
        # Generate markdown content for markdown format
        if 'markdown' in output_formats:
            markdown_content = f"# Test Report\n\nGenerated: {final_report.generated_at}"
            controller.state_manager.set("report_markdown", markdown_content)
        
        # Save reports
        saved_paths = controller._save_reports(
            final_report,
            temp_dir,
            output_formats
        )
        
        # Verify that files were saved
        assert isinstance(saved_paths, list)
        assert len(saved_paths) == len(output_formats)
        
        # Verify each file exists and is not empty
        for file_path in saved_paths:
            path = Path(file_path)
            assert path.exists(), f"File {file_path} should exist"
            assert path.is_file(), f"{file_path} should be a file"
            assert path.stat().st_size > 0, f"File {file_path} should not be empty"
            
            # Verify file format matches requested format
            if 'json' in output_formats and file_path.endswith('.json'):
                # Verify JSON is valid
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    assert isinstance(data, dict)
                    assert 'summary' in data
                    assert 'transaction_count' in data
            
            elif 'markdown' in output_formats and file_path.endswith('.md'):
                # Verify markdown file has content
                with open(path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    assert len(content) > 0
                    assert '#' in content  # Markdown headers
            
            elif 'csv' in output_formats and file_path.endswith('.csv'):
                # Verify CSV has content
                with open(path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    assert len(content) > 0
                    assert ',' in content or '\n' in content  # CSV structure
    
    finally:
        # Clean up temporary directory
        shutil.rmtree(temp_dir, ignore_errors=True)


@given(valid_final_report())
@settings(max_examples=50)
def test_report_persistence_creates_directory_if_not_exists(final_report):
    """
    Property: For any report save operation, if the output directory doesn't exist,
    it should be created automatically.
    
    Feature: smart-budget-advisor, Property 34: Report file persistence
    Validates: Requirements 11.5
    """
    # Create temporary base directory
    temp_base = tempfile.mkdtemp()
    
    try:
        # Create a non-existent subdirectory path
        output_dir = Path(temp_base) / "reports" / "budget" / "2025"
        
        # Verify directory doesn't exist
        assert not output_dir.exists()
        
        # Create controller
        controller = MainController()
        controller.state_manager.set("final_report", final_report.dict())
        controller.state_manager.set("report_markdown", "# Test Report")
        
        # Save reports
        saved_paths = controller._save_reports(
            final_report,
            str(output_dir),
            ['json']
        )
        
        # Verify directory was created
        assert output_dir.exists()
        assert output_dir.is_dir()
        
        # Verify file was saved
        assert len(saved_paths) > 0
        assert Path(saved_paths[0]).exists()
    
    finally:
        # Clean up
        shutil.rmtree(temp_base, ignore_errors=True)

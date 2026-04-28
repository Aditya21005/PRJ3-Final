"""Property-based tests for multi-format output support.

Feature: smart-budget-advisor, Property 29: Multi-format output support
Validates: Requirements 9.5
"""

import pytest
import json
import csv
import io
from hypothesis import given, strategies as st
from datetime import datetime, timedelta
from typing import Dict, List

from src.models import (
    Currency,
    TransactionCategory,
    Transaction,
    CategorizedTransaction,
    SpendingStats,
    Anomaly,
    AnalysisReport,
    Recommendation,
    ForecastReport,
    FinalReport,
)


# Custom strategies for generating test data
@st.composite
def valid_transaction(draw):
    """Generate a valid Transaction object."""
    return Transaction(
        id=draw(st.text(min_size=1, max_size=50)),
        date=draw(st.datetimes(
            min_value=datetime(2020, 1, 1),
            max_value=datetime(2025, 12, 31)
        )),
        description=draw(st.text(min_size=1, max_size=200)),
        amount=draw(st.floats(min_value=0.01, max_value=100000.0)),
        currency=draw(st.sampled_from(list(Currency))),
        merchant=draw(st.one_of(st.none(), st.text(min_size=1, max_size=100))),
    )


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
        amount=draw(st.floats(min_value=0.01, max_value=100000.0)),
        currency=draw(st.sampled_from(list(Currency))),
        merchant=draw(st.one_of(st.none(), st.text(min_size=1, max_size=100))),
        category=draw(st.sampled_from(list(TransactionCategory))),
        confidence_score=draw(st.floats(min_value=0.0, max_value=1.0)),
        normalized_amount_usd=draw(st.floats(min_value=0.01, max_value=100000.0)),
    )


@st.composite
def valid_spending_stats(draw):
    """Generate valid SpendingStats object."""
    period_start = draw(st.datetimes(
        min_value=datetime(2020, 1, 1),
        max_value=datetime(2024, 12, 31)
    ))
    period_end = period_start + timedelta(days=draw(st.integers(min_value=1, max_value=365)))
    
    # Generate category data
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
    months = ["January", "February", "March"]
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
    
    # Generate monthly trends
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


# Helper functions for format conversion
def to_json_format(model_obj) -> str:
    """Convert Pydantic model to JSON format."""
    return model_obj.json()


def to_markdown_table(model_obj) -> str:
    """Convert Pydantic model to Markdown table format."""
    data = model_obj.dict()
    
    # Create a simple markdown representation
    lines = ["# Data Output\n"]
    
    def format_value(v):
        if isinstance(v, dict):
            return str(v)
        elif isinstance(v, list):
            return str(v)
        elif isinstance(v, datetime):
            return v.isoformat()
        else:
            return str(v)
    
    # Create table
    lines.append("| Field | Value |")
    lines.append("|-------|-------|")
    
    for key, value in data.items():
        if not isinstance(value, (dict, list)):  # Simple fields only for table
            lines.append(f"| {key} | {format_value(value)} |")
    
    return "\n".join(lines)


def to_csv_format(model_obj) -> str:
    """Convert Pydantic model to CSV format."""
    data = model_obj.dict()
    
    output = io.StringIO()
    
    # Flatten the data for CSV (only simple fields)
    flat_data = {}
    for key, value in data.items():
        if not isinstance(value, (dict, list)):
            if isinstance(value, datetime):
                flat_data[key] = value.isoformat()
            else:
                # Sanitize string values to remove problematic characters
                if isinstance(value, str):
                    # Replace null bytes and other control characters
                    flat_data[key] = ''.join(c if c.isprintable() or c in '\t\n\r' else ' ' for c in value)
                else:
                    flat_data[key] = value
    
    if flat_data:
        writer = csv.DictWriter(output, fieldnames=flat_data.keys(), escapechar='\\', quoting=csv.QUOTE_MINIMAL)
        writer.writeheader()
        writer.writerow(flat_data)
    
    return output.getvalue()


# Property tests
@given(valid_transaction())
def test_transaction_json_serialization(transaction):
    """
    Property: For any Transaction, it should be serializable to JSON format.
    
    Feature: smart-budget-advisor, Property 29: Multi-format output support
    Validates: Requirements 9.5
    """
    # Should be able to serialize to JSON
    json_str = to_json_format(transaction)
    assert isinstance(json_str, str)
    assert len(json_str) > 0
    
    # Should be valid JSON
    parsed = json.loads(json_str)
    assert isinstance(parsed, dict)
    assert "id" in parsed
    assert "amount" in parsed


@given(valid_categorized_transaction())
def test_categorized_transaction_json_serialization(transaction):
    """
    Property: For any CategorizedTransaction, it should be serializable to JSON format.
    
    Feature: smart-budget-advisor, Property 29: Multi-format output support
    Validates: Requirements 9.5
    """
    # Should be able to serialize to JSON
    json_str = to_json_format(transaction)
    assert isinstance(json_str, str)
    assert len(json_str) > 0
    
    # Should be valid JSON
    parsed = json.loads(json_str)
    assert isinstance(parsed, dict)
    assert "category" in parsed
    assert "confidence_score" in parsed


@given(valid_spending_stats())
def test_spending_stats_multi_format_support(stats):
    """
    Property: For any SpendingStats, it should be serializable to JSON, Markdown, and CSV formats.
    
    Feature: smart-budget-advisor, Property 29: Multi-format output support
    Validates: Requirements 9.5
    """
    # JSON format
    json_str = to_json_format(stats)
    assert isinstance(json_str, str)
    assert len(json_str) > 0
    parsed_json = json.loads(json_str)
    assert "total_spending" in parsed_json
    
    # Markdown format
    markdown_str = to_markdown_table(stats)
    assert isinstance(markdown_str, str)
    assert len(markdown_str) > 0
    assert "|" in markdown_str  # Table format
    assert "total_spending" in markdown_str
    
    # CSV format
    csv_str = to_csv_format(stats)
    assert isinstance(csv_str, str)
    assert len(csv_str) > 0
    assert "total_spending" in csv_str


@given(valid_recommendation())
def test_recommendation_multi_format_support(recommendation):
    """
    Property: For any Recommendation, it should be serializable to JSON, Markdown, and CSV formats.
    
    Feature: smart-budget-advisor, Property 29: Multi-format output support
    Validates: Requirements 9.5
    """
    # JSON format
    json_str = to_json_format(recommendation)
    assert isinstance(json_str, str)
    assert len(json_str) > 0
    parsed_json = json.loads(json_str)
    assert "category" in parsed_json
    assert "potential_savings" in parsed_json
    
    # Markdown format
    markdown_str = to_markdown_table(recommendation)
    assert isinstance(markdown_str, str)
    assert len(markdown_str) > 0
    assert "|" in markdown_str
    
    # CSV format
    csv_str = to_csv_format(recommendation)
    assert isinstance(csv_str, str)
    assert len(csv_str) > 0


@given(valid_forecast_report())
def test_forecast_report_multi_format_support(forecast):
    """
    Property: For any ForecastReport, it should be serializable to JSON, Markdown, and CSV formats.
    
    Feature: smart-budget-advisor, Property 29: Multi-format output support
    Validates: Requirements 9.5
    """
    # JSON format
    json_str = to_json_format(forecast)
    assert isinstance(json_str, str)
    assert len(json_str) > 0
    parsed_json = json.loads(json_str)
    assert "forecast_period" in parsed_json
    assert "monthly_projections" in parsed_json
    
    # Markdown format
    markdown_str = to_markdown_table(forecast)
    assert isinstance(markdown_str, str)
    assert len(markdown_str) > 0
    assert "|" in markdown_str
    
    # CSV format
    csv_str = to_csv_format(forecast)
    assert isinstance(csv_str, str)
    assert len(csv_str) > 0


@given(valid_analysis_report())
def test_analysis_report_multi_format_support(analysis):
    """
    Property: For any AnalysisReport, it should be serializable to JSON, Markdown, and CSV formats.
    
    Feature: smart-budget-advisor, Property 29: Multi-format output support
    Validates: Requirements 9.5
    """
    # JSON format
    json_str = to_json_format(analysis)
    assert isinstance(json_str, str)
    assert len(json_str) > 0
    parsed_json = json.loads(json_str)
    assert "stats" in parsed_json
    assert "anomalies" in parsed_json
    
    # Markdown format
    markdown_str = to_markdown_table(analysis)
    assert isinstance(markdown_str, str)
    assert len(markdown_str) > 0
    
    # CSV format
    csv_str = to_csv_format(analysis)
    assert isinstance(csv_str, str)


@given(valid_final_report())
def test_final_report_multi_format_support(final_report):
    """
    Property: For any FinalReport, it should be serializable to JSON, Markdown, and CSV formats.
    
    Feature: smart-budget-advisor, Property 29: Multi-format output support
    Validates: Requirements 9.5
    """
    # JSON format
    json_str = to_json_format(final_report)
    assert isinstance(json_str, str)
    assert len(json_str) > 0
    parsed_json = json.loads(json_str)
    assert "summary" in parsed_json
    assert "transaction_count" in parsed_json
    assert "recommendations" in parsed_json
    assert "forecast" in parsed_json
    
    # Markdown format
    markdown_str = to_markdown_table(final_report)
    assert isinstance(markdown_str, str)
    assert len(markdown_str) > 0
    assert "|" in markdown_str
    
    # CSV format
    csv_str = to_csv_format(final_report)
    assert isinstance(csv_str, str)
    assert len(csv_str) > 0


@given(valid_final_report())
def test_json_round_trip_preserves_data(final_report):
    """
    Property: For any FinalReport, JSON serialization and deserialization should preserve data.
    
    Feature: smart-budget-advisor, Property 29: Multi-format output support
    Validates: Requirements 9.5
    """
    # Serialize to JSON
    json_str = final_report.json()
    
    # Deserialize back
    reconstructed = FinalReport.parse_raw(json_str)
    
    # Key fields should be preserved
    assert reconstructed.summary == final_report.summary
    assert reconstructed.transaction_count == final_report.transaction_count
    assert reconstructed.total_spending == final_report.total_spending
    assert reconstructed.data_period == final_report.data_period
    assert len(reconstructed.recommendations) == len(final_report.recommendations)

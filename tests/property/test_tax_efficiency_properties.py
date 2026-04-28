"""Property-based tests for Tax Efficiency logic.

Feature: investment-advisor, Property 36: Tax-advantaged account priority
Feature: investment-advisor, Property 38: Municipal bond consideration
Validates: Requirements 8.1, 8.3
"""

import pytest
from hypothesis import given, strategies as st, settings

from src.models.investment_models import (
    InvestmentSuggestion,
    AssetClass,
    InvestmentProfile,
    RiskProfile,
    InvestmentGoal,
)
from src.agents.investment_advisor import TaxEfficiencyEngine


# Custom strategies for generating test data
@st.composite
def investment_suggestion_strategy(draw, asset_class=None, include_tax_advantaged=None):
    """Generate investment suggestions with optional constraints."""
    if asset_class is None:
        asset_class = draw(st.sampled_from(list(AssetClass)))
    
    # Determine if this should be a tax-advantaged account
    if include_tax_advantaged is None:
        is_tax_advantaged = draw(st.booleans())
    else:
        is_tax_advantaged = include_tax_advantaged
    
    # Generate vehicle name based on whether it's tax-advantaged
    if is_tax_advantaged:
        vehicle_options = [
            "Vanguard Target Retirement Fund in 401(k)",
            "Fidelity Total Market Index in IRA",
            "Roth IRA - Vanguard Total Stock Market",
            "HSA Investment Account - Index Funds",
            "Traditional IRA - Bond Fund",
            "401k - Company Match Program",
        ]
        vehicle = draw(st.sampled_from(vehicle_options))
    else:
        vehicle_options = [
            "Vanguard Total Stock Market Index Fund (VTSAX)",
            "Fidelity Total Bond Market Fund",
            "SPDR Gold Shares (GLD)",
            "Vanguard Real Estate ETF (VNQ)",
            "High-Yield Savings Account",
            "Municipal Bond Fund",
        ]
        vehicle = draw(st.sampled_from(vehicle_options))
    
    return InvestmentSuggestion(
        asset_class=asset_class,
        specific_vehicle=vehicle,
        allocation_percentage=draw(st.floats(min_value=1.0, max_value=100.0)),
        dollar_amount=draw(st.floats(min_value=100.0, max_value=100000.0)),
        rationale=draw(st.text(min_size=10, max_size=200)),
        platform_recommendations=draw(st.lists(
            st.sampled_from(["Vanguard", "Fidelity", "Charles Schwab", "Robinhood"]),
            min_size=1,
            max_size=3,
            unique=True
        )),
        educational_content=draw(st.one_of(st.none(), st.text(min_size=20, max_size=200))),
        tax_considerations=draw(st.one_of(st.none(), st.text(min_size=10, max_size=100))),
    )


@st.composite
def mixed_suggestions_list(draw, min_size=2, max_size=10):
    """Generate a list of mixed tax-advantaged and taxable suggestions."""
    size = draw(st.integers(min_value=min_size, max_value=max_size))
    suggestions = []
    
    for _ in range(size):
        suggestion = draw(investment_suggestion_strategy())
        suggestions.append(suggestion)
    
    return suggestions



@st.composite
def bond_suggestions_list(draw, min_size=1, max_size=5):
    """Generate a list of bond investment suggestions."""
    size = draw(st.integers(min_value=min_size, max_value=max_size))
    suggestions = []
    
    for _ in range(size):
        # Generate bond suggestions with varying municipal bond presence
        is_municipal = draw(st.booleans())
        
        if is_municipal:
            vehicle_options = [
                "Vanguard Tax-Exempt Bond ETF (VTEB)",
                "Municipal Bond Fund",
                "Fidelity Municipal Income Fund",
                "iShares National Muni Bond ETF (MUB)",
            ]
        else:
            vehicle_options = [
                "Vanguard Total Bond Market Index Fund (VBTLX)",
                "Fidelity Total Bond Fund",
                "iShares Core U.S. Aggregate Bond ETF (AGG)",
                "Corporate Bond Fund",
            ]
        
        vehicle = draw(st.sampled_from(vehicle_options))
        
        suggestion = InvestmentSuggestion(
            asset_class=AssetClass.BONDS,
            specific_vehicle=vehicle,
            allocation_percentage=draw(st.floats(min_value=5.0, max_value=70.0)),
            dollar_amount=draw(st.floats(min_value=500.0, max_value=50000.0)),
            rationale=draw(st.text(min_size=10, max_size=200)),
            platform_recommendations=["Vanguard", "Fidelity"],
            educational_content=None,
            tax_considerations=None,
        )
        suggestions.append(suggestion)
    
    return suggestions


@given(mixed_suggestions_list(min_size=3, max_size=10), st.sampled_from(["low", "medium", "high", None]))
@settings(max_examples=100, deadline=None)
def test_tax_advantaged_account_priority(suggestions, tax_bracket):
    """
    Property 36: Tax-advantaged account priority
    For any investment recommendations, tax-advantaged accounts (401k, IRA, HSA) 
    should appear before taxable accounts in priority ordering.
    
    Feature: investment-advisor, Property 36: Tax-advantaged account priority
    Validates: Requirements 8.1
    """
    engine = TaxEfficiencyEngine()
    
    # Apply tax-advantaged account prioritization
    prioritized = engine.prioritize_tax_advantaged_accounts(suggestions, tax_bracket)
    
    # Verify we got the same number of suggestions
    assert len(prioritized) == len(suggestions)
    
    # Find the index of the first taxable account
    first_taxable_idx = None
    last_tax_advantaged_idx = None
    
    for idx, suggestion in enumerate(prioritized):
        vehicle_lower = suggestion.specific_vehicle.lower()
        is_tax_advantaged = any(
            keyword in vehicle_lower 
            for keyword in ['401(k)', '401k', 'ira', 'roth', 'hsa']
        )
        
        if is_tax_advantaged:
            last_tax_advantaged_idx = idx
        elif first_taxable_idx is None:
            first_taxable_idx = idx
    
    # Property: All tax-advantaged accounts should come before all taxable accounts
    if last_tax_advantaged_idx is not None and first_taxable_idx is not None:
        assert last_tax_advantaged_idx < first_taxable_idx, (
            f"Tax-advantaged account at index {last_tax_advantaged_idx} "
            f"appears after taxable account at index {first_taxable_idx}"
        )


@given(bond_suggestions_list(min_size=1, max_size=5))
@settings(max_examples=100)
def test_municipal_bond_consideration_high_bracket(bond_suggestions):
    """
    Property 38: Municipal bond consideration
    For any user in high tax bracket with bond allocation, municipal bonds 
    should be included in bond recommendations.
    
    Feature: investment-advisor, Property 38: Municipal bond consideration
    Validates: Requirements 8.3
    """
    engine = TaxEfficiencyEngine()
    tax_bracket = "high"
    
    # Apply municipal bond consideration
    updated = engine.consider_municipal_bonds(bond_suggestions, tax_bracket)
    
    # Verify we got the same number of suggestions
    assert len(updated) == len(bond_suggestions)
    
    # Property: For high tax bracket, at least one bond suggestion should be municipal
    has_municipal = False
    for suggestion in updated:
        if suggestion.asset_class == AssetClass.BONDS:
            vehicle_lower = suggestion.specific_vehicle.lower()
            if any(keyword in vehicle_lower for keyword in ['municipal', 'tax-exempt', 'muni']):
                has_municipal = True
                
                # Verify rationale mentions municipal bonds
                assert 'municipal' in suggestion.rationale.lower() or 'tax-free' in suggestion.rationale.lower(), (
                    "Municipal bond suggestion should explain tax benefits in rationale"
                )
                
                # Verify tax considerations mention municipal bond benefits
                if suggestion.tax_considerations:
                    assert 'tax-free' in suggestion.tax_considerations.lower() or 'tax-exempt' in suggestion.tax_considerations.lower(), (
                        "Municipal bond tax considerations should mention tax-free income"
                    )
    
    # For high tax bracket with bonds, should have municipal bonds
    assert has_municipal, "High tax bracket users with bond allocation should have municipal bond recommendations"

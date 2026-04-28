"""
Property-based tests for educational content generation.

Tests Properties 51 and 55 from the Investment Advisor design document.
"""

import pytest
from hypothesis import given, strategies as st, settings
from src.agents.investment_advisor import EducationalContentGenerator
from src.models.investment_models import (
    InvestmentProfile,
    PortfolioAllocation,
    RiskProfile,
    AssetClass,
    InvestmentGoal,
)


# Strategies for generating test data
@st.composite
def investment_profile_strategy(draw):
    """Generate random investment profiles."""
    risk_tolerance = draw(st.sampled_from(list(RiskProfile)))
    investment_horizon_years = draw(st.integers(min_value=1, max_value=40))
    
    # Generate 1-3 investment goals
    num_goals = draw(st.integers(min_value=1, max_value=3))
    investment_goals = draw(
        st.lists(
            st.sampled_from(list(InvestmentGoal)),
            min_size=num_goals,
            max_size=num_goals,
            unique=True
        )
    )
    
    monthly_income = draw(st.floats(min_value=1000.0, max_value=50000.0))
    current_emergency_fund = draw(st.floats(min_value=0.0, max_value=100000.0))
    tax_bracket = draw(st.sampled_from([None, "low", "medium", "high"]))
    
    return InvestmentProfile(
        risk_tolerance=risk_tolerance,
        investment_horizon_years=investment_horizon_years,
        investment_goals=investment_goals,
        monthly_income=monthly_income,
        current_emergency_fund=current_emergency_fund,
        tax_bracket=tax_bracket
    )


@st.composite
def portfolio_allocation_strategy(draw):
    """Generate random portfolio allocations."""
    # Select 4-6 asset classes
    num_assets = draw(st.integers(min_value=4, max_value=6))
    selected_assets = draw(
        st.lists(
            st.sampled_from(list(AssetClass)),
            min_size=num_assets,
            max_size=num_assets,
            unique=True
        )
    )
    
    # Generate random percentages that sum to 100
    raw_percentages = [draw(st.floats(min_value=1.0, max_value=50.0)) for _ in selected_assets]
    total = sum(raw_percentages)
    allocations = {asset: (pct / total) * 100.0 for asset, pct in zip(selected_assets, raw_percentages)}
    
    # Total investment amount
    total_investment = draw(st.floats(min_value=1000.0, max_value=1000000.0))
    
    # Calculate dollar amounts
    dollar_amounts = {asset: (pct / 100.0) * total_investment for asset, pct in allocations.items()}
    
    # Calculate diversification score
    herfindahl = sum((pct / 100.0) ** 2 for pct in allocations.values())
    diversification_score = 1.0 - herfindahl
    
    return PortfolioAllocation(
        allocations=allocations,
        dollar_amounts=dollar_amounts,
        total_investment=total_investment,
        diversification_score=diversification_score
    )


class TestEducationalContentProperties:
    """Property-based tests for educational content generation."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.generator = EducationalContentGenerator()
    
    # Feature: investment-advisor, Property 51: Educational content presence
    # Validates: Requirements 11.1
    @given(
        profile=investment_profile_strategy(),
        allocation=portfolio_allocation_strategy()
    )
    @settings(max_examples=100)
    def test_educational_content_presence(self, profile, allocation):
        """
        Property 51: Educational content presence
        
        For any investment recommendation, it should include educational 
        explanations of key concepts relevant to the user's profile.
        
        Validates: Requirements 11.1
        """
        # Generate comprehensive educational content
        education = self.generator.generate_comprehensive_education(profile, allocation)
        
        # Verify educational content is present and non-empty
        assert education is not None, "Educational content should not be None"
        assert isinstance(education, dict), "Educational content should be a dictionary"
        
        # Verify key sections are present
        assert "risk_profile" in education, "Risk profile explanation should be present"
        assert "diversification" in education, "Diversification explanation should be present"
        assert "asset_classes" in education, "Asset class education should be present"
        assert "key_concepts" in education, "Key concepts should be present"
        assert "glossary" in education, "Glossary should be present"
        
        # Verify risk profile explanation is non-empty
        assert len(education["risk_profile"]) > 0, "Risk profile explanation should not be empty"
        assert profile.risk_tolerance.value in education["risk_profile"], \
            "Risk profile explanation should mention the user's risk profile"
        
        # Verify diversification explanation is non-empty
        assert len(education["diversification"]) > 0, "Diversification explanation should not be empty"
        assert "diversification" in education["diversification"].lower(), \
            "Diversification explanation should discuss diversification"
        
        # Verify asset class education for all allocated assets
        for asset_class in allocation.allocations.keys():
            assert asset_class.value in education["asset_classes"], \
                f"Education should include content for {asset_class.value}"
            
            asset_education = education["asset_classes"][asset_class.value]
            assert "overview" in asset_education, f"{asset_class.value} should have overview"
            assert "benefits" in asset_education, f"{asset_class.value} should have benefits"
            assert "risks" in asset_education, f"{asset_class.value} should have risks"
            assert len(asset_education["overview"]) > 0, f"{asset_class.value} overview should not be empty"
        
        # Verify key concepts are explained
        assert len(education["key_concepts"]) > 0, "Key concepts should not be empty"
        assert "diversification" in education["key_concepts"], \
            "Key concepts should include diversification"
        assert "risk_tolerance" in education["key_concepts"], \
            "Key concepts should include risk tolerance"
        
        # Verify each concept has a non-empty explanation
        for concept, explanation in education["key_concepts"].items():
            assert len(explanation) > 0, f"Concept '{concept}' should have non-empty explanation"
    
    # Feature: investment-advisor, Property 55: Glossary inclusion
    # Validates: Requirements 11.5
    @given(
        profile=investment_profile_strategy(),
        allocation=portfolio_allocation_strategy()
    )
    @settings(max_examples=100)
    def test_glossary_inclusion(self, profile, allocation):
        """
        Property 55: Glossary inclusion
        
        For any final report, it should include a glossary section 
        defining technical terms used in recommendations.
        
        Validates: Requirements 11.5
        """
        # Generate comprehensive educational content
        education = self.generator.generate_comprehensive_education(profile, allocation)
        
        # Verify glossary is present
        assert "glossary" in education, "Glossary should be present in educational content"
        
        glossary = education["glossary"]
        
        # Verify glossary is non-empty
        assert len(glossary) > 0, "Glossary should not be empty"
        assert isinstance(glossary, dict), "Glossary should be a dictionary"
        
        # Verify glossary contains essential investment terms
        essential_terms = [
            "Asset Class",
            "Diversification",
            "Risk Tolerance",
            "Portfolio",
            "Volatility",
            "Asset Allocation",
            "Bond",
            "Stock",
            "ETF (Exchange-Traded Fund)",
            "Index Fund"
        ]
        
        for term in essential_terms:
            assert term in glossary, f"Glossary should include '{term}'"
            assert len(glossary[term]) > 0, f"Definition for '{term}' should not be empty"
            assert isinstance(glossary[term], str), f"Definition for '{term}' should be a string"
        
        # Verify glossary has reasonable size (at least 20 terms)
        assert len(glossary) >= 20, "Glossary should contain at least 20 terms"
        
        # Verify all definitions are non-empty strings
        for term, definition in glossary.items():
            assert isinstance(term, str), "Glossary term should be a string"
            assert isinstance(definition, str), "Glossary definition should be a string"
            assert len(definition) > 0, f"Definition for '{term}' should not be empty"
            assert len(definition) > 20, f"Definition for '{term}' should be substantive (>20 chars)"
    
    @given(risk_profile=st.sampled_from(list(RiskProfile)))
    @settings(max_examples=100)
    def test_risk_profile_explanations_completeness(self, risk_profile):
        """
        Test that risk profile explanations are complete and informative.
        
        Validates: Requirements 11.3
        """
        explanation = self.generator.explain_risk_profiles(risk_profile)
        
        # Verify explanation is non-empty
        assert len(explanation) > 0, "Risk profile explanation should not be empty"
        
        # Verify explanation mentions the risk profile
        assert risk_profile.value in explanation, \
            f"Explanation should mention {risk_profile.value}"
        
        # Verify explanation contains key information
        assert "risk" in explanation.lower(), "Explanation should discuss risk"
        assert "portfolio" in explanation.lower() or "allocation" in explanation.lower(), \
            "Explanation should discuss portfolio/allocation"
        
        # Verify explanation is substantive (at least 200 characters)
        assert len(explanation) > 200, "Risk profile explanation should be substantive"
    
    @given(include_scenarios=st.booleans())
    @settings(max_examples=100)
    def test_diversification_explanation_completeness(self, include_scenarios):
        """
        Test that diversification explanations are complete.
        
        Validates: Requirements 11.4
        """
        explanation = self.generator.explain_diversification(include_scenarios)
        
        # Verify explanation is non-empty
        assert len(explanation) > 0, "Diversification explanation should not be empty"
        
        # Verify explanation discusses diversification
        assert "diversification" in explanation.lower() or "diversify" in explanation.lower(), \
            "Explanation should discuss diversification"
        
        # Verify explanation discusses different assets
        assert "asset" in explanation.lower(), "Explanation should discuss assets"
        
        # If scenarios included, verify they are present
        if include_scenarios:
            assert "market" in explanation.lower(), "Scenarios should discuss market conditions"
            assert len(explanation) > 500, "Explanation with scenarios should be comprehensive"
        
        # Verify explanation is substantive
        assert len(explanation) > 100, "Diversification explanation should be substantive"
    
    @given(
        concepts=st.lists(
            st.sampled_from([
                "diversification",
                "asset_allocation",
                "risk_tolerance",
                "compound_interest",
                "volatility",
                "rebalancing"
            ]),
            min_size=1,
            max_size=6,
            unique=True
        )
    )
    @settings(max_examples=100)
    def test_concept_explanations_completeness(self, concepts):
        """
        Test that concept explanations are complete and informative.
        
        Validates: Requirements 11.1
        """
        explanations = self.generator.generate_concept_explanations(concepts)
        
        # Verify all requested concepts have explanations
        assert len(explanations) == len(concepts), \
            "Should have explanation for each requested concept"
        
        for concept in concepts:
            assert concept in explanations, f"Should have explanation for '{concept}'"
            explanation = explanations[concept]
            
            # Verify explanation is non-empty and substantive
            assert len(explanation) > 0, f"Explanation for '{concept}' should not be empty"
            assert len(explanation) > 50, f"Explanation for '{concept}' should be substantive"
            
            # Verify explanation is a string
            assert isinstance(explanation, str), f"Explanation for '{concept}' should be a string"
    
    @given(
        asset_class=st.sampled_from(list(AssetClass)),
        investment_type=st.text(min_size=5, max_size=50)
    )
    @settings(max_examples=100)
    def test_investment_type_education_completeness(self, asset_class, investment_type):
        """
        Test that investment type education is complete.
        
        Validates: Requirements 11.2
        """
        education = self.generator.generate_investment_type_education(investment_type, asset_class)
        
        # Verify education is non-empty
        assert len(education) > 0, "Investment type education should not be empty"
        
        # Verify education is a string
        assert isinstance(education, str), "Investment type education should be a string"
        
        # Verify education is substantive
        assert len(education) > 50, "Investment type education should be substantive"
    
    @given(terms=st.lists(st.sampled_from([
        "Asset Class",
        "Diversification",
        "Risk Tolerance",
        "Bond",
        "Stock",
        "Volatility"
    ]), min_size=1, max_size=6, unique=True))
    @settings(max_examples=100)
    def test_glossary_specific_terms(self, terms):
        """
        Test that glossary can generate definitions for specific terms.
        
        Validates: Requirements 11.5
        """
        glossary = self.generator.generate_glossary(terms)
        
        # Verify all requested terms have definitions
        assert len(glossary) == len(terms), "Should have definition for each requested term"
        
        for term in terms:
            assert term in glossary, f"Should have definition for '{term}'"
            definition = glossary[term]
            
            # Verify definition is non-empty and substantive
            assert len(definition) > 0, f"Definition for '{term}' should not be empty"
            assert len(definition) > 20, f"Definition for '{term}' should be substantive"
            assert isinstance(definition, str), f"Definition for '{term}' should be a string"

"""Integration tests for tax efficiency engine."""

import pytest
from src.agents.investment_advisor import TaxEfficiencyEngine
from src.models.investment_models import InvestmentSuggestion, AssetClass


class TestTaxEfficiencyIntegration:
    """Integration tests for the complete tax efficiency workflow."""
    
    def test_complete_tax_efficiency_workflow_high_bracket(self):
        """Test complete tax efficiency workflow for high tax bracket user."""
        engine = TaxEfficiencyEngine()
        
        # Create sample suggestions
        suggestions = [
            InvestmentSuggestion(
                asset_class=AssetClass.STOCKS,
                specific_vehicle="Vanguard Total Stock Market Index Fund",
                allocation_percentage=50.0,
                dollar_amount=5000.0,
                rationale="Broad market exposure",
                platform_recommendations=["Vanguard", "Fidelity"],
                educational_content=None,
                tax_considerations=None
            ),
            InvestmentSuggestion(
                asset_class=AssetClass.BONDS,
                specific_vehicle="Vanguard Total Bond Market Index Fund",
                allocation_percentage=30.0,
                dollar_amount=3000.0,
                rationale="Stable income",
                platform_recommendations=["Vanguard", "Fidelity"],
                educational_content=None,
                tax_considerations=None
            ),
            InvestmentSuggestion(
                asset_class=AssetClass.STOCKS,
                specific_vehicle="401(k) Account",
                allocation_percentage=20.0,
                dollar_amount=2000.0,
                rationale="Tax-advantaged retirement savings",
                platform_recommendations=["Employer"],
                educational_content=None,
                tax_considerations=None
            ),
        ]
        
        # Apply tax efficiency
        updated_suggestions, tax_rec = engine.apply_tax_efficiency(suggestions, 'high')
        
        # Verify tax-advantaged account is first
        assert '401(k)' in updated_suggestions[0].specific_vehicle.lower()
        
        # Verify municipal bonds for high tax bracket
        bond_suggestions = [s for s in updated_suggestions if s.asset_class == AssetClass.BONDS]
        assert len(bond_suggestions) > 0
        assert any('municipal' in s.specific_vehicle.lower() or 'tax-exempt' in s.specific_vehicle.lower() 
                   for s in bond_suggestions)
        
        # Verify all suggestions have tax considerations
        for suggestion in updated_suggestions:
            assert suggestion.tax_considerations is not None
            assert len(suggestion.tax_considerations) > 0
        
        # Verify tax professional recommendation exists
        assert tax_rec is not None
        assert 'tax professional' in tax_rec.lower()
        assert len(tax_rec) > 100  # Should be comprehensive
    
    def test_complete_tax_efficiency_workflow_low_bracket(self):
        """Test complete tax efficiency workflow for low tax bracket user."""
        engine = TaxEfficiencyEngine()
        
        # Create sample suggestions
        suggestions = [
            InvestmentSuggestion(
                asset_class=AssetClass.STOCKS,
                specific_vehicle="Vanguard Total Stock Market Index Fund",
                allocation_percentage=60.0,
                dollar_amount=6000.0,
                rationale="Broad market exposure",
                platform_recommendations=["Vanguard", "Fidelity"],
                educational_content=None,
                tax_considerations=None
            ),
            InvestmentSuggestion(
                asset_class=AssetClass.BONDS,
                specific_vehicle="Vanguard Total Bond Market Index Fund",
                allocation_percentage=40.0,
                dollar_amount=4000.0,
                rationale="Stable income",
                platform_recommendations=["Vanguard", "Fidelity"],
                educational_content=None,
                tax_considerations=None
            ),
        ]
        
        # Apply tax efficiency
        updated_suggestions, tax_rec = engine.apply_tax_efficiency(suggestions, 'low')
        
        # Verify suggestions are preserved
        assert len(updated_suggestions) == len(suggestions)
        
        # Verify all suggestions have tax considerations
        for suggestion in updated_suggestions:
            assert suggestion.tax_considerations is not None
            assert len(suggestion.tax_considerations) > 0
        
        # Verify tax professional recommendation exists
        assert tax_rec is not None
        assert 'tax professional' in tax_rec.lower()
    
    def test_tax_efficiency_with_mixed_accounts(self):
        """Test tax efficiency with mix of tax-advantaged and taxable accounts."""
        engine = TaxEfficiencyEngine()
        
        # Create mixed suggestions
        suggestions = [
            InvestmentSuggestion(
                asset_class=AssetClass.STOCKS,
                specific_vehicle="Vanguard Total Stock Market Index Fund",
                allocation_percentage=30.0,
                dollar_amount=3000.0,
                rationale="Taxable account stocks",
                platform_recommendations=["Vanguard"],
                educational_content=None,
                tax_considerations=None
            ),
            InvestmentSuggestion(
                asset_class=AssetClass.STOCKS,
                specific_vehicle="Roth IRA",
                allocation_percentage=25.0,
                dollar_amount=2500.0,
                rationale="Tax-free growth",
                platform_recommendations=["Vanguard"],
                educational_content=None,
                tax_considerations=None
            ),
            InvestmentSuggestion(
                asset_class=AssetClass.BONDS,
                specific_vehicle="Bond Fund",
                allocation_percentage=20.0,
                dollar_amount=2000.0,
                rationale="Fixed income",
                platform_recommendations=["Vanguard"],
                educational_content=None,
                tax_considerations=None
            ),
            InvestmentSuggestion(
                asset_class=AssetClass.STOCKS,
                specific_vehicle="Traditional IRA",
                allocation_percentage=25.0,
                dollar_amount=2500.0,
                rationale="Tax-deferred growth",
                platform_recommendations=["Vanguard"],
                educational_content=None,
                tax_considerations=None
            ),
        ]
        
        # Apply tax efficiency
        updated_suggestions, _ = engine.apply_tax_efficiency(suggestions, 'medium')
        
        # Count tax-advantaged vs taxable
        tax_advantaged_count = 0
        taxable_count = 0
        
        for suggestion in updated_suggestions:
            vehicle_lower = suggestion.specific_vehicle.lower()
            if any(keyword in vehicle_lower for keyword in ['401(k)', '401k', 'ira', 'roth', 'hsa']):
                tax_advantaged_count += 1
            else:
                taxable_count += 1
        
        # Verify we have both types
        assert tax_advantaged_count > 0
        assert taxable_count > 0
        
        # Verify tax-advantaged accounts come first
        first_taxable_idx = None
        last_tax_advantaged_idx = None
        
        for idx, suggestion in enumerate(updated_suggestions):
            vehicle_lower = suggestion.specific_vehicle.lower()
            is_tax_advantaged = any(
                keyword in vehicle_lower 
                for keyword in ['401(k)', '401k', 'ira', 'roth', 'hsa']
            )
            
            if is_tax_advantaged:
                last_tax_advantaged_idx = idx
            else:
                if first_taxable_idx is None:
                    first_taxable_idx = idx
        
        # All tax-advantaged should come before all taxable
        if last_tax_advantaged_idx is not None and first_taxable_idx is not None:
            assert last_tax_advantaged_idx < first_taxable_idx


if __name__ == '__main__':
    pytest.main([__file__, '-v'])

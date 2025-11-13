"""
Unit tests for the TradeFinanceService.
"""
import pytest
from src.services.trade_finance_service import TradeFinanceService

@pytest.fixture
def trade_finance_service():
    """Fixture to provide a fresh TradeFinanceService instance."""
    return TradeFinanceService()

def test_trade_finance_service_initialization(trade_finance_service):
    """Test service initialization and status check."""
    status = trade_finance_service.get_status()
    assert status["service_name"] == "TradeFinanceService"
    assert status["status"] == "operational"

@pytest.mark.parametrize("country, commodity, product, expected_rating", [
    ("ZA", "Machinery", "LC", "LOW"),       # Low risk combination
    ("NG", "Oil", "Factoring", "HIGH"),     # High risk combination
    ("KE", "Cocoa", "Guarantee", "MEDIUM"), # Medium risk combination
    ("XX", "DEFAULT", "LC", "MEDIUM"),        # Default country/commodity risk
])
def test_score_trade_transaction_risk_rating(trade_finance_service, country, commodity, product, expected_rating):
    """Test the risk rating logic based on input parameters."""
    transaction_id = "T98765"
    value = 100000.0
    
    result = trade_finance_service.score_trade_transaction(
        transaction_id=transaction_id,
        product_type=product,
        country_of_origin=country,
        commodity=commodity,
        value=value
    )
    
    assert result["transaction_id"] == transaction_id
    assert result["risk_rating"] == expected_rating
    assert result["factors"]["transaction_value"] == value
    
    # Check that the risk score is within the valid range (0-1)
    assert 0.0 <= result["risk_score"] <= 1.0

def test_score_trade_transaction_score_calculation(trade_finance_service):
    """Test a specific score calculation to ensure weighting is correct."""
    # ZA (0.1), Machinery (0.1), LC (0.1)
    # Score = (0.1 * 0.4) + (0.1 * 0.3) + (0.1 * 0.3) = 0.04 + 0.03 + 0.03 = 0.10
    
    result = trade_finance_service.score_trade_transaction(
        transaction_id="T111",
        product_type="LC",
        country_of_origin="ZA",
        commodity="Machinery",
        value=50000.0
    )
    
    assert result["risk_score"] == pytest.approx(0.10)
    assert result["risk_rating"] == "LOW"

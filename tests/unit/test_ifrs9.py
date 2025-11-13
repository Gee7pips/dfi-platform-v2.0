"""
Unit tests for the IFRS9Service.
"""
import pytest
from src.services.ifrs9_service import IFRS9Service

@pytest.fixture
def ifrs9_service():
    """Fixture to provide a fresh IFRS9Service instance."""
    return IFRS9Service()

def test_ifrs9_service_initialization(ifrs9_service):
    """Test service initialization and status check."""
    status = ifrs9_service.get_status()
    assert status["service_name"] == "IFRS9Service"
    assert status["status"] == "operational"

@pytest.mark.parametrize("pd, expected_stage, expected_ecl_factor", [
    (0.005, 1, 0.01),  # Stage 1: PD < 0.01
    (0.03, 2, 0.05),   # Stage 2: 0.01 <= PD < 0.05
    (0.10, 3, 1.0),    # Stage 3: PD >= 0.05
])
def test_calculate_ecl_staging_logic(ifrs9_service, pd, expected_stage, expected_ecl_factor):
    """Test the IFRS 9 staging logic based on PD."""
    loan_id = "L12345"
    lgd = 0.4
    ead = 1000000.0
    jurisdiction = "ZA"
    
    result = ifrs9_service.calculate_ecl(loan_id, jurisdiction, pd, lgd, ead)
    
    expected_ecl = pd * lgd * ead * expected_ecl_factor
    
    assert result["loan_id"] == loan_id
    assert result["ifrs9_stage"] == expected_stage
    assert result["ecl_amount"] == pytest.approx(expected_ecl, rel=1e-2)
    assert result["details"]["ecl_factor"] == expected_ecl_factor

def test_calculate_ecl_jurisdiction_handling(ifrs9_service):
    """Test that jurisdiction is correctly passed through (mocked)."""
    loan_id = "L67890"
    pd = 0.02
    lgd = 0.5
    ead = 500000.0
    jurisdiction = "NG"
    
    result = ifrs9_service.calculate_ecl(loan_id, jurisdiction, pd, lgd, ead)
    
    assert result["jurisdiction"] == "NG"
    assert result["ifrs9_stage"] == 2 # Based on PD = 0.02
    # ECL calculation is the same regardless of jurisdiction in the mock
    expected_ecl = 0.02 * 0.5 * 500000.0 * 0.05
    assert result["ecl_amount"] == pytest.approx(expected_ecl, rel=1e-2)

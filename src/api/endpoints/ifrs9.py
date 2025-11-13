"""
IFRS 9 Endpoints
API routes for Expected Credit Loss (ECL) calculation and IFRS 9 staging.
"""
from fastapi import APIRouter, Depends, HTTPException
from ..models import IFRS9Request, IFRS9Response
from ...services.ifrs9_service import ifrs9_service
from ..main import verify_token # Assuming verify_token is imported from main for simplicity

router = APIRouter()

@router.post("/ecl", response_model=IFRS9Response, summary="Calculate IFRS 9 Expected Credit Loss (ECL)")
def calculate_ecl(
    request: IFRS9Request,
    token: str = Depends(verify_token)
):
    """
    Calculates the Expected Credit Loss (ECL) for a loan exposure and determines 
    the IFRS 9 stage (Stage 1, 2, or 3).
    
    This endpoint is critical for regulatory compliance and financial reporting.
    
    **Model:** IFRS 9 Model v2.0 (Statistical/ML Hybrid)
    """
    try:
        result = ifrs9_service.calculate_ecl(
            loan_id=request.loan_id,
            jurisdiction=request.jurisdiction,
            pd=request.pd,
            lgd=request.lgd,
            ead=request.ead
        )
        return IFRS9Response(**result)
    except Exception as e:
        ifrs9_service.logger.error("IFRS 9 calculation failed", error=str(e), loan_id=request.loan_id)
        raise HTTPException(status_code=500, detail=f"IFRS 9 calculation failed: {str(e)}")

@router.get("/status", summary="Get IFRS 9 Service Status")
def get_ifrs9_status(token: str = Depends(verify_token)):
    """
    Returns the operational status of the IFRS 9 calculation service.
    """
    return ifrs9_service.get_status()

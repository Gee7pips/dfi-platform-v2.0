"""
Trade Finance Endpoints
API routes for specialized trade finance risk scoring.
"""
from fastapi import APIRouter, Depends, HTTPException
from ..models import TradeFinanceRequest, TradeFinanceResponse
from ...services.trade_finance_service import trade_finance_service
from ..main import verify_token # Assuming verify_token is imported from main for simplicity

router = APIRouter()

@router.post("/score", response_model=TradeFinanceResponse, summary="Score Trade Finance Transaction Risk")
def score_trade_transaction(
    request: TradeFinanceRequest,
    token: str = Depends(verify_token)
):
    """
    Scores the risk of a trade finance transaction (e.g., Letter of Credit, Guarantee) 
    based on country, commodity, and product type.
    
    **Model:** Trade Finance Risk Model v1.0 (Hybrid)
    """
    try:
        result = trade_finance_service.score_trade_transaction(
            transaction_id=request.transaction_id,
            product_type=request.product_type,
            country_of_origin=request.country_of_origin,
            commodity=request.commodity,
            value=request.value
        )
        return TradeFinanceResponse(**result)
    except Exception as e:
        trade_finance_service.logger.error("Trade finance scoring failed", error=str(e), transaction_id=request.transaction_id)
        raise HTTPException(status_code=500, detail=f"Trade finance scoring failed: {str(e)}")

@router.get("/status", summary="Get Trade Finance Service Status")
def get_trade_finance_status(token: str = Depends(verify_token)):
    """
    Returns the operational status of the Trade Finance risk scoring service.
    """
    return trade_finance_service.get_status()

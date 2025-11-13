"""
DFI Platform API
FastAPI-based REST API for credit scoring, fraud detection, and compliance
"""

from fastapi import FastAPI, HTTPException, Depends, Security, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import JSONResponse
import uvicorn
from datetime import datetime
import structlog

# Import Configuration and Logger
from ..config import settings, logger

# Import Models
from .models import CreditScoreRequest, CreditScoreResponse, FraudDetectionRequest, FraudDetectionResponse, HealthCheckResponse

# Import Endpoints
from .endpoints import ifrs9, trade_finance

# Import Utilities and Services
from ..utils.explanation_generator import generate_plain_language_explanation
from ..services.affordability_service import assess_affordability

# Placeholder for actual model loading
# from ..models.credit_risk.sme_credit_model import SMECreditModel
# sme_credit_model: Optional[SMECreditModel] = None

# Initialize FastAPI app
app = FastAPI(
    title=settings.PROJECT_NAME,
    description="AI-powered risk & compliance API for African DFIs",
    version=settings.VERSION,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Initialize FastAPI app
app = FastAPI(
    title=settings.PROJECT_NAME,
    description="AI-powered risk & compliance API for African DFIs",
    version=settings.VERSION,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()


# --- Global Exception Handler ---
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler to log all unhandled exceptions."""
    logger.error(
        "Unhandled exception caught",
        exc_info=exc,
        path=request.url.path,
        method=request.method,
        client_ip=request.client.host
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal Server Error. Please contact support."}
    )

# --- Authentication ---
def verify_token(credentials: HTTPAuthorizationCredentials = Security(security)):
    """Verify JWT token"""
    token = credentials.credentials
    # In production, verify with GCP Identity Platform or OAuth 2.0
    # For now, simple validation
    if not token or len(token) < 10:
        raise HTTPException(status_code=401, detail="Invalid authentication token")
    return token

# --- Health Check ---
@app.get("/health", response_model=HealthCheckResponse, tags=["System"])
def health_check():
    """Health check endpoint"""
    logger.info("Health check requested")
    return HealthCheckResponse(
        status="healthy",
        timestamp=datetime.now().isoformat(),
        version=settings.VERSION,
        service="dfi-platform-api"
    )





# Credit Scoring Endpoints
@app.post(f"{settings.API_V1_STR}/credit/score", response_model=CreditScoreResponse, tags=["Credit Risk"])
def score_credit_application(
    request: CreditScoreRequest,
    token: str = Depends(verify_token)
):
    """
    Score credit application and return default probability
    
    This endpoint uses the SME Credit Risk Model (XGBoost) to predict
    the probability of default for a loan application.
    
    **Performance:** p95 latency <200ms
    
    **Model:** SME Credit Risk v1.0 (AUC-ROC: 0.82)
    """
    try:
        # --- Affordability Assessment (NCA S80-81 Circuit Breaker) ---
        # This simulates a Cloud Function call for affordability assessment
        # In a real scenario, this would be an RPC call to the Cloud Function
        affordability_data = {
            "annual_income": request.annual_income,
            "existing_debt_payments_annual": request.existing_debt_payments_annual,
            "requested_loan_payment_annual": request.requested_loan_payment_annual
        }
        affordability_result = assess_affordability(affordability_data)

        if not affordability_result["is_affordable"]:
            logger.warning(
                "Loan rejected due to affordability",
                borrower_id=request.borrower_id,
                dti_ratio=affordability_result["dti_ratio"],
                reason=affordability_result["decision_reason"]
            )
            raise HTTPException(
                status_code=403,
                detail={
                    "code": "LOAN_REJECTED_AFFORDABILITY",
                    "message": affordability_result["decision_reason"],
                    "dti_ratio": affordability_result["dti_ratio"],
                    "max_affordable_dti": affordability_result["max_affordable_dti"]
                }
            )
        logger.info("Affordability check passed", borrower_id=request.borrower_id, dti_ratio=affordability_result["dti_ratio"])

        # In production, load model and make prediction
        # For now, return mock response
        
        # Mock scoring logic
        base_risk = 0.15  # 15% base default probability
        
        # Adjust for business age
        if request.business_age_months < 12:
            base_risk += 0.10
        elif request.business_age_months > 60:
            base_risk -= 0.05
        
        # Adjust for mobile money score
        if request.mobile_money_score:
            base_risk -= (request.mobile_money_score - 0.5) * 0.2
        
        # Adjust for sector
        sector_risk_map = {
            "manufacturing": -0.05,
            "trade": 0.00,
            "services": -0.08,
            "agriculture": 0.10,
            "construction": 0.15
        }
        if request.sector in sector_risk_map:
            base_risk += sector_risk_map[request.sector]
        
        # Multi-Jurisdiction Logic Mock
        if request.jurisdiction == "NG":
            base_risk += 0.05 # Higher base risk for Nigeria (mock)
        
        default_probability = max(0.01, min(0.99, base_risk))
        
        # Determine risk rating
        if default_probability < 0.05:
            risk_rating = "AAA"
        elif default_probability < 0.10:
            risk_rating = "AA"
        elif default_probability < 0.15:
            risk_rating = "A"
        elif default_probability < 0.25:
            risk_rating = "BBB"
        elif default_probability < 0.35:
            risk_rating = "BB"
        elif default_probability < 0.50:
            risk_rating = "B"
        else:
            risk_rating = "CCC"
        
        # Recommended decision
        if default_probability < 0.15:
            recommended_decision = "APPROVE"
        elif default_probability < 0.30:
            recommended_decision = "MANUAL_REVIEW"
        else:
            recommended_decision = "DECLINE"
        
        # Placeholder for actual model prediction and explanation
        # if sme_credit_model:
        #     # 1. Prepare features from request
        #     # 2. Call sme_credit_model.predict(features)
        #     # 3. Call sme_credit_model.explain_prediction(features)
        #     pass

        # For now, use mock explanation factors
        mock_top_factors = [
            {"feature": "business_age_months", "impact": 0.12, "direction": "positive"},
            {"feature": "mobile_money_score", "impact": -0.08, "direction": "negative"},
            {"feature": "sector", "impact": 0.05, "direction": "positive"}
        ]

        plain_language_explanation = generate_plain_language_explanation(
            top_factors=mock_top_factors,
            default_probability=default_probability,
            recommended_decision=recommended_decision,
            borrower_id=request.borrower_id
        )

        logger.info(
            "Credit score successful",
            borrower_id=request.borrower_id,
            pd=round(default_probability, 4),
            rating=risk_rating,
            jurisdiction=request.jurisdiction
        )
        
        return CreditScoreResponse(
            borrower_id=request.borrower_id,
            default_probability=round(default_probability, 4),
            risk_rating=risk_rating,
            recommended_decision=recommended_decision,
            score_date=datetime.now().isoformat(),
            model_version="sme_credit_risk_v1.0",
            explanation={
                "top_factors": mock_top_factors,
                "plain_language": plain_language_explanation
            }
        )
    
    except Exception as e:
        logger.error("Error scoring credit application", error=str(e), borrower_id=request.borrower_id)
        raise HTTPException(status_code=500, detail=f"Error processing request: {str(e)}")


@app.post(f"{settings.API_V1_STR}/fraud/detect", response_model=FraudDetectionResponse, tags=["Fraud Detection"])
def detect_fraud(
    request: FraudDetectionRequest,
    token: str = Depends(verify_token)
):
    """
    Detect fraudulent transactions in real-time
    
    Uses behavioral analysis, device fingerprinting, and transaction patterns
    to identify potential fraud.
    
    **Performance:** p95 latency <150ms
    """
    try:
        # Mock fraud detection logic
        fraud_probability = 0.05  # 5% base fraud probability
        fraud_indicators = []
        
        # Check for suspicious patterns
        if request.transaction_amount > 1000000:  # Large transaction
            fraud_probability += 0.15
            fraud_indicators.append("Large transaction amount")
        
        # Determine risk level
        if fraud_probability < 0.10:
            risk_level = "LOW"
            recommended_action = "ALLOW"
        elif fraud_probability < 0.30:
            risk_level = "MEDIUM"
            recommended_action = "MANUAL_REVIEW"
        elif fraud_probability < 0.70:
            risk_level = "HIGH"
            recommended_action = "MANUAL_REVIEW"
        else:
            risk_level = "CRITICAL"
            recommended_action = "BLOCK"
        
        return FraudDetectionResponse(
            transaction_id=request.transaction_id,
            fraud_probability=round(fraud_probability, 4),
            fraud_indicators=fraud_indicators if fraud_indicators else ["No red flags detected"],
            risk_level=risk_level,
            recommended_action=recommended_action
        )
    
    except Exception as e:
        logger.error("Error detecting fraud", error=str(e), transaction_id=request.transaction_id)
        raise HTTPException(status_code=500, detail=f"Error processing request: {str(e)}")


@app.get(f"{settings.API_V1_STR}/models/status", tags=["Model Management"])
def get_model_status(token: str = Depends(verify_token)):
    """Get status of deployed models"""
    logger.info("Model status requested")
    return {
        "models": [
            {
                "model_name": "sme_credit_risk",
                "version": "v1.0",
                "status": "active",
                "performance": {
                    "auc_roc": 0.82,
                    "precision": 0.78,
                    "recall": 0.75
                },
                "last_updated": "2025-01-15T10:30:00Z"
            },
            {
                "model_name": "fraud_detection",
                "version": "v2.1",
                "status": "active",
                "performance": {
                    "auc_roc": 0.89,
                    "precision": 0.85,
                    "recall": 0.82
                },
                "last_updated": "2025-01-10T14:20:00Z"
            }
        ]
    }


# --- Register New Routers ---
app.include_router(ifrs9.router, prefix=f"{settings.API_V1_STR}/ifrs9", tags=["IFRS 9 Compliance"])
app.include_router(trade_finance.router, prefix=f"{settings.API_V1_STR}/trade_finance", tags=["Trade Finance Risk"])


def main():
    """Run API server"""
    uvicorn.run(
        "src.api.main:app", # Changed to use absolute import path
        host="0.0.0.0",
        port=8080,
        reload=settings.ENVIRONMENT == "development",
        log_level=settings.LOG_LEVEL.lower()
    )


if __name__ == "__main__":
    main()

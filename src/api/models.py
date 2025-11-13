"""
API Data Models
Pydantic models for request and response payloads.
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict

# --- Core Models ---
class HealthCheckResponse(BaseModel):
    """Response model for the health check endpoint."""
    status: str
    timestamp: str
    version: str
    service: str

# --- Credit Risk Models ---
class CreditScoreRequest(BaseModel):
    """Credit scoring request"""
    borrower_id: str = Field(..., description="Unique borrower identifier")
    loan_amount: float = Field(..., gt=0, description="Requested loan amount (USD)")
    loan_purpose: str = Field(..., description="Purpose of loan")
    business_age_months: int = Field(..., ge=0, description="Business age in months")
    annual_revenue: Optional[float] = Field(None, description="Annual revenue (USD)")
    sector: Optional[str] = Field(None, description="Business sector")
    province: Optional[str] = Field(None, description="Operating province/region")
    mobile_money_score: Optional[float] = Field(None, ge=0, le=1, description="Mobile money behavior score")
    jurisdiction: str = Field("ZA", description="Regulatory jurisdiction (e.g., ZA, NG, KE)")
    
    # Fields for Affordability Assessment
    annual_income: float = Field(..., gt=0, description="Borrower's annual income (USD)")
    existing_debt_payments_annual: float = Field(..., ge=0, description="Total annual payments for existing debts (USD)")
    requested_loan_payment_annual: float = Field(..., ge=0, description="Annual payment for the requested loan (USD)")
    
    class Config:
        schema_extra = {
            "example": {
                "borrower_id": "SME12345",
                "loan_amount": 500000,
                "loan_purpose": "working_capital",
                "business_age_months": 36,
                "annual_revenue": 2000000,
                "sector": "manufacturing",
                "province": "Gauteng",
                "mobile_money_score": 0.75,
                "jurisdiction": "ZA",
                "annual_income": 1000000,
                "existing_debt_payments_annual": 200000,
                "requested_loan_payment_annual": 150000
            }
        }

class CreditScoreExplanation(BaseModel):
    """Detailed explanation of a credit scoring decision"""
    top_factors: List[Dict[str, Any]] = Field(..., description="Top contributing factors with impact and direction.")
    plain_language: str = Field(..., description="Human-readable explanation of the credit decision.")


class CreditScoreResponse(BaseModel):
    """Credit scoring response"""
    borrower_id: str
    default_probability: float = Field(..., description="Probability of default (0-1)")
    risk_rating: str = Field(..., description="Risk rating (AAA, AA, A, BBB, BB, B, CCC, CC, C, D)")
    recommended_decision: str = Field(..., description="APPROVE, DECLINE, or MANUAL_REVIEW")
    score_date: str
    model_version: str
    explanation: Optional[CreditScoreExplanation] = Field(None, description="Detailed explanation of the credit decision.")


# --- Fraud Detection Models ---
class FraudDetectionRequest(BaseModel):
    """Fraud detection request"""
    transaction_id: str
    borrower_id: str
    transaction_amount: float
    transaction_type: str
    timestamp: str
    ip_address: Optional[str] = None
    device_id: Optional[str] = None


class FraudDetectionResponse(BaseModel):
    """Fraud detection response"""
    transaction_id: str
    fraud_probability: float
    fraud_indicators: List[str]
    risk_level: str  # LOW, MEDIUM, HIGH, CRITICAL
    recommended_action: str  # ALLOW, BLOCK, MANUAL_REVIEW


# --- IFRS 9 Models ---
class IFRS9Request(BaseModel):
    """IFRS 9 ECL calculation request"""
    loan_id: str = Field(..., description="Unique loan identifier")
    jurisdiction: str = Field("ZA", description="Regulatory jurisdiction (e.g., ZA, NG, KE)")
    pd: float = Field(..., ge=0, le=1, description="Probability of Default (PD)")
    lgd: float = Field(..., ge=0, le=1, description="Loss Given Default (LGD)")
    ead: float = Field(..., ge=0, description="Exposure at Default (EAD)")

class IFRS9Response(BaseModel):
    """IFRS 9 ECL calculation response"""
    loan_id: str
    ecl_amount: float = Field(..., description="Expected Credit Loss amount")
    ifrs9_stage: int = Field(..., description="IFRS 9 Stage (1, 2, or 3)")
    calculation_date: str
    model_version: str
    details: Dict


# --- Trade Finance Models ---
class TradeFinanceRequest(BaseModel):
    """Trade Finance risk scoring request"""
    transaction_id: str = Field(..., description="Unique trade transaction identifier")
    product_type: str = Field(..., description="Type of trade finance product (e.g., LC, Guarantee, Factoring)")
    country_of_origin: str = Field(..., description="Country of origin for the goods (e.g., ZA, NG)")
    commodity: str = Field(..., description="Commodity being traded (e.g., Cocoa, Copper)")
    value: float = Field(..., gt=0, description="Transaction value in USD")

class TradeFinanceResponse(BaseModel):
    """Trade Finance risk scoring response"""
    transaction_id: str
    risk_score: float = Field(..., description="Overall trade risk score (0-1)")
    risk_rating: str = Field(..., description="Risk rating (LOW, MEDIUM, HIGH)")
    recommended_action: str
    score_date: str
    factors: Dict

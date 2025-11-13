"""
This module defines the loan origination flow using Genkit.
"""
import os
from genkit.ai import Genkit
from genkit.plugins.google_genai import GoogleAI
from src.api.main import score_credit_application, detect_fraud
from src.api.models import CreditScoreRequest, FraudDetectionRequest

# Initialize Genkit with the Google AI plugin
ai = Genkit(
    plugins=[GoogleAI()],
    model='googleai/gemini-1.5-flash',
)

def document_verification(application_id: str) -> dict:
    """
    Verifies the documents submitted with a loan application.
    
    In a real implementation, this would involve calling a document processing
    service (e.g., Google Document AI) to extract and validate information
    from uploaded documents.
    """
    print(f"Verifying documents for application {application_id}...")
    # Simulate document verification
    return {"status": "verified", "message": "Documents are in order."}

def compliance_check(application_id: str) -> dict:
    """
    Performs compliance checks for a loan application.
    
    This would involve checking against various regulatory and internal
    compliance rules.
    """
    print(f"Performing compliance checks for application {application_id}...")
    # Simulate compliance checks
    return {"status": "compliant", "message": "Application meets all compliance requirements."}

@ai.flow()
def loan_origination_flow(application_id: str, credit_score_request: CreditScoreRequest, fraud_detection_request: FraudDetectionRequest) -> dict:
    """
    Orchestrates the entire loan origination process.
    """
    print(f"Starting loan origination flow for application {application_id}...")
    
    # 1. Document Verification
    doc_verification_result = document_verification(application_id)
    if doc_verification_result["status"] != "verified":
        return {"decision": "rejected", "reason": "Document verification failed.", "details": doc_verification_result}
        
    # 2. Credit Scoring
    credit_score_result = score_credit_application(credit_score_request)
    if credit_score_result.recommended_decision == "DECLINE":
        return {"decision": "rejected", "reason": "Credit score too low.", "details": credit_score_result.dict()}
        
    # 3. Fraud Detection
    fraud_detection_result = detect_fraud(fraud_detection_request)
    if fraud_detection_result.recommended_action == "BLOCK":
        return {"decision": "rejected", "reason": "Potential fraud detected.", "details": fraud_detection_result.dict()}
        
    # 4. Compliance Check
    compliance_result = compliance_check(application_id)
    if compliance_result["status"] != "compliant":
        return {"decision": "rejected", "reason": "Compliance check failed.", "details": compliance_result}
        
    print(f"Loan origination flow completed for application {application_id}.")
    
    return {
        "decision": "approved",
        "reason": "Application meets all criteria.",
        "details": {
            "document_verification": doc_verification_result,
            "credit_score": credit_score_result.dict(),
            "fraud_detection": fraud_detection_result.dict(),
            "compliance": compliance_result,
        }
    }

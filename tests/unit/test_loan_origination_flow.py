"""
Unit tests for the loan origination flow.
"""
import unittest
from unittest.mock import patch
from src.flows.loan_origination_flow import loan_origination_flow


import unittest
from unittest.mock import patch
from src.flows.loan_origination_flow import loan_origination_flow
from src.api.models import CreditScoreRequest, FraudDetectionRequest, CreditScoreResponse, FraudDetectionResponse
from datetime import datetime

class TestLoanOriginationFlow(unittest.TestCase):
    """
    Test suite for the loan origination flow.
    """

    @patch('src.flows.loan_origination_flow.compliance_check')
    @patch('src.flows.loan_origination_flow.detect_fraud')
    @patch('src.flows.loan_origination_flow.score_credit_application')
    @patch('src.flows.loan_origination_flow.document_verification')
    def test_loan_origination_flow_approved(
        self,
        mock_document_verification,
        mock_score_credit_application,
        mock_detect_fraud,
        mock_compliance_check,
    ):
        """
        Test the loan origination flow for an approved application.
        """
        # Mock the service calls to return successful responses
        mock_document_verification.return_value = {"status": "verified", "message": "Documents are in order."}
        mock_score_credit_application.return_value = CreditScoreResponse(
            borrower_id="test_borrower",
            default_probability=0.1,
            risk_rating="A",
            recommended_decision="APPROVE",
            score_date=datetime.now().isoformat(),
            model_version="v1",
            explanation={}
        )
        mock_detect_fraud.return_value = FraudDetectionResponse(
            transaction_id="test_transaction",
            fraud_probability=0.05,
            fraud_indicators=[],
            risk_level="LOW",
            recommended_action="ALLOW"
        )
        mock_compliance_check.return_value = {"status": "compliant", "message": "Application meets all compliance requirements."}
        
        credit_score_request = CreditScoreRequest(
            borrower_id="test_borrower",
            annual_income=100000,
            existing_debt_payments_annual=20000,
            requested_loan_payment_annual=10000,
            business_age_months=24,
            sector="trade",
            jurisdiction="ZA",
            mobile_money_score=0.8
        )
        fraud_detection_request = FraudDetectionRequest(
            transaction_id="test_transaction",
            transaction_amount=5000,
            user_id="test_user"
        )

        # Call the flow
        result = loan_origination_flow("test_app_id", credit_score_request, fraud_detection_request)
        
        # Assert the final decision
        self.assertEqual(result["decision"], "approved")
        
        # Assert that all steps were called
        mock_document_verification.assert_called_once_with("test_app_id")
        mock_score_credit_application.assert_called_once_with(credit_score_request)
        mock_detect_fraud.assert_called_once_with(fraud_detection_request)
        mock_compliance_check.assert_called_once_with("test_app_id")

    @patch('src.flows.loan_origination_flow.document_verification')
    def test_loan_origination_flow_rejected_doc_verification(self, mock_document_verification):
        """
        Test the loan origination flow for a rejection at the document verification stage.
        """
        # Mock the document verification to return a failed response
        mock_document_verification.return_value = {"status": "failed", "message": "Invalid documents."}
        
        credit_score_request = CreditScoreRequest(
            borrower_id="test_borrower",
            annual_income=100000,
            existing_debt_payments_annual=20000,
            requested_loan_payment_annual=10000,
            business_age_months=24,
            sector="trade",
            jurisdiction="ZA",
            mobile_money_score=0.8
        )
        fraud_detection_request = FraudDetectionRequest(
            transaction_id="test_transaction",
            transaction_amount=5000,
            user_id="test_user"
        )

        # Call the flow
        result = loan_origination_flow("test_app_id", credit_score_request, fraud_detection_request)
        
        # Assert the final decision
        self.assertEqual(result["decision"], "rejected")
        self.assertEqual(result["reason"], "Document verification failed.")
        
        # Assert that only the document verification step was called
        mock_document_verification.assert_called_once_with("test_app_id")

if __name__ == '__main__':
    unittest.main()

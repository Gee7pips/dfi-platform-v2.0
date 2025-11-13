"""
Trade Finance Risk Service
Handles specialized risk scoring for trade finance products (L/C, Guarantees, etc.).
"""
from typing import Dict, Any
from datetime import datetime
from .base_service import BaseService

class TradeFinanceService(BaseService):
    """
    Service for Trade Finance risk assessment.
    """
    def __init__(self):
        super().__init__("TradeFinanceService")
        self.logger.info("Trade Finance Service initialized.")

    def score_trade_transaction(self, transaction_id: str, product_type: str, country_of_origin: str, commodity: str, value: float) -> Dict[str, Any]:
        """
        Scores a trade finance transaction based on various risk factors.
        
        Args:
            transaction_id: Unique identifier for the transaction.
            product_type: Type of trade finance product (e.g., 'LC', 'Guarantee', 'Factoring').
            country_of_origin: Country where the goods originate.
            commodity: The commodity being traded (e.g., 'Cocoa', 'Copper', 'Oil').
            value: Transaction value in USD.
            
        Returns:
            A dictionary containing the overall risk score and contributing factors.
        """
        self._mock_delay(50, 150)
        
        # 1. Country Risk (Simplified Mock)
        country_risk_map = {
            "ZA": 0.1, "NG": 0.3, "KE": 0.2, "GH": 0.25, "EG": 0.15, "DEFAULT": 0.4
        }
        country_risk = country_risk_map.get(country_of_origin, country_risk_map["DEFAULT"])

        # 2. Commodity Volatility Risk (Simplified Mock)
        commodity_risk_map = {
            "Cocoa": 0.3, "Copper": 0.2, "Oil": 0.4, "Machinery": 0.1, "DEFAULT": 0.2
        }
        commodity_risk = commodity_risk_map.get(commodity, commodity_risk_map["DEFAULT"])

        # 3. Product Type Risk (Simplified Mock)
        product_risk_map = {
            "LC": 0.1, "Guarantee": 0.2, "Factoring": 0.3
        }
        product_risk = product_risk_map.get(product_type, 0.2)

        # 4. Overall Risk Score (Weighted Average)
        # Weights: Country (40%), Commodity (30%), Product (30%)
        overall_risk_score = (
            (country_risk * 0.4) + 
            (commodity_risk * 0.3) + 
            (product_risk * 0.3)
        )
        
        # 5. Risk Rating
        if overall_risk_score < 0.20:
            risk_rating = "LOW"
        elif overall_risk_score < 0.30:
            risk_rating = "MEDIUM"
        else:
            risk_rating = "HIGH"

        self.logger.info(
            "Trade transaction scored",
            transaction_id=transaction_id,
            product_type=product_type,
            country=country_of_origin,
            risk_score=round(overall_risk_score, 4),
            risk_rating=risk_rating
        )

        return {
            "transaction_id": transaction_id,
            "risk_score": round(overall_risk_score, 4),
            "risk_rating": risk_rating,
            "recommended_action": "MANUAL_REVIEW" if risk_rating == "HIGH" else "PROCEED",
            "score_date": datetime.now().isoformat(),
            "factors": {
                "country_risk": round(country_risk, 4),
                "commodity_volatility": round(commodity_risk, 4),
                "product_risk": round(product_risk, 4),
                "transaction_value": value
            }
        }

# Initialize the service for dependency injection/global access
trade_finance_service = TradeFinanceService()

from typing import List, Dict, Any

def generate_plain_language_explanation(
    top_factors: List[Dict[str, Any]],
    default_probability: float,
    recommended_decision: str,
    borrower_id: str
) -> str:
    """
    Generates a plain-language explanation for a credit decision based on top contributing factors.
    In a production system, this would leverage a GenAI model (e.g., Gemini) to provide
    more nuanced and context-aware explanations.

    Args:
        top_factors: A list of dictionaries, each containing 'feature', 'impact', and 'direction'.
        default_probability: The predicted probability of default.
        recommended_decision: The recommended decision (APPROVE, MANUAL_REVIEW, DECLINE).
        borrower_id: The ID of the borrower.

    Returns:
        A human-readable string explaining the credit decision.
    """
    explanation_parts = []
    
    if recommended_decision == "APPROVE":
        explanation_parts.append(f"The loan application for borrower {borrower_id} is recommended for APPROVAL with a low default probability of {default_probability:.2%}.")
        explanation_parts.append("Key positive factors contributing to this decision include:")
    elif recommended_decision == "DECLINE":
        explanation_parts.append(f"The loan application for borrower {borrower_id} is recommended for DECLINE due to a high default probability of {default_probability:.2%}.")
        explanation_parts.append("Primary factors contributing to this decision include:")
    else: # MANUAL_REVIEW
        explanation_parts.append(f"The loan application for borrower {borrower_id} requires MANUAL REVIEW due to a moderate default probability of {default_probability:.2%}.")
        explanation_parts.append("Factors influencing this decision include:")

    for factor in top_factors:
        feature = factor['feature'].replace('_', ' ').title()
        impact = abs(factor['impact'])
        direction = "positively" if factor['direction'] == "positive" else "negatively"
        explanation_parts.append(f"- {feature} ({direction} impacting the risk by {impact:.1f}%).")

    explanation_parts.append("\nFor more details, please refer to the detailed credit report.")
    
    return "\n".join(explanation_parts)

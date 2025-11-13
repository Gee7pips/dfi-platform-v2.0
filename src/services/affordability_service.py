from typing import Dict, Any

# Define the maximum allowed Debt-to-Income (DTI) ratio for affordability
MAX_AFFORDABLE_DTI = 0.45  # 45% as per NCA S80-81 example in framework

def assess_affordability(loan_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Simulates an affordability assessment Cloud Function.
    Calculates Debt-to-Income (DTI) ratio and determines if the loan is affordable.

    Args:
        loan_data: A dictionary containing relevant financial information,
                   e.g., 'annual_income', 'existing_debt_payments_annual',
                   'requested_loan_payment_annual'.

    Returns:
        A dictionary with the affordability decision and details.
    """
    annual_income = loan_data.get('annual_income', 0.0)
    existing_debt_payments_annual = loan_data.get('existing_debt_payments_annual', 0.0)
    requested_loan_payment_annual = loan_data.get('requested_loan_payment_annual', 0.0)

    total_debt_payments_annual = existing_debt_payments_annual + requested_loan_payment_annual

    if annual_income <= 0:
        dti_ratio = float('inf') # Cannot assess with zero income
    else:
        dti_ratio = total_debt_payments_annual / annual_income

    is_affordable = dti_ratio <= MAX_AFFORDABLE_DTI

    decision = {
        "is_affordable": is_affordable,
        "dti_ratio": round(dti_ratio, 4),
        "max_affordable_dti": MAX_AFFORDABLE_DTI,
        "total_debt_payments_annual": total_debt_payments_annual,
        "annual_income": annual_income,
        "decision_reason": "Loan is affordable" if is_affordable else "Debt-to-Income ratio exceeds maximum allowed."
    }

    return decision

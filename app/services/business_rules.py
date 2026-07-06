from datetime import date


def calculate_payout_with_rules(
    loss_amount: float,
    coverage_limit: float,
    deductible: float,
    customer_age: int,
    state: str,
    cause: str,
    claim_count: int
) -> float:
    """
    Calculate final payout with all business rules
    
    Rules:
    1. Loss amount cannot be negative (handled before this)
    2. Loss date cannot be in future (handled before this)
    3. Claim date cannot be earlier than policy issue date (handled before this)
    4. Final payout cannot exceed policy coverage limit
    5. Final payout cannot be negative
    6. Customers younger than 18 get 50% payout
    7. Flood claims in California incur additional 10% deductible
    8. If customer has >5 claims, flag as fraud (handled elsewhere)
    """
    
    # Base payout calculation
    final_payout = loss_amount - deductible
    
    # Rule 5: Cannot be negative
    if final_payout < 0:
        final_payout = 0
    
    # Rule 4: Cannot exceed coverage limit
    final_payout = min(final_payout, coverage_limit)
    
    # Rule 6: Under 18 gets 50%
    if customer_age < 18:
        final_payout = final_payout * 0.5
    
    # Rule 7: Flood in CA additional 10% deductible
    if cause.lower() == "flood" and state.upper() == "CA":
        additional_deductible = loss_amount * 0.10
        final_payout = max(0, final_payout - additional_deductible)
    
    # Round to 2 decimal places
    final_payout = round(final_payout, 2)
    
    return final_payout


def check_fraud_flag(claim_count: int) -> bool:
    """
    Rule 8: Flag as potential fraud if customer has more than 5 claims
    """
    return claim_count > 5


def validate_claim_rules(
    loss_amount: float,
    loss_date: date,
    claim_date: date,
    policy_issue_date: date
) -> tuple[bool, list[str]]:
    """
    Validate all claim business rules
    Returns: (is_valid, list_of_errors)
    """
    errors = []
    
    # Rule 1: Loss amount cannot be negative
    if loss_amount < 0:
        errors.append("Loss amount cannot be negative")
    
    # Rule 2: Loss date cannot be in the future
    if loss_date > date.today():
        errors.append("Loss date cannot be in the future")
    
    # Rule 3: Claim date cannot be earlier than policy issue date
    if claim_date < policy_issue_date:
        errors.append("Claim date cannot be earlier than policy issue date")
    
    return len(errors) == 0, errors
from app.services.business_rules import calculate_payout_with_rules


def calculate_payout(
    loss_amount: float,
    coverage_limit: float,
    deductible: float,
    customer_age: int,
    state: str,
    cause: str,
    claim_count: int,
):
    """
    Wrapper function to calculate final payout.
    """

    return calculate_payout_with_rules(
        loss_amount=loss_amount,
        coverage_limit=coverage_limit,
        deductible=deductible,
        customer_age=customer_age,
        state=state,
        cause=cause,
        claim_count=claim_count,
    )
from datetime import date
import pandas as pd


# ==========================
# Required Columns
# ==========================

CUSTOMER_COLUMNS = [
    "customer_id",
    "name",
    "age",
    "city",
    "state"
]

POLICY_COLUMNS = [
    "policy_id",
    "customer_id",
    "policy_issue_date",
    "coverage_limit",
    "deductible",
    "state"
]

CLAIM_COLUMNS = [
    "claim_id",
    "policy_id",
    "claim_date",
    "loss_date",
    "loss_amount",
    "cause"
]


# ==========================
# Column Validation
# ==========================

def validate_customer_columns(df):
    missing = [
        col for col in CUSTOMER_COLUMNS
        if col not in df.columns
    ]
    
    if missing:
        raise ValueError(
            f"Customer CSV Missing Columns: {', '.join(missing)}"
        )


def validate_policy_columns(df):
    missing = [
        col for col in POLICY_COLUMNS
        if col not in df.columns
    ]
    
    if missing:
        raise ValueError(
            f"Policy CSV Missing Columns: {', '.join(missing)}"
        )


def validate_claim_columns(df):
    missing = [
        col for col in CLAIM_COLUMNS
        if col not in df.columns
    ]
    
    if missing:
        raise ValueError(
            f"Claims CSV Missing Columns: {', '.join(missing)}"
        )


# ==========================
# Business Rule Validation
# ==========================

def validate_loss_amount(amount):
    if amount < 0:
        return False
    return True


def validate_future_date(loss_date):
    if loss_date > date.today():
        return False
    return True


def validate_customer_age(age):
    return age >= 0 and age <= 150


def validate_coverage_limit(limit):
    return limit > 0


def validate_deductible(deductible):
    return deductible >= 0


def validate_claim_date(claim_date, policy_issue_date):
    return claim_date >= policy_issue_date


def validate_final_payout(payout):
    return payout >= 0
from datetime import date, datetime
from typing import Optional, List
from pydantic import BaseModel, Field, validator


# ===========================
# Customer Schemas
# ===========================

class CustomerBase(BaseModel):
    customer_id: str
    name: str
    age: int
    city: str
    state: str
    
    @validator('age')
    def validate_age(cls, v):
        if v < 0:
            raise ValueError('Age cannot be negative')
        if v > 150:
            raise ValueError('Age cannot be more than 150')
        return v


class CustomerResponse(CustomerBase):
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class CustomerWithClaims(CustomerBase):
    claim_count: int = 0
    total_payout: float = 0.0


# ===========================
# Policy Schemas
# ===========================

class PolicyBase(BaseModel):
    policy_id: str
    customer_id: str
    policy_issue_date: date
    coverage_limit: float = Field(gt=0, description="Coverage limit must be positive")
    deductible: float = Field(ge=0, description="Deductible cannot be negative")
    state: str
    
    @validator('coverage_limit')
    def validate_coverage_limit(cls, v):
        if v <= 0:
            raise ValueError('Coverage limit must be positive')
        return v


class PolicyResponse(PolicyBase):
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


# ===========================
# Claim Schemas
# ===========================

class ClaimBase(BaseModel):
    claim_id: str
    policy_id: str
    loss_date: date
    claim_date: date
    cause: str
    loss_amount: float = Field(ge=0, description="Loss amount cannot be negative")
    
    @validator('loss_date')
    def validate_loss_date(cls, v):
        if v > date.today():
            raise ValueError('Loss date cannot be in the future')
        return v
    
    @validator('claim_date')
    def validate_claim_date(cls, v):
        if v > date.today():
            raise ValueError('Claim date cannot be in the future')
        return v


class ClaimResponse(ClaimBase):
    final_payout: float
    fraud_flag: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class ClaimDetailResponse(BaseModel):
    """Detailed claim response with customer and policy information"""
    claim: dict
    customer: dict
    policy: dict
    calculated_payout: float
    claim_count: int
    fraud_flagged: bool


class ClaimSearchResponse(BaseModel):
    total: int
    skip: int
    limit: int
    claims: List[dict]


# ===========================
# Health Check Schema
# ===========================

class HealthResponse(BaseModel):
    status: str
    database: str
    uptime: str


# ===========================
# Upload Response Schema
# ===========================

class UploadResponse(BaseModel):
    total_records: int
    inserted: int
    rejected: int
    errors: List[str] = []
    warnings: List[str] = []


# ===========================
# Report Schemas
# ===========================

class StateReportItem(BaseModel):
    state: str
    total_claims: int
    average_payout: float
    maximum_payout: float
    total_payout: float


class StateReportResponse(BaseModel):
    state_report: List[StateReportItem]


class TopCustomerItem(BaseModel):
    customer_id: str
    name: str
    city: str
    state: str
    total_payout: float
    claim_count: int
    average_payout: float


class TopCustomersResponse(BaseModel):
    top_customers: List[TopCustomerItem]
    total_customers: int


# ===========================
# Error Schemas
# ===========================

class ErrorResponse(BaseModel):
    error: str
    message: str
    details: Optional[List[str]] = None
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from datetime import date
import logging

from app.database import get_db
from app.models import Claim, Policy, Customer
from app.crud import (
    get_claim_by_id,
    get_claims_with_filters,
    get_claim_count_by_customer,
    update_claim
)
from app.schemas import ClaimDetailResponse, ClaimSearchResponse
from app.services.business_rules import calculate_payout_with_rules

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/claims",
    tags=["Claims"]
)


@router.get("/{claim_id}", response_model=ClaimDetailResponse)
def get_claim_details(claim_id: str, db: Session = Depends(get_db)):
    """
    Get claim details with customer, policy information and calculated payout
    """
    try:
        # Get claim directly
        claim = db.query(Claim).filter(Claim.claim_id == claim_id).first()
        
        if not claim:
            raise HTTPException(
                status_code=404,
                detail=f"Claim {claim_id} not found"
            )
        
        # Get policy
        policy = db.query(Policy).filter(Policy.policy_id == claim.policy_id).first()
        if not policy:
            raise HTTPException(
                status_code=404,
                detail=f"Policy {claim.policy_id} not found"
            )
        
        # Get customer
        customer = db.query(Customer).filter(Customer.customer_id == policy.customer_id).first()
        if not customer:
            raise HTTPException(
                status_code=404,
                detail=f"Customer {policy.customer_id} not found"
            )
        
        # Get claim count for fraud detection
        claim_count = db.query(Claim).join(Policy).filter(
            Policy.customer_id == customer.customer_id
        ).count()
        
        # Calculate payout with all business rules
        final_payout = calculate_payout_with_rules(
            loss_amount=claim.loss_amount,
            coverage_limit=policy.coverage_limit,
            deductible=policy.deductible,
            customer_age=customer.age,
            state=policy.state,
            cause=claim.cause,
            claim_count=claim_count
        )
        
        # Update payout if different
        if final_payout != claim.final_payout:
            claim.final_payout = final_payout
            db.commit()
            db.refresh(claim)
        
        response = ClaimDetailResponse(
            claim={
                "claim_id": claim.claim_id,
                "loss_date": claim.loss_date,
                "claim_date": claim.claim_date,
                "cause": claim.cause,
                "loss_amount": claim.loss_amount,
                "final_payout": final_payout,
                "fraud_flag": claim_count > 5
            },
            customer={
                "customer_id": customer.customer_id,
                "name": customer.name,
                "age": customer.age,
                "city": customer.city,
                "state": customer.state
            },
            policy={
                "policy_id": policy.policy_id,
                "issue_date": policy.policy_issue_date,
                "coverage_limit": policy.coverage_limit,
                "deductible": policy.deductible,
                "state": policy.state
            },
            calculated_payout=final_payout,
            claim_count=claim_count,
            fraud_flagged=claim_count > 5
        )
        
        logger.info(f"Retrieved claim details for {claim_id}")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving claim {claim_id}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving claim: {str(e)}"
        )


@router.get("/", response_model=ClaimSearchResponse)
def search_claims(
    city: Optional[str] = Query(None, description="Filter by city"),
    state: Optional[str] = Query(None, description="Filter by state"),
    cause: Optional[str] = Query(None, description="Filter by cause"),
    start_date: Optional[date] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[date] = Query(None, description="End date (YYYY-MM-DD)"),
    min_payout: Optional[float] = Query(None, description="Minimum payout amount"),
    max_payout: Optional[float] = Query(None, description="Maximum payout amount"),
    sort_by: str = Query("loss_date", description="Sort by field (loss_date, final_payout, etc.)"),
    sort_order: str = Query("desc", description="Sort order (asc/desc)"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Number of records to return"),
    db: Session = Depends(get_db)
):
    """
    Search claims with filters and sorting
    """
    try:
        # Build query
        query = db.query(Claim).join(Policy).join(Customer)
        
        # Apply filters
        if city:
            query = query.filter(Customer.city == city)
        if state:
            query = query.filter(Customer.state == state)
        if cause:
            query = query.filter(Claim.cause == cause)
        if start_date:
            query = query.filter(Claim.loss_date >= start_date)
        if end_date:
            query = query.filter(Claim.loss_date <= end_date)
        if min_payout:
            query = query.filter(Claim.final_payout >= min_payout)
        if max_payout:
            query = query.filter(Claim.final_payout <= max_payout)
        
        # Apply sorting
        valid_sort_fields = ['loss_date', 'claim_date', 'final_payout', 'loss_amount']
        if sort_by not in valid_sort_fields:
            sort_by = 'loss_date'
        
        if sort_order.lower() == "desc":
            query = query.order_by(getattr(Claim, sort_by).desc())
        else:
            query = query.order_by(getattr(Claim, sort_by).asc())
        
        # Get total count
        total = query.count()
        
        # Apply pagination
        claims = query.offset(skip).limit(limit).all()
        
        result = []
        for claim in claims:
            customer = claim.policy.customer
            claim_count = db.query(Claim).join(Policy).filter(
                Policy.customer_id == customer.customer_id
            ).count()
            
            result.append({
                "claim_id": claim.claim_id,
                "loss_date": claim.loss_date,
                "cause": claim.cause,
                "loss_amount": claim.loss_amount,
                "final_payout": claim.final_payout,
                "customer_name": customer.name,
                "customer_city": customer.city,
                "customer_state": customer.state,
                "policy_id": claim.policy_id,
                "fraud_flag": claim_count > 5
            })
        
        logger.info(f"Search claims returned {len(result)} results")
        
        return ClaimSearchResponse(
            total=total,
            skip=skip,
            limit=limit,
            claims=result
        )
        
    except Exception as e:
        logger.error(f"Error searching claims: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error searching claims: {str(e)}"
        )
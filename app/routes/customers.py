from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.crud import get_top_customers_by_payout, get_customer_by_id
from app.schemas import TopCustomersResponse, TopCustomerItem

router = APIRouter(
    prefix="/customers",
    tags=["Customers"]
)


@router.get("/top", response_model=TopCustomersResponse)
def get_top_customers(
    n: int = Query(10, description="Number of top customers to return", ge=1, le=100),
    db: Session = Depends(get_db)
):
    """
    Get top customers with highest total payouts
    """
    try:
        top_customers = get_top_customers_by_payout(db, limit=n)
        
        result = []
        for customer in top_customers:
            result.append(TopCustomerItem(
                customer_id=customer.customer_id,
                name=customer.name,
                city=customer.city,
                state=customer.state,
                total_payout=float(customer.total_payout),
                claim_count=customer.claim_count,
                average_payout=float(customer.total_payout / customer.claim_count) if customer.claim_count > 0 else 0
            ))
        
        return TopCustomersResponse(
            top_customers=result,
            total_customers=len(result)
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving top customers: {str(e)}"
        )
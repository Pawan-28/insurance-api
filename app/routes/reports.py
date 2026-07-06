from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.crud import (
    get_state_report,
    get_top_cities_by_payout,
    get_claims_by_state_raw,
    get_avg_payout_by_cause
)
from app.schemas import StateReportResponse, StateReportItem

router = APIRouter(
    prefix="/reports",
    tags=["Reports"]
)


@router.get("/state", response_model=StateReportResponse)
def get_state_report_endpoint(db: Session = Depends(get_db)):
    """
    Get state-wise claim statistics
    """
    try:
        report = get_state_report(db)
        
        result = []
        for row in report:
            result.append(StateReportItem(
                state=row.state,
                total_claims=row.total_claims,
                average_payout=float(row.avg_payout) if row.avg_payout else 0,
                maximum_payout=float(row.max_payout) if row.max_payout else 0,
                total_payout=float(row.total_payout) if row.total_payout else 0
            ))
        
        return StateReportResponse(state_report=result)
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generating state report: {str(e)}"
        )


@router.get("/top-cities")
def get_top_cities_report(
    limit: int = Query(10, description="Number of cities to return", ge=1, le=50),
    db: Session = Depends(get_db)
):
    """
    Get top cities by payout (Raw SQL Example)
    """
    try:
        cities = get_top_cities_by_payout(db, limit)
        
        result = []
        for row in cities:
            result.append({
                "city": row.city,
                "total_claims": row.total_claims,
                "total_payout": float(row.total_payout),
                "average_payout": float(row.avg_payout)
            })
        
        return {
            "top_cities": result,
            "total_cities": len(result)
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generating top cities report: {str(e)}"
        )


@router.get("/claims-by-state")
def get_claims_by_state_raw_endpoint(db: Session = Depends(get_db)):
    """
    Get claims grouped by state (Raw SQL Example)
    """
    try:
        data = get_claims_by_state_raw(db)
        
        result = []
        for row in data:
            result.append({
                "state": row.state,
                "total_claims": row.total_claims,
                "total_payout": float(row.total_payout),
                "average_payout": float(row.avg_payout),
                "maximum_payout": float(row.max_payout),
                "minimum_payout": float(row.min_payout)
            })
        
        return {
            "claims_by_state": result,
            "total_states": len(result)
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generating claims by state report: {str(e)}"
        )


@router.get("/avg-payout-by-cause")
def get_avg_payout_by_cause_endpoint(db: Session = Depends(get_db)):
    """
    Get average payout by cause (Raw SQL Example)
    """
    try:
        data = get_avg_payout_by_cause(db)
        
        result = []
        for row in data:
            result.append({
                "cause": row.cause,
                "total_claims": row.total_claims,
                "avg_loss_amount": float(row.avg_loss_amount) if row.avg_loss_amount else 0,
                "avg_payout": float(row.avg_payout) if row.avg_payout else 0,
                "total_payout": float(row.total_payout) if row.total_payout else 0
            })
        
        return {
            "payout_by_cause": result,
            "total_causes": len(result)
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generating payout by cause report: {str(e)}"
        )
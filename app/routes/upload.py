from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from sqlalchemy.orm import Session
import logging

from app.database import get_db
from app.services.upload_service import process_csv_files
from app.schemas import UploadResponse

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/upload",
    tags=["Upload"]
)


@router.post("/", response_model=UploadResponse)
async def upload_files(
    customer_file: UploadFile = File(...),
    policy_file: UploadFile = File(...),
    claims_file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Upload CSV files for customers, policies, and claims
    """
    try:
        # Check file extensions
        files = [customer_file, policy_file, claims_file]
        
        for file in files:
            if not file.filename or not file.filename.endswith(".csv"):
                raise HTTPException(
                    status_code=400,
                    detail=f"{file.filename} is not a CSV file. Please upload CSV files only."
                )
        
        # Log file info
        logger.info(f"Uploading files - Customer: {customer_file.filename}, "
                   f"Policy: {policy_file.filename}, Claims: {claims_file.filename}")
        
        # Process CSV Files
        result = process_csv_files(
            customer_file,
            policy_file,
            claims_file,
            db
        )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error processing upload: {str(e)}"
        )
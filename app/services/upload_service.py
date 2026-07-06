import pandas as pd
import logging
from datetime import date
from fastapi import HTTPException

from app.services.validation import (
    validate_customer_columns,
    validate_policy_columns,
    validate_claim_columns,
)
from app.services.business_rules import calculate_payout_with_rules

from app.crud import (
    customer_exists,
    policy_exists,
    claim_exists,
    create_customer,
    create_policy,
    create_claim,
    save,
    rollback,
    get_claim_count_by_customer
)

logger = logging.getLogger(__name__)


def process_csv_files(customer_file, policy_file, claims_file, db):
    errors = []
    warnings = []
    inserted_count = 0
    rejected_count = 0
    
    try:
        # Read CSV Files with error handling
        try:
            customer_df = pd.read_csv(customer_file.file)
            policy_df = pd.read_csv(policy_file.file)
            claims_df = pd.read_csv(claims_file.file)
        except Exception as e:
            logger.error(f"Error reading CSV files: {str(e)}")
            raise HTTPException(status_code=400, detail=f"Error reading CSV files: {str(e)}")
        
        logger.info(f"Processing: {len(customer_df)} customers, {len(policy_df)} policies, {len(claims_df)} claims")
        total_records = len(customer_df) + len(policy_df) + len(claims_df)
        
        # Standardize Column Names
        customer_df.columns = customer_df.columns.str.strip().str.lower()
        policy_df.columns = policy_df.columns.str.strip().str.lower()
        claims_df.columns = claims_df.columns.str.strip().str.lower()
        
        # Validate Columns
        try:
            validate_customer_columns(customer_df)
            validate_policy_columns(policy_df)
            validate_claim_columns(claims_df)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        
        # Remove Duplicates
        customer_df = customer_df.drop_duplicates(subset=['customer_id'], keep='first')
        policy_df = policy_df.drop_duplicates(subset=['policy_id'], keep='first')
        claims_df = claims_df.drop_duplicates(subset=['claim_id'], keep='first')
        
        # Trim Spaces
        for df in [customer_df, policy_df, claims_df]:
            for col in df.select_dtypes(include=['object']).columns:
                df[col] = df[col].str.strip()
        
        # Handle NULL values
        customer_df = customer_df.fillna({
            'name': 'Unknown',
            'age': 0,
            'city': 'Unknown',
            'state': 'Unknown'
        })
        
        policy_df = policy_df.dropna(subset=['policy_id', 'customer_id', 'policy_issue_date'])
        claims_df = claims_df.dropna(subset=['claim_id', 'policy_id', 'loss_date'])
        
        # Convert Dates
        try:
            policy_df["policy_issue_date"] = pd.to_datetime(
                policy_df["policy_issue_date"], 
                dayfirst=True, 
                errors='coerce'
            )
            
            # Handle claim_date - if it doesn't exist, use loss_date
            if "claim_date" in claims_df.columns:
                claims_df["claim_date"] = pd.to_datetime(
                    claims_df["claim_date"], 
                    dayfirst=True, 
                    errors='coerce'
                )
            else:
                # If claim_date doesn't exist, use loss_date
                claims_df["claim_date"] = claims_df["loss_date"]
                logger.info("Using loss_date as claim_date")
            
            claims_df["loss_date"] = pd.to_datetime(
                claims_df["loss_date"], 
                dayfirst=True, 
                errors='coerce'
            )
        except Exception as e:
            logger.error(f"Error converting dates: {str(e)}")
            raise HTTPException(status_code=400, detail=f"Error converting dates: {str(e)}")
        
        # Remove rows with invalid dates
        policy_df = policy_df.dropna(subset=["policy_issue_date"])
        claims_df = claims_df.dropna(subset=["claim_date", "loss_date"])
        
        # -----------------------
        # Insert Customers
        # -----------------------
        customers_inserted = 0
        for _, row in customer_df.iterrows():
            try:
                if customer_exists(db, row["customer_id"]):
                    continue
                
                create_customer(db, {
                    "customer_id": row["customer_id"],
                    "name": row["name"],
                    "age": int(row["age"]),
                    "city": row["city"],
                    "state": row["state"]
                })
                customers_inserted += 1
                inserted_count += 1
            except Exception as e:
                logger.error(f"Error inserting customer {row.get('customer_id', 'unknown')}: {str(e)}")
                errors.append(f"Customer error: {str(e)}")
                rejected_count += 1
        
        try:
            save(db)
            logger.info(f"Inserted {customers_inserted} customers")
        except Exception as e:
            logger.error(f"Error saving customers: {str(e)}")
            rollback(db)
            raise HTTPException(status_code=500, detail=f"Database error saving customers: {str(e)}")
        
        # -----------------------
        # Insert Policies
        # -----------------------
        policies_inserted = 0
        for _, row in policy_df.iterrows():
            try:
                if policy_exists(db, row["policy_id"]):
                    errors.append(f"Duplicate Policy {row['policy_id']}")
                    rejected_count += 1
                    continue
                
                if not customer_exists(db, row["customer_id"]):
                    errors.append(f"Customer {row['customer_id']} not found for policy {row['policy_id']}")
                    rejected_count += 1
                    continue
                
                create_policy(db, {
                    "policy_id": row["policy_id"],
                    "customer_id": row["customer_id"],
                    "policy_issue_date": row["policy_issue_date"].date(),
                    "coverage_limit": float(row["coverage_limit"]),
                    "deductible": float(row["deductible"]),
                    "state": row["state"]
                })
                policies_inserted += 1
                inserted_count += 1
            except Exception as e:
                logger.error(f"Error inserting policy {row.get('policy_id', 'unknown')}: {str(e)}")
                errors.append(f"Policy error: {str(e)}")
                rejected_count += 1
        
        try:
            save(db)
            logger.info(f"Inserted {policies_inserted} policies")
        except Exception as e:
            logger.error(f"Error saving policies: {str(e)}")
            rollback(db)
            raise HTTPException(status_code=500, detail=f"Database error saving policies: {str(e)}")
        
        # -----------------------
        # Insert Claims with Business Rules
        # -----------------------
        claims_inserted = 0
        for _, row in claims_df.iterrows():
            try:
                # Check if claim already exists
                if claim_exists(db, row["claim_id"]):
                    errors.append(f"Duplicate Claim {row['claim_id']}")
                    rejected_count += 1
                    continue
                
                # Check if policy exists
                policy = policy_exists(db, row["policy_id"])
                if not policy:
                    errors.append(f"Policy {row['policy_id']} not found for claim {row['claim_id']}")
                    rejected_count += 1
                    continue
                
                # Rule 1: Loss amount cannot be negative
                try:
                    loss_amount = float(row["loss_amount"])
                except (ValueError, TypeError):
                    errors.append(f"Invalid loss amount for claim {row['claim_id']}")
                    rejected_count += 1
                    continue
                    
                if loss_amount < 0:
                    errors.append(f"Negative Loss Amount for claim {row['claim_id']}")
                    rejected_count += 1
                    continue
                
                # Rule 2: Loss date cannot be in the future
                try:
                    loss_date = row["loss_date"].date()
                except AttributeError:
                    errors.append(f"Invalid loss date for claim {row['claim_id']}")
                    rejected_count += 1
                    continue
                    
                if loss_date > date.today():
                    errors.append(f"Future Loss Date for claim {row['claim_id']}")
                    rejected_count += 1
                    continue
                
                # Rule 3: Claim date cannot be earlier than policy issue date
                try:
                    claim_date = row["claim_date"].date()
                except AttributeError:
                    errors.append(f"Invalid claim date for claim {row['claim_id']}")
                    rejected_count += 1
                    continue
                    
                if claim_date < policy.policy_issue_date:
                    errors.append(f"Claim date earlier than policy issue date for {row['claim_id']}")
                    rejected_count += 1
                    continue
                
                # Get customer
                customer = policy.customer
                
                # Get claim count for fraud detection (Rule 8)
                claim_count = get_claim_count_by_customer(db, customer.customer_id)
                
                # Apply all business rules to calculate payout
                final_payout = calculate_payout_with_rules(
                    loss_amount=loss_amount,
                    coverage_limit=float(policy.coverage_limit),
                    deductible=float(policy.deductible),
                    customer_age=int(customer.age),
                    state=policy.state,
                    cause=str(row["cause"]),
                    claim_count=claim_count
                )
                
                # Create claim
                create_claim(db, {
                    "claim_id": row["claim_id"],
                    "policy_id": row["policy_id"],
                    "loss_date": loss_date,
                    "claim_date": claim_date,
                    "cause": str(row["cause"]),
                    "loss_amount": loss_amount,
                    "final_payout": final_payout,
                    "fraud_flag": claim_count > 5  # Rule 8
                })
                
                claims_inserted += 1
                inserted_count += 1
                
                # Log warnings
                if claim_count > 5:
                    warnings.append(f"Potential fraud flagged for claim {row['claim_id']}")
                if customer.age < 18:
                    warnings.append(f"Underage customer for claim {row['claim_id']}")
                if str(row["cause"]).lower() == "flood" and policy.state.upper() == "CA":
                    warnings.append(f"Flood in CA additional deductible for claim {row['claim_id']}")
                    
            except Exception as e:
                logger.error(f"Error inserting claim {row.get('claim_id', 'unknown')}: {str(e)}")
                errors.append(f"Claim error: {str(e)}")
                rejected_count += 1
        
        try:
            save(db)
            logger.info(f"Inserted {claims_inserted} claims")
        except Exception as e:
            logger.error(f"Error saving claims: {str(e)}")
            rollback(db)
            raise HTTPException(status_code=500, detail=f"Database error saving claims: {str(e)}")
        
        # Return response
        return {
            "total_records": total_records,
            "inserted": inserted_count,
            "rejected": rejected_count,
            "errors": errors[:50],
            "warnings": warnings[:50]
        }
        
    except HTTPException:
        rollback(db)
        raise
    except Exception as e:
        rollback(db)
        logger.error(f"Error processing files: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Processing error: {str(e)}"
        )
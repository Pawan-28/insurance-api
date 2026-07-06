from sqlalchemy.orm import Session
from sqlalchemy import func, text
from sqlalchemy.orm import joinedload
from datetime import date

from app.models import Customer, Policy, Claim


# =====================================
# Check Existing Records
# =====================================

def customer_exists(db: Session, customer_id: str):
    return db.query(Customer).filter(
        Customer.customer_id == customer_id
    ).first()


def policy_exists(db: Session, policy_id: str):
    return db.query(Policy).filter(
        Policy.policy_id == policy_id
    ).first()


def claim_exists(db: Session, claim_id: str):
    return db.query(Claim).filter(
        Claim.claim_id == claim_id
    ).first()


# =====================================
# Customer CRUD
# =====================================

def create_customer(db: Session, data: dict):
    customer = Customer(**data)
    db.add(customer)
    return customer


def get_all_customers(db: Session, skip: int = 0, limit: int = 100):
    return db.query(Customer).offset(skip).limit(limit).all()


def get_customer_by_id(db: Session, customer_id: str):
    return db.query(Customer).filter(Customer.customer_id == customer_id).first()


def get_customer_by_city_state(db: Session, city: str = None, state: str = None):
    query = db.query(Customer)
    if city:
        query = query.filter(Customer.city == city)
    if state:
        query = query.filter(Customer.state == state)
    return query.all()


# =====================================
# Policy CRUD
# =====================================

def create_policy(db: Session, data: dict):
    policy = Policy(**data)
    db.add(policy)
    return policy


def get_policy_by_id(db: Session, policy_id: str):
    return db.query(Policy).filter(Policy.policy_id == policy_id).first()


def get_policies_by_customer(db: Session, customer_id: str):
    return db.query(Policy).filter(Policy.customer_id == customer_id).all()


# =====================================
# Claim CRUD
# =====================================

def create_claim(db: Session, data: dict):
    claim = Claim(**data)
    db.add(claim)
    return claim


def get_claim_by_id(db: Session, claim_id: str):
    return db.query(Claim).filter(Claim.claim_id == claim_id).first()


def get_claim_with_details(db: Session, claim_id: str):
    return db.query(Claim).join(Policy).join(Customer).filter(
        Claim.claim_id == claim_id
    ).first()


def get_all_claims(db: Session, skip: int = 0, limit: int = 100):
    return db.query(Claim).offset(skip).limit(limit).all()


def get_claims_with_filters(
    db: Session,
    city: str = None,
    state: str = None,
    cause: str = None,
    start_date: date = None,
    end_date: date = None,
    min_payout: float = None,
    max_payout: float = None,
    sort_by: str = "loss_date",
    sort_order: str = "desc"
):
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
    
    # Apply sorting - validate sort_by to prevent SQL injection
    valid_sort_fields = ['loss_date', 'claim_date', 'final_payout', 'loss_amount']
    if sort_by not in valid_sort_fields:
        sort_by = 'loss_date'
    
    if sort_order.lower() == "desc":
        query = query.order_by(getattr(Claim, sort_by).desc())
    else:
        query = query.order_by(getattr(Claim, sort_by).asc())
    
    return query.all()


def get_claim_count_by_customer(db: Session, customer_id: str):
    return db.query(Claim).join(Policy).filter(
        Policy.customer_id == customer_id
    ).count()


def update_claim(db: Session, claim_id: str, data: dict):
    claim = get_claim_by_id(db, claim_id)
    if claim:
        for key, value in data.items():
            setattr(claim, key, value)
        db.commit()
        db.refresh(claim)
    return claim


# =====================================
# Report Queries
# =====================================

def get_top_customers_by_payout(db: Session, limit: int = 10):
    """Get top customers by total payout using explicit outer joins"""
    result = db.query(
        Customer.customer_id,
        Customer.name,
        Customer.city,
        Customer.state,
        func.coalesce(func.sum(Claim.final_payout), 0).label('total_payout'),
        func.count(Claim.claim_id).label('claim_count')
    ).outerjoin(Policy, Policy.customer_id == Customer.customer_id)\
     .outerjoin(Claim, Claim.policy_id == Policy.policy_id)\
     .group_by(Customer.customer_id, Customer.name, Customer.city, Customer.state)\
     .order_by(func.coalesce(func.sum(Claim.final_payout), 0).desc())\
     .limit(limit)\
     .all()
    
    return result


def get_state_report(db: Session):
    return db.query(
        Policy.state,
        func.count(Claim.claim_id).label('total_claims'),
        func.avg(Claim.final_payout).label('avg_payout'),
        func.max(Claim.final_payout).label('max_payout'),
        func.sum(Claim.final_payout).label('total_payout')
    ).join(Claim).group_by(
        Policy.state
    ).order_by(
        func.sum(Claim.final_payout).desc()
    ).all()


def get_top_cities_by_payout(db: Session, limit: int = 10):
    """Raw SQL Query Example 1"""
    result = db.execute(
        text("""
            SELECT 
                c.city,
                COUNT(cl.claim_id) as total_claims,
                SUM(cl.final_payout) as total_payout,
                AVG(cl.final_payout) as avg_payout
            FROM customers c
            JOIN policies p ON c.customer_id = p.customer_id
            JOIN claims cl ON p.policy_id = cl.policy_id
            GROUP BY c.city
            ORDER BY total_payout DESC
            LIMIT :limit
        """),
        {"limit": limit}
    )
    return result.fetchall()


def get_claims_by_state_raw(db: Session):
    """Raw SQL Query Example 2"""
    result = db.execute(
        text("""
            SELECT 
                p.state,
                COUNT(cl.claim_id) as total_claims,
                SUM(cl.final_payout) as total_payout,
                AVG(cl.final_payout) as avg_payout,
                MAX(cl.final_payout) as max_payout,
                MIN(cl.final_payout) as min_payout
            FROM policies p
            JOIN claims cl ON p.policy_id = cl.policy_id
            GROUP BY p.state
            ORDER BY total_payout DESC
        """)
    )
    return result.fetchall()


def get_avg_payout_by_cause(db: Session):
    """Raw SQL Query Example 3"""
    result = db.execute(
        text("""
            SELECT 
                cause,
                COUNT(claim_id) as total_claims,
                AVG(loss_amount) as avg_loss_amount,
                AVG(final_payout) as avg_payout,
                SUM(final_payout) as total_payout
            FROM claims
            GROUP BY cause
            ORDER BY avg_payout DESC
        """)
    )
    return result.fetchall()


# =====================================
# Save & Rollback
# =====================================

def save(db: Session):
    db.commit()


def rollback(db: Session):
    db.rollback()
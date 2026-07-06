from sqlalchemy import Column, String, Integer, Float, Date, ForeignKey, Boolean
from sqlalchemy.orm import relationship

from app.database import Base


# ----------------------------
# Customer Table
# ----------------------------
class Customer(Base):
    __tablename__ = "customers"

    customer_id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    age = Column(Integer, nullable=False)
    city = Column(String, nullable=False)
    state = Column(String, nullable=False)

    # Relationship
    policies = relationship("Policy", back_populates="customer", cascade="all, delete-orphan")


# ----------------------------
# Policy Table
# ----------------------------
class Policy(Base):
    __tablename__ = "policies"

    policy_id = Column(String, primary_key=True, index=True)
    customer_id = Column(
        String,
        ForeignKey("customers.customer_id", ondelete="CASCADE"),
        nullable=False
    )
    policy_issue_date = Column(Date, nullable=False)
    coverage_limit = Column(Float, nullable=False)
    deductible = Column(Float, nullable=False)
    state = Column(String, nullable=False)

    # Relationships
    customer = relationship("Customer", back_populates="policies")
    claims = relationship("Claim", back_populates="policy", cascade="all, delete-orphan")


# ----------------------------
# Claim Table
# ----------------------------
class Claim(Base):
    __tablename__ = "claims"

    claim_id = Column(String, primary_key=True, index=True)
    policy_id = Column(
        String,
        ForeignKey("policies.policy_id", ondelete="CASCADE"),
        nullable=False
    )
    loss_date = Column(Date, nullable=False)
    claim_date = Column(Date, nullable=True)
    cause = Column(String, nullable=False)
    loss_amount = Column(Float, nullable=False)
    final_payout = Column(Float, default=0)
    fraud_flag = Column(Boolean, default=False)

    # Relationship
    policy = relationship("Policy", back_populates="claims")
# Insurance Claims Processing API

A production-quality REST API for processing insurance claim data built with **FastAPI**, **SQLAlchemy**, **SQLite**, and **Pandas**.

The application processes insurance data from CSV files, validates business rules, calculates claim payouts, detects potential fraud, and provides reporting APIs.

---

# Features

- Upload Customer, Policy and Claims CSV files
- CSV Validation and Data Cleaning using Pandas
- Duplicate Record Detection
- Customer, Policy and Claim Validation
- Business Rule Validation
- Insurance Claim Payout Calculation
- Fraud Detection
- Search Claims with Filters & Sorting
- Top Customers Report
- State-wise Claims Report
- Health Check API
- Interactive Swagger Documentation

---

# Technology Stack

- Python 3.11+
- FastAPI
- SQLAlchemy
- SQLite
- Pandas
- Pydantic

---

# Installation

## Clone Repository

```bash
git clone <repository-url>
cd insurance-api
```

## Create Virtual Environment

```bash
python -m venv venv
```

## Activate Virtual Environment

### Windows

```bash
venv\Scripts\activate
```

### Linux / macOS

```bash
source venv/bin/activate
```

## Install Dependencies

```bash
pip install -r requirements.txt
```

## Run the Application

```bash
uvicorn app.main:app --reload
```

---

# API Documentation

Swagger UI

```
http://127.0.0.1:8000/docs
```

ReDoc

```
http://127.0.0.1:8000/redoc
```

---

# Available APIs

## Health Check

```
GET /health
```

Returns application and database status.

---

## Upload CSV Files

```
POST /upload
```

Uploads:

- customer.csv
- policy.csv
- claims.csv

Performs:

- Validation
- Duplicate Detection
- Data Cleaning
- Database Insert

---

## Claim Details

```
GET /claims/{claim_id}
```

Returns:

- Claim Information
- Customer Details
- Policy Details
- Final Calculated Payout
- Fraud Status

---

## Search Claims

```
GET /claims
```

Supports filtering by:

- City
- State
- Cause
- Date Range
- Payout Range

Supports:

- Sorting
- Pagination

---

## Top Customers

```
GET /customers/top
```

Returns customers having the highest total payouts.

---

## State Report

```
GET /reports/state
```

Returns state-wise:

- Total Claims
- Average Payout
- Maximum Payout
- Total Payout

---

# Business Rules Implemented

- Loss amount cannot be negative.
- Loss date cannot be in the future.
- Claim date cannot be earlier than the policy issue date.
- Final payout cannot exceed policy coverage limit.
- Final payout cannot be negative.
- Customers younger than 18 receive only 50% payout.
- Flood claims in California incur an additional 10% deductible.
- Customers with more than five claims are flagged as potential fraud.
- Duplicate records are ignored during upload.
- Policies referencing non-existing customers are rejected.

---

# Assumptions

The original sample **claims.csv** did not contain a **claim_date** column.

Since one of the assignment requirements is:

> Claim date cannot be earlier than the policy issue date.

A **claim_date** column was added to the sample dataset solely to implement and demonstrate this business rule correctly.

---

# Project Structure

```
insurance-api/
│
├── app/
│   ├── routes/
│   ├── services/
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── crud.py
│   ├── config.py
│   ├── logger.py
│   └── main.py
│
├── requirements.txt
├── README.md
└── run.py
```

---

# Author

**Pawan Kumar**
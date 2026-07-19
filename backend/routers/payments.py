"""Payments router — dues, initiate payment, transaction history"""

from fastapi import APIRouter, HTTPException, Header
from typing import Optional
from uuid import uuid4

from models.schemas import PaymentInitiateRequest, PaymentInitiateResponse
from utils.mock_engine import get_dues
from utils.database import db_save_payment, db_get_payments
from utils.jwt_handler import verify_token

router = APIRouter()


def _auth(authorization: Optional[str]) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Unauthorised")
    chassis = verify_token(authorization.split(" ")[1])
    if not chassis:
        raise HTTPException(status_code=401, detail="Token expired")
    return chassis


@router.get("/dues")
async def list_dues(authorization: Optional[str] = Header(None)):
    chassis = _auth(authorization)
    return {"dues": get_dues(chassis)}


@router.get("/transactions")
async def list_transactions(
    limit: int = 20,
    authorization: Optional[str] = Header(None),
):
    chassis = _auth(authorization)
    return {"transactions": db_get_payments(chassis)[:limit]}


@router.post("/initiate", response_model=PaymentInitiateResponse)
async def initiate_payment(
    body: PaymentInitiateRequest,
    authorization: Optional[str] = Header(None),
):
    chassis = _auth(authorization)
    tx_id   = f"AEGIS-TXN-{str(uuid4())[:8].upper()}"

    db_save_payment({
        "id":             str(uuid4()),
        "chassis":        chassis,
        "due_id":         body.dueId,
        "description":    f"Payment via {body.paymentMethod.upper()}",
        "amount_rs":      body.amountRs,
        "payment_method": body.paymentMethod,
        "status":         "success",
        "transaction_id": tx_id,
    })

    return PaymentInitiateResponse(
        success=True,
        transactionId=tx_id,
        paymentUrl=f"https://checkout.razorpay.com/v1/checkout.js?txn={tx_id}",
        message=f"Payment of ₹{body.amountRs:,.0f} initiated and saved.",
    )


@router.get("/spending-summary")
async def spending_summary(authorization: Optional[str] = Header(None)):
    chassis     = _auth(authorization)
    txns        = db_get_payments(chassis)
    total_debit = sum(t["amount_rs"] for t in txns)
    by_category: dict[str, float] = {}
    for t in txns:
        by_category[t.get("description", "Other")] = \
            by_category.get(t.get("description", "Other"), 0) + t["amount_rs"]
    return {
        "totalSpent":  total_debit,
        "byCategory":  by_category,
    }
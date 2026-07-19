"""Dealer & Service Network router"""

from fastapi import APIRouter, Header, HTTPException
from typing import Optional
from uuid import uuid4

from models.schemas import BookingRequest, BookingResponse
from utils.mock_engine import get_dealers
from utils.database import db_save_booking, db_get_bookings, db_save_review, db_get_reviews
from utils.jwt_handler import verify_token

router = APIRouter()


def _auth(authorization: Optional[str]) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Unauthorised")
    chassis = verify_token(authorization.split(" ")[1])
    if not chassis:
        raise HTTPException(status_code=401, detail="Token expired")
    return chassis


@router.get("/nearby")
async def nearby_dealers(
    lat: float = 11.3410,
    lon: float = 77.7172,
    radius_km: float = 100,
    authorization: Optional[str] = Header(None),
):
    dealers = get_dealers(lat, lon, radius_km)
    return {"dealers": dealers, "total": len(dealers)}


@router.get("/my-bookings")
async def my_bookings(authorization: Optional[str] = Header(None)):
    chassis = _auth(authorization)
    return {"bookings": db_get_bookings(chassis)}


@router.post("/book", response_model=BookingResponse)
async def book_appointment(
    body: BookingRequest,
    authorization: Optional[str] = Header(None),
):
    chassis    = _auth(authorization)
    ref        = f"AGS-{str(uuid4())[:6].upper()}"
    booking_id = str(uuid4())

    db_save_booking({
        "id":                booking_id,
        "chassis":           chassis,
        "dealer_id":         body.dealerId,
        "dealer_name":       f"Dealer {body.dealerId}",
        "service_type":      body.serviceType,
        "preferred_date":    body.preferredDate,
        "preferred_time":    body.preferredTime,
        "notes":             body.notes,
        "booking_reference": ref,
    })

    return BookingResponse(
        success=True,
        bookingReference=ref,
        confirmationMessage=f"Appointment confirmed and saved! Ref: {ref}",
        dealerName=f"Dealer {body.dealerId}",
        appointmentDateTime=f"{body.preferredDate} at {body.preferredTime}",
    )


@router.post("/{dealer_id}/rate")
async def rate_dealer(
    dealer_id: str,
    rating: int,
    review: str = "",
    authorization: Optional[str] = Header(None),
):
    chassis = _auth(authorization)
    db_save_review({
        "id":          str(uuid4()),
        "chassis":     chassis,
        "dealer_id":   dealer_id,
        "rating":      rating,
        "review_text": review,
    })
    return {"success": True, "message": "Thank you! Your review has been saved."}


@router.get("/{dealer_id}/reviews")
async def dealer_reviews(dealer_id: str):
    reviews = db_get_reviews(dealer_id)
    avg = sum(r["rating"] for r in reviews) / len(reviews) if reviews else 0
    return {"reviews": reviews, "averageRating": round(avg, 1), "total": len(reviews)}
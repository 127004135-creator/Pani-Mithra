"""Bookings, double-booking prevention, payments, verified reviews, urgent work, and notifications."""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from .. import models, schemas
from ..database import get_db
from ..services.booking_service import (
    assign_booking_members,
    create_notification,
    lock_slots_for_booking,
    release_slots_for_booking,
)
from ..services.matching import haversine_km, mask_phone

router = APIRouter(prefix="/api", tags=["bookings"])


def _serialize_booking(b: models.Booking) -> dict:
    target_name = b.team.team_name if b.target_type == "team" and b.team else (b.worker.user.name if b.worker else "")
    target_user_id = b.team.leader_user_id if b.target_type == "team" and b.team else (b.worker.user_id if b.worker else None)
    target_phone = (
        b.team.leader.phone if b.target_type == "team" and b.team and b.team.leader
        else (b.worker.user.phone if b.worker and b.worker.user else "")
    )
    farmer_phone = b.farmer.user.phone if b.farmer and b.farmer.user else ""
    reveal_details = b.exact_location_shared or b.status in ("accepted", "advance_paid", "in_progress", "completed")

    return {
        "id": b.id,
        "farmer_id": b.farmer_id,
        "farmer_user_id": b.farmer.user_id if b.farmer else None,
        "farmer_name": b.farmer.user.name if b.farmer and b.farmer.user else "",
        "farmer_phone": farmer_phone if reveal_details else mask_phone(farmer_phone),
        "target_type": b.target_type,
        "team_id": b.team_id,
        "worker_id": b.worker_id,
        "target_name": target_name,
        "target_user_id": target_user_id,
        "target_phone": target_phone if reveal_details else mask_phone(target_phone),
        "skill": schemas.SkillOut.model_validate(b.skill).model_dump() if b.skill else None,
        "work_date": b.work_date,
        "work_time": b.work_time,
        "workers_required": b.workers_required,
        "village": b.village,
        "mandal": b.mandal,
        "district": b.district,
        "exact_location_shared": reveal_details,
        "exact_address": b.exact_address if reveal_details else "Shared after booking confirmation",
        "farm_lat": b.farm_lat if reveal_details else (round(b.farm_lat, 2) if b.farm_lat else None),
        "farm_lng": b.farm_lng if reveal_details else (round(b.farm_lng, 2) if b.farm_lng else None),
        "daily_wage_per_worker": b.daily_wage_per_worker,
        "total_estimated_wage": b.total_estimated_wage,
        "advance_percentage": b.advance_percentage,
        "advance_amount": b.advance_amount,
        "remaining_amount": b.remaining_amount,
        "is_urgent": b.is_urgent,
        "status": b.status,
        "cancellation_reason": b.cancellation_reason,
        "cancelled_by": b.cancelled_by,
        "notes": b.notes,
        "created_at": b.created_at.isoformat(),
        "members": [
            {
                "id": m.id,
                "member_name": m.member_name,
                "daily_wage": m.daily_wage,
                "attendance_status": m.attendance_status,
            }
            for m in b.members
        ],
        "payments": [
            {
                "id": p.id,
                "payment_type": p.payment_type,
                "amount": p.amount,
                "method": p.method,
                "upi_ref": p.upi_ref,
                "status": p.status,
                "notes": p.notes,
                "created_at": p.created_at.isoformat(),
            }
            for p in b.payments
        ],
        "review": (
            {
                "id": b.reviews[0].id,
                "punctuality": b.reviews[0].punctuality,
                "quality": b.reviews[0].quality,
                "behaviour": b.reviews[0].behaviour,
                "coordination": b.reviews[0].coordination,
                "overall": b.reviews[0].overall,
                "comment": b.reviews[0].comment,
                "is_verified_booking": b.reviews[0].is_verified_booking,
            }
            if b.reviews
            else None
        ),
    }


@router.get("/bookings")
def list_bookings(
    farmer_id: Optional[int] = None,
    team_id: Optional[int] = None,
    worker_id: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(models.Booking)
    if farmer_id is not None:
        query = query.filter(models.Booking.farmer_id == farmer_id)
    if team_id is not None:
        query = query.filter(models.Booking.team_id == team_id)
    if worker_id is not None:
        query = query.filter(models.Booking.worker_id == worker_id)
    if status:
        query = query.filter(models.Booking.status == status)
    bookings = query.order_by(models.Booking.work_date.desc(), models.Booking.id.desc()).all()
    return [_serialize_booking(b) for b in bookings]


@router.post("/bookings")
def create_booking(payload: schemas.BookingCreateIn, db: Session = Depends(get_db)):
    farmer = db.query(models.Farmer).filter(models.Farmer.id == payload.farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")

    if payload.target_type == "team":
        team = db.query(models.Team).filter(models.Team.id == payload.target_id).first()
        if not team:
            raise HTTPException(status_code=404, detail="Team not found")
        if payload.workers_required > team.team_size:
            raise HTTPException(
                status_code=400,
                detail=f"Requested {payload.workers_required} workers, but team capacity is {team.team_size}.",
            )
        wage = team.daily_wage_per_worker
        target_user_id = team.leader_user_id
        target_name = team.team_name
        team_id = team.id
        worker_id = None
    else:
        worker = db.query(models.Worker).filter(models.Worker.id == payload.target_id).first()
        if not worker:
            raise HTTPException(status_code=404, detail="Worker not found")
        if payload.workers_required != 1:
            raise HTTPException(status_code=400, detail="Individual worker booking must be for 1 worker.")
        wage = worker.expected_daily_wage
        target_user_id = worker.user_id
        target_name = worker.user.name
        team_id = None
        worker_id = worker.id

    # Pre-check availability before submitting request so conflicts are caught early
    avail = (
        db.query(models.Availability)
        .filter(
            models.Availability.owner_type == payload.target_type,
            models.Availability.date == payload.work_date,
            models.Availability.team_id == team_id if team_id else models.Availability.worker_id == worker_id,
        )
        .first()
    )
    if avail and (avail.status == "unavailable" or avail.available_slots < payload.workers_required):
        raise HTTPException(
            status_code=409,
            detail=f"Only {avail.available_slots} worker slot(s) available on {payload.work_date}.",
        )

    total = wage * payload.workers_required
    advance = round(total * 0.20)
    remaining = total - advance

    booking = models.Booking(
        farmer_id=farmer.id,
        target_type=payload.target_type,
        team_id=team_id,
        worker_id=worker_id,
        skill_id=payload.skill_id,
        work_date=payload.work_date,
        work_time=payload.work_time,
        workers_required=payload.workers_required,
        village=payload.village or farmer.user.village,
        mandal=payload.mandal or farmer.user.mandal,
        district=payload.district or farmer.user.district,
        farm_lat=payload.farm_lat if payload.farm_lat is not None else farmer.user.lat,
        farm_lng=payload.farm_lng if payload.farm_lng is not None else farmer.user.lng,
        exact_address=payload.exact_address or f"Near {farmer.user.village} Main Road",
        daily_wage_per_worker=wage,
        total_estimated_wage=total,
        advance_percentage=20,
        advance_amount=advance,
        remaining_amount=remaining,
        is_urgent=payload.is_urgent,
        status="pending",
        notes=payload.notes,
    )
    db.add(booking)
    db.flush()

    create_notification(
        db,
        user_id=target_user_id,
        notif_type="booking_request",
        title_en="New Booking Request",
        title_te="కొత్త పని బుకింగ్ అభ్యర్థన",
        message_en=f"{farmer.user.name} requested {payload.workers_required} worker(s) on {payload.work_date} in {booking.village}.",
        message_te=f"{farmer.user.name} గారు {booking.village}లో {payload.work_date}న {payload.workers_required} మంది కూలీలను అభ్యర్థించారు.",
        related_booking_id=booking.id,
    )
    db.commit()
    db.refresh(booking)
    return _serialize_booking(booking)


@router.post("/bookings/{booking_id}/accept")
def accept_booking(booking_id: int, payload: schemas.BookingActionIn, db: Session = Depends(get_db)):
    booking = db.query(models.Booking).filter(models.Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking.status != "pending":
        raise HTTPException(status_code=400, detail=f"Cannot accept booking in status '{booking.status}'")

    lock_slots_for_booking(db, booking)
    booking.status = "accepted"
    booking.exact_location_shared = payload.consent_exact_location
    assign_booking_members(db, booking)

    create_notification(
        db,
        user_id=booking.farmer.user_id,
        notif_type="booking_accepted",
        title_en="Booking Accepted",
        title_te="బుకింగ్ ఆమోదించబడింది",
        message_en=f"Your booking for {booking.work_date} is confirmed! Pay 20% advance (₹{booking.advance_amount}) via UPI.",
        message_te=f"{booking.work_date} తేదీ బుకింగ్ ఖరారైంది! ₹{booking.advance_amount} అడ్వాన్స్ UPI ద్వారా చెల్లించండి.",
        related_booking_id=booking.id,
    )
    db.commit()
    db.refresh(booking)
    return _serialize_booking(booking)


@router.post("/bookings/{booking_id}/reject")
def reject_booking(booking_id: int, payload: schemas.BookingActionIn, db: Session = Depends(get_db)):
    booking = db.query(models.Booking).filter(models.Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking.status != "pending":
        raise HTTPException(status_code=400, detail="Only pending bookings can be rejected")

    booking.status = "rejected"
    booking.cancellation_reason = payload.reason or "Not available for this request"
    create_notification(
        db,
        user_id=booking.farmer.user_id,
        notif_type="booking_rejected",
        title_en="Booking Declined",
        title_te="బుకింగ్ తిరస్కరించబడింది",
        message_en=f"Your booking request for {booking.work_date} was declined. Please choose another available team or worker.",
        message_te=f"{booking.work_date} బుకింగ్ అభ్యర్థన తిరస్కరించబడింది. దయచేసి మరో అందుబాటులో ఉన్న బృందాన్ని ఎంచుకోండి.",
        related_booking_id=booking.id,
    )
    db.commit()
    db.refresh(booking)
    return _serialize_booking(booking)


@router.post("/bookings/{booking_id}/cancel")
def cancel_booking(booking_id: int, payload: schemas.BookingActionIn, db: Session = Depends(get_db)):
    booking = db.query(models.Booking).filter(models.Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking.status in ("completed", "cancelled", "rejected"):
        raise HTTPException(status_code=400, detail=f"Cannot cancel booking in status '{booking.status}'")

    was_locked = booking.status in ("accepted", "advance_paid", "in_progress")
    if was_locked:
        release_slots_for_booking(db, booking)

    # Check if advance payment was already made -> create refund record per cancellation policy
    advance_paid = sum(
        p.amount for p in booking.payments if p.payment_type == "advance" and p.status == "confirmed"
    )
    if advance_paid > 0:
        db.add(
            models.Payment(
                booking_id=booking.id,
                payer_user_id=booking.team.leader_user_id if booking.team else booking.worker.user_id,
                payee_user_id=booking.farmer.user_id,
                payment_type="refund",
                amount=advance_paid,
                method="upi",
                upi_ref=f"REFUND-{booking.id}",
                status="refunded",
                notes="Automatic advance refund on booking cancellation",
            )
        )

    actor = db.query(models.User).filter(models.User.id == payload.actor_user_id).first()
    booking.status = "cancelled"
    booking.cancelled_by = actor.role if actor else "user"
    booking.cancellation_reason = payload.reason or "Cancelled by user"

    notify_user_id = (
        (booking.team.leader_user_id if booking.team else booking.worker.user_id)
        if actor and actor.id == booking.farmer.user_id
        else booking.farmer.user_id
    )
    create_notification(
        db,
        user_id=notify_user_id,
        notif_type="booking_cancelled",
        title_en="Booking Cancelled",
        title_te="బుకింగ్ రద్దు చేయబడింది",
        message_en=f"Booking #{booking.id} for {booking.work_date} was cancelled. Calendar slots are released.",
        message_te=f"{booking.work_date} నాటి బుకింగ్ #{booking.id} రద్దు చేయబడింది.",
        related_booking_id=booking.id,
    )
    db.commit()
    db.refresh(booking)
    return _serialize_booking(booking)


@router.post("/bookings/{booking_id}/payments")
def record_payment(booking_id: int, payload: schemas.PaymentCreateIn, db: Session = Depends(get_db)):
    booking = db.query(models.Booking).filter(models.Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking.status in ("pending", "rejected", "cancelled"):
        raise HTTPException(status_code=400, detail="Booking must be accepted before payment")

    payee_user_id = booking.team.leader_user_id if booking.team else booking.worker.user_id
    if payload.payment_type == "advance":
        already = any(p.payment_type == "advance" and p.status == "confirmed" for p in booking.payments)
        if already:
            raise HTTPException(status_code=400, detail="Advance payment already recorded")
        amount = booking.advance_amount
        if booking.status == "accepted":
            booking.status = "advance_paid"
    else:
        paid_so_far = sum(
            p.amount for p in booking.payments if p.payment_type in ("advance", "final") and p.status == "confirmed"
        )
        amount = max(0, booking.total_estimated_wage - paid_so_far)
        if amount == 0:
            raise HTTPException(status_code=400, detail="Full wage is already settled")

    payment = models.Payment(
        booking_id=booking.id,
        payer_user_id=payload.payer_user_id,
        payee_user_id=payee_user_id,
        payment_type=payload.payment_type,
        amount=amount,
        method=payload.method,
        upi_ref=payload.upi_ref or f"UPI-PM-{booking.id}-{payload.payment_type.upper()}",
        status="confirmed",
        notes=payload.notes or f"{payload.payment_type.title()} payment via {payload.method.upper()}",
    )
    db.add(payment)

    create_notification(
        db,
        user_id=payee_user_id,
        notif_type="payment_received",
        title_en=f"₹{amount} Payment Received",
        title_te=f"₹{amount} చెల్లింపు అందింది",
        message_en=f"{payload.payment_type.title()} payment of ₹{amount} ({payload.method.upper()}) confirmed for {booking.work_date}.",
        message_te=f"{booking.work_date} పనికి ₹{amount} ({payload.method.upper()}) చెల్లింపు ఖరారైంది.",
        related_booking_id=booking.id,
    )
    db.commit()
    db.refresh(booking)
    return _serialize_booking(booking)


@router.post("/bookings/{booking_id}/complete")
def complete_booking(booking_id: int, payload: schemas.BookingActionIn, db: Session = Depends(get_db)):
    booking = db.query(models.Booking).filter(models.Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking.status not in ("accepted", "advance_paid", "in_progress"):
        raise HTTPException(status_code=400, detail="Booking cannot be completed from current status")

    booking.status = "completed"
    if booking.worker:
        booking.worker.total_days_employed += 1

    create_notification(
        db,
        user_id=booking.farmer.user_id,
        notif_type="work_completed",
        title_en="Work Completed — Please Rate",
        title_te="పని పూర్తయింది — రేటింగ్ ఇవ్వండి",
        message_en=f"Work for booking #{booking.id} is marked completed. Settle remaining ₹{booking.remaining_amount} and submit a verified review.",
        message_te=f"బుకింగ్ #{booking.id} పని పూర్తయింది. మిగిలిన ₹{booking.remaining_amount} చెల్లించి రేటింగ్ ఇవ్వండి.",
        related_booking_id=booking.id,
    )
    db.commit()
    db.refresh(booking)
    return _serialize_booking(booking)


@router.post("/bookings/{booking_id}/review")
def submit_verified_review(booking_id: int, payload: schemas.ReviewCreateIn, db: Session = Depends(get_db)):
    """Only the farmer of a completed booking can submit a verified review (Module 6)."""
    booking = db.query(models.Booking).filter(models.Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking.status != "completed":
        raise HTTPException(status_code=400, detail="Reviews are allowed only after a completed verified booking")
    if booking.farmer.user_id != payload.reviewer_user_id:
        raise HTTPException(status_code=403, detail="Only the booking farmer can submit a review")
    if booking.reviews:
        raise HTTPException(status_code=409, detail="This booking has already been reviewed")

    overall = round((payload.punctuality + payload.quality + payload.behaviour + payload.coordination) / 4.0, 1)
    review = models.Review(
        booking_id=booking.id,
        reviewer_user_id=payload.reviewer_user_id,
        target_type=booking.target_type,
        team_id=booking.team_id,
        worker_id=booking.worker_id,
        punctuality=payload.punctuality,
        quality=payload.quality,
        behaviour=payload.behaviour,
        coordination=payload.coordination,
        overall=overall,
        comment=payload.comment,
        is_verified_booking=True,
    )
    db.add(review)
    db.flush()

    if booking.target_type == "team" and booking.team:
        all_reviews = db.query(models.Review).filter(models.Review.team_id == booking.team_id).all()
        booking.team.total_reviews = len(all_reviews)
        booking.team.avg_rating = round(sum(r.overall for r in all_reviews) / len(all_reviews), 2)
    elif booking.target_type == "worker" and booking.worker:
        all_reviews = db.query(models.Review).filter(models.Review.worker_id == booking.worker_id).all()
        booking.worker.total_reviews = len(all_reviews)
        booking.worker.avg_rating = round(sum(r.overall for r in all_reviews) / len(all_reviews), 2)

    db.commit()
    db.refresh(booking)
    return _serialize_booking(booking)


@router.get("/urgent-requests")
def list_urgent_requests(
    lat: Optional[float] = None,
    lng: Optional[float] = None,
    status: str = Query("open"),
    db: Session = Depends(get_db),
):
    reqs = (
        db.query(models.UrgentRequest)
        .filter(models.UrgentRequest.status == status)
        .order_by(models.UrgentRequest.id.desc())
        .all()
    )
    items = []
    for r in reqs:
        dist = haversine_km(lat, lng, r.lat, r.lng)
        items.append(
            {
                "id": r.id,
                "farmer_id": r.farmer_id,
                "farmer_name": r.farmer.user.name if r.farmer and r.farmer.user else "",
                "skill": schemas.SkillOut.model_validate(r.skill).model_dump() if r.skill else None,
                "workers_required": r.workers_required,
                "work_date": r.work_date,
                "work_time": r.work_time,
                "radius_km": r.radius_km,
                "wage_per_worker": r.wage_per_worker,
                "village": r.village,
                "mandal": r.mandal,
                "district": r.district,
                "distance_km": dist,
                "notes": r.notes,
                "status": r.status,
                "claimed_by_booking_id": r.claimed_by_booking_id,
                "created_at": r.created_at.isoformat(),
            }
        )
    return items


@router.post("/urgent-requests")
def create_urgent_request(payload: schemas.UrgentRequestCreateIn, db: Session = Depends(get_db)):
    """Broadcast urgent work alert to nearby matching workers and teams (Section 5B)."""
    farmer = db.query(models.Farmer).filter(models.Farmer.id == payload.farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")

    urgent = models.UrgentRequest(
        farmer_id=farmer.id,
        skill_id=payload.skill_id,
        workers_required=payload.workers_required,
        work_date=payload.work_date,
        work_time=payload.work_time,
        radius_km=payload.radius_km,
        wage_per_worker=payload.wage_per_worker,
        village=payload.village or farmer.user.village,
        mandal=payload.mandal or farmer.user.mandal,
        district=payload.district or farmer.user.district,
        lat=payload.lat if payload.lat is not None else farmer.user.lat,
        lng=payload.lng if payload.lng is not None else farmer.user.lng,
        notes=payload.notes,
        status="open",
    )
    db.add(urgent)
    db.flush()

    notified_users = set()
    for team in db.query(models.Team).all():
        dist = haversine_km(urgent.lat, urgent.lng, team.lat, team.lng)
        if dist is None or dist <= urgent.radius_km:
            notified_users.add(team.leader_user_id)
    if payload.workers_required == 1:
        for w in db.query(models.Worker).all():
            dist = haversine_km(urgent.lat, urgent.lng, w.user.lat, w.user.lng)
            if dist is None or dist <= urgent.radius_km:
                notified_users.add(w.user_id)

    for uid in notified_users:
        create_notification(
            db,
            user_id=uid,
            notif_type="urgent_work",
            title_en=f"Urgent Work within {urgent.radius_km} km",
            title_te=f"{urgent.radius_km} కి.మీ లోపు తక్షణ పని అవకాశం",
            message_en=f"Need {urgent.workers_required} worker(s) on {urgent.work_date} at {urgent.work_time} in {urgent.village} (₹{urgent.wage_per_worker}/day).",
            message_te=f"{urgent.village}లో {urgent.work_date} {urgent.work_time}కి {urgent.workers_required} మంది కూలీలు కావాలి (రోజుకు ₹{urgent.wage_per_worker}).",
        )

    db.commit()
    db.refresh(urgent)
    return {"id": urgent.id, "notified_count": len(notified_users), "status": urgent.status}


@router.post("/urgent-requests/{urgent_id}/claim")
def claim_urgent_request(urgent_id: int, payload: schemas.UrgentClaimIn, db: Session = Depends(get_db)):
    urgent = db.query(models.UrgentRequest).filter(models.UrgentRequest.id == urgent_id).first()
    if not urgent:
        raise HTTPException(status_code=404, detail="Urgent request not found")
    if urgent.status != "open":
        raise HTTPException(status_code=409, detail="Urgent request already claimed or closed")

    if payload.target_type == "worker" and urgent.workers_required > 1:
        raise HTTPException(status_code=400, detail="Individual worker can only claim 1-worker urgent requests")

    total = urgent.wage_per_worker * urgent.workers_required
    advance = round(total * 0.20)
    booking = models.Booking(
        farmer_id=urgent.farmer_id,
        target_type=payload.target_type,
        team_id=payload.target_id if payload.target_type == "team" else None,
        worker_id=payload.target_id if payload.target_type == "worker" else None,
        skill_id=urgent.skill_id,
        work_date=urgent.work_date,
        work_time=urgent.work_time,
        workers_required=urgent.workers_required,
        village=urgent.village,
        mandal=urgent.mandal,
        district=urgent.district,
        farm_lat=urgent.lat,
        farm_lng=urgent.lng,
        exact_location_shared=True,
        exact_address=f"{urgent.village} (Urgent Response)",
        daily_wage_per_worker=urgent.wage_per_worker,
        total_estimated_wage=total,
        advance_percentage=20,
        advance_amount=advance,
        remaining_amount=total - advance,
        is_urgent=True,
        status="pending",
        notes=f"Urgent Claim: {urgent.notes}",
    )
    db.add(booking)
    db.flush()

    lock_slots_for_booking(db, booking)
    booking.status = "accepted"
    assign_booking_members(db, booking)

    urgent.status = "claimed"
    urgent.claimed_by_booking_id = booking.id

    create_notification(
        db,
        user_id=urgent.farmer.user_id,
        notif_type="urgent_claimed",
        title_en="Urgent Work Accepted!",
        title_te="తక్షణ పని అభ్యర్థన ఆమోదించబడింది!",
        message_en=f"Your urgent requirement for {urgent.workers_required} worker(s) on {urgent.work_date} has been accepted!",
        message_te=f"{urgent.work_date} నాటి మీ తక్షణ పని అభ్యర్థనను బృందం అంగీకరించింది!",
        related_booking_id=booking.id,
    )
    db.commit()
    return _serialize_booking(booking)


@router.get("/notifications/{user_id}", response_model=list[schemas.NotificationOut])
def get_notifications(user_id: int, db: Session = Depends(get_db)):
    return (
        db.query(models.Notification)
        .filter(models.Notification.user_id == user_id)
        .order_by(models.Notification.id.desc())
        .limit(40)
        .all()
    )


@router.post("/notifications/{notif_id}/read")
def mark_notification_read(notif_id: int, db: Session = Depends(get_db)):
    notif = db.query(models.Notification).filter(models.Notification.id == notif_id).first()
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")
    notif.is_read = True
    db.commit()
    return {"status": "ok"}


@router.post("/notifications/user/{user_id}/read-all")
def mark_all_notifications_read(user_id: int, db: Session = Depends(get_db)):
    db.query(models.Notification).filter(
        models.Notification.user_id == user_id, models.Notification.is_read.is_(False)
    ).update({"is_read": True})
    db.commit()
    return {"status": "ok"}


@router.get("/welfare/summary/{user_id}")
def welfare_summary(user_id: int, db: Session = Depends(get_db)):
    """Earnings dashboard, work history, and employment days for worker welfare (Section 5E)."""
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    payments = (
        db.query(models.Payment)
        .filter(models.Payment.payee_user_id == user_id, models.Payment.status == "confirmed")
        .order_by(models.Payment.created_at.desc())
        .all()
    )
    total_earned = sum(p.amount for p in payments)

    completed_bookings = 0
    total_worker_days = 0
    if user.worker_profile:
        bks = db.query(models.Booking).filter(
            models.Booking.worker_id == user.worker_profile.id,
            models.Booking.status == "completed",
        ).all()
        completed_bookings = len(bks)
        total_worker_days = max(user.worker_profile.total_days_employed, completed_bookings)
    elif user.led_teams:
        team_ids = [t.id for t in user.led_teams]
        bks = db.query(models.Booking).filter(
            models.Booking.team_id.in_(team_ids),
            models.Booking.status == "completed",
        ).all()
        completed_bookings = len(bks)
        total_worker_days = sum(b.workers_required for b in bks)

    return {
        "user_id": user_id,
        "total_earned": total_earned,
        "completed_bookings": completed_bookings,
        "total_worker_days": total_worker_days,
        "payment_history": [
            {
                "id": p.id,
                "booking_id": p.booking_id,
                "payment_type": p.payment_type,
                "amount": p.amount,
                "method": p.method,
                "upi_ref": p.upi_ref,
                "created_at": p.created_at.isoformat(),
            }
            for p in payments
        ],
    }

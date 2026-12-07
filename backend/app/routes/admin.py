"""Admin dashboard, verification, village analytics, and complaints routes (Module 8)."""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session
from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/api", tags=["admin"])


@router.post("/complaints")
def create_complaint(payload: schemas.ComplaintCreateIn, db: Session = Depends(get_db)):
    reporter = db.query(models.User).filter(models.User.id == payload.reporter_user_id).first()
    if not reporter:
        raise HTTPException(status_code=404, detail="Reporter not found")
    complaint = models.Complaint(
        reporter_user_id=payload.reporter_user_id,
        against_user_id=payload.against_user_id,
        booking_id=payload.booking_id,
        category=payload.category,
        description=payload.description,
        status="open",
    )
    db.add(complaint)
    db.commit()
    db.refresh(complaint)
    return {
        "id": complaint.id,
        "status": complaint.status,
        "category": complaint.category,
        "created_at": complaint.created_at.isoformat(),
    }


@router.get("/admin/overview")
def admin_overview(db: Session = Depends(get_db)):
    """Aggregate platform KPIs and village-wise pilot statistics (Section 11 & Module 8)."""
    total_users = db.query(models.User).count()
    farmers_count = db.query(models.Farmer).count()
    teams_count = db.query(models.Team).count()
    workers_count = db.query(models.Worker).count()
    total_bookings = db.query(models.Booking).count()
    completed_bookings = db.query(models.Booking).filter(models.Booking.status == "completed").count()
    active_bookings = db.query(models.Booking).filter(
        models.Booking.status.in_(["pending", "accepted", "advance_paid", "in_progress"])
    ).count()

    total_worker_days = (
        db.query(func.coalesce(func.sum(models.Booking.workers_required), 0))
        .filter(models.Booking.status.in_(["accepted", "advance_paid", "in_progress", "completed"]))
        .scalar()
        or 0
    )
    total_wages_facilitated = (
        db.query(func.coalesce(func.sum(models.Payment.amount), 0))
        .filter(models.Payment.status == "confirmed", models.Payment.payment_type.in_(["advance", "final"]))
        .scalar()
        or 0
    )
    open_complaints = db.query(models.Complaint).filter(models.Complaint.status.in_(["open", "investigating"])).count()

    # Village-wise statistics
    users = db.query(models.User).all()
    bookings = db.query(models.Booking).all()
    village_map: dict[str, dict] = {}
    for u in users:
        v = u.village or "Unknown"
        if v not in village_map:
            village_map[v] = {
                "village": v,
                "farmers": 0,
                "workers": 0,
                "team_leaders": 0,
                "bookings": 0,
                "jobs_created": 0,
            }
        if u.role == "farmer":
            village_map[v]["farmers"] += 1
        elif u.role == "worker":
            village_map[v]["workers"] += 1
        elif u.role == "team_leader":
            village_map[v]["team_leaders"] += 1

    for b in bookings:
        v = b.village or "Unknown"
        if v not in village_map:
            village_map[v] = {
                "village": v,
                "farmers": 0,
                "workers": 0,
                "team_leaders": 0,
                "bookings": 0,
                "jobs_created": 0,
            }
        village_map[v]["bookings"] += 1
        if b.status in ("accepted", "advance_paid", "in_progress", "completed"):
            village_map[v]["jobs_created"] += b.workers_required

    return {
        "kpis": {
            "total_users": total_users,
            "farmers": farmers_count,
            "teams": teams_count,
            "independent_workers": workers_count,
            "total_bookings": total_bookings,
            "completed_bookings": completed_bookings,
            "active_bookings": active_bookings,
            "employment_opportunities_created": int(total_worker_days),
            "total_wages_facilitated": int(total_wages_facilitated),
            "open_complaints": open_complaints,
        },
        "village_stats": list(village_map.values()),
    }


@router.get("/admin/users")
def admin_list_users(db: Session = Depends(get_db)):
    users = db.query(models.User).order_by(models.User.id.asc()).all()
    return [
        {
            "id": u.id,
            "name": u.name,
            "phone": u.phone,
            "role": u.role,
            "village": u.village,
            "mandal": u.mandal,
            "district": u.district,
            "is_verified": u.is_verified,
            "is_active": u.is_active,
            "created_at": u.created_at.isoformat(),
        }
        for u in users
    ]


@router.post("/admin/users/{user_id}/verify")
def admin_verify_user(user_id: int, verified: bool = True, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_verified = verified
    for team in user.led_teams:
        team.is_verified = verified
    db.commit()
    return {"id": user.id, "is_verified": user.is_verified}


@router.post("/admin/users/{user_id}/active")
def admin_toggle_active(user_id: int, active: bool = True, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = active
    db.commit()
    return {"id": user.id, "is_active": user.is_active}


@router.get("/admin/complaints")
def admin_list_complaints(db: Session = Depends(get_db)):
    complaints = db.query(models.Complaint).order_by(models.Complaint.id.desc()).all()
    return [
        {
            "id": c.id,
            "reporter_name": c.reporter.name if c.reporter else "",
            "reporter_role": c.reporter.role if c.reporter else "",
            "against_name": c.against_user.name if c.against_user else "Platform / General",
            "booking_id": c.booking_id,
            "category": c.category,
            "description": c.description,
            "status": c.status,
            "admin_notes": c.admin_notes,
            "created_at": c.created_at.isoformat(),
        }
        for c in complaints
    ]


@router.patch("/admin/complaints/{complaint_id}")
def admin_update_complaint(complaint_id: int, payload: schemas.ComplaintUpdateIn, db: Session = Depends(get_db)):
    c = db.query(models.Complaint).filter(models.Complaint.id == complaint_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Complaint not found")
    c.status = payload.status
    c.admin_notes = payload.admin_notes
    if payload.status in ("resolved", "dismissed"):
        c.resolved_at = datetime.now(timezone.utc)
    db.commit()
    return {"id": c.id, "status": c.status, "admin_notes": c.admin_notes}

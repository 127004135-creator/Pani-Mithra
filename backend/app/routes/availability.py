"""Calendar availability management routes (Module 3 & Section 5A partial teams)."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/api/availability", tags=["availability"])


@router.get("/{owner_type}/{owner_id}", response_model=List[schemas.AvailabilityOut])
def get_availability(owner_type: str, owner_id: int, db: Session = Depends(get_db)):
    if owner_type not in ("worker", "team"):
        raise HTTPException(status_code=400, detail="owner_type must be worker or team")
    query = db.query(models.Availability).filter(models.Availability.owner_type == owner_type)
    if owner_type == "team":
        query = query.filter(models.Availability.team_id == owner_id)
    else:
        query = query.filter(models.Availability.worker_id == owner_id)
    return query.order_by(models.Availability.date.asc()).all()


@router.put("", response_model=schemas.AvailabilityOut)
def upsert_availability(payload: schemas.AvailabilityUpsertIn, db: Session = Depends(get_db)):
    """Set full, partial (e.g. 8 of 15 members), or unavailable slots for a date."""
    if payload.owner_type == "team":
        owner = db.query(models.Team).filter(models.Team.id == payload.owner_id).first()
        if not owner:
            raise HTTPException(status_code=404, detail="Team not found")
        default_total = payload.total_slots or owner.team_size
        avail = (
            db.query(models.Availability)
            .filter(
                models.Availability.owner_type == "team",
                models.Availability.team_id == payload.owner_id,
                models.Availability.date == payload.date,
            )
            .first()
        )
    else:
        owner = db.query(models.Worker).filter(models.Worker.id == payload.owner_id).first()
        if not owner:
            raise HTTPException(status_code=404, detail="Worker not found")
        default_total = 1
        avail = (
            db.query(models.Availability)
            .filter(
                models.Availability.owner_type == "worker",
                models.Availability.worker_id == payload.owner_id,
                models.Availability.date == payload.date,
            )
            .first()
        )

    if avail:
        if payload.status == "unavailable" and avail.booked_slots > 0:
            raise HTTPException(
                status_code=409,
                detail=f"Cannot mark unavailable: {avail.booked_slots} slot(s) already confirmed on {payload.date}.",
            )
        avail.total_slots = max(default_total, avail.booked_slots + payload.available_slots)
        avail.available_slots = 0 if payload.status == "unavailable" else payload.available_slots
        if avail.booked_slots > 0 and avail.available_slots > 0:
            avail.status = "partially_available"
        elif avail.booked_slots > 0 and avail.available_slots == 0:
            avail.status = "booked"
        else:
            avail.status = payload.status
        avail.notes = payload.notes
    else:
        available_slots = 0 if payload.status == "unavailable" else min(payload.available_slots, default_total)
        status = payload.status
        if available_slots > 0 and available_slots < default_total and payload.owner_type == "team":
            status = "partially_available"
        avail = models.Availability(
            owner_type=payload.owner_type,
            team_id=payload.owner_id if payload.owner_type == "team" else None,
            worker_id=payload.owner_id if payload.owner_type == "worker" else None,
            date=payload.date,
            status=status,
            total_slots=default_total,
            available_slots=available_slots,
            booked_slots=0,
            notes=payload.notes,
        )
        db.add(avail)

    db.commit()
    db.refresh(avail)
    return avail

"""Booking lifecycle, atomic calendar slot locking, payments, and notifications."""

from fastapi import HTTPException
from sqlalchemy.orm import Session
from .. import models


def create_notification(
    db: Session,
    *,
    user_id: int,
    notif_type: str,
    title_en: str,
    title_te: str,
    message_en: str,
    message_te: str,
    related_booking_id: int | None = None,
    channel: str = "in_app",
) -> models.Notification:
    notif = models.Notification(
        user_id=user_id,
        type=notif_type,
        title_en=title_en,
        title_te=title_te,
        message_en=message_en,
        message_te=message_te,
        related_booking_id=related_booking_id,
        channel=channel,
    )
    db.add(notif)
    return notif


def get_or_init_availability(
    db: Session,
    *,
    owner_type: str,
    owner_id: int,
    date: str,
) -> models.Availability:
    """Fetch an availability row for a date or create a default open row."""
    query = db.query(models.Availability).filter(
        models.Availability.owner_type == owner_type,
        models.Availability.date == date,
    )
    if owner_type == "team":
        avail = query.filter(models.Availability.team_id == owner_id).first()
        if avail:
            return avail
        team = db.query(models.Team).filter(models.Team.id == owner_id).first()
        if not team:
            raise HTTPException(status_code=404, detail="Team not found")
        avail = models.Availability(
            owner_type="team",
            team_id=team.id,
            date=date,
            status="available",
            total_slots=team.team_size,
            available_slots=team.team_size,
            booked_slots=0,
        )
        db.add(avail)
        db.flush()
        return avail

    avail = query.filter(models.Availability.worker_id == owner_id).first()
    if avail:
        return avail
    worker = db.query(models.Worker).filter(models.Worker.id == owner_id).first()
    if not worker:
        raise HTTPException(status_code=404, detail="Worker not found")
    avail = models.Availability(
        owner_type="worker",
        worker_id=worker.id,
        date=date,
        status="available",
        total_slots=1,
        available_slots=1,
        booked_slots=0,
    )
    db.add(avail)
    db.flush()
    return avail


def _derive_status(available_slots: int, booked_slots: int) -> str:
    if available_slots <= 0 and booked_slots > 0:
        return "booked"
    if available_slots <= 0 and booked_slots == 0:
        return "unavailable"
    if booked_slots > 0 and available_slots > 0:
        return "partially_available"
    return "available"


def lock_slots_for_booking(db: Session, booking: models.Booking) -> models.Availability:
    """Lock availability slots atomically when a booking is accepted to prevent double-booking."""
    owner_id = booking.team_id if booking.target_type == "team" else booking.worker_id
    if owner_id is None:
        raise HTTPException(status_code=400, detail="Invalid booking target")

    avail = get_or_init_availability(
        db,
        owner_type=booking.target_type,
        owner_id=owner_id,
        date=booking.work_date,
    )

    if avail.status == "unavailable" or avail.available_slots < booking.workers_required:
        raise HTTPException(
            status_code=409,
            detail=(
                f"Double-booking prevented: only {avail.available_slots} slot(s) available "
                f"on {booking.work_date}, but {booking.workers_required} requested."
            ),
        )

    avail.available_slots -= booking.workers_required
    avail.booked_slots += booking.workers_required
    avail.status = _derive_status(avail.available_slots, avail.booked_slots)
    db.flush()
    return avail


def release_slots_for_booking(db: Session, booking: models.Booking) -> None:
    """Restore locked calendar slots when an accepted/paid booking is cancelled."""
    owner_id = booking.team_id if booking.target_type == "team" else booking.worker_id
    if owner_id is None:
        return

    query = db.query(models.Availability).filter(
        models.Availability.owner_type == booking.target_type,
        models.Availability.date == booking.work_date,
    )
    if booking.target_type == "team":
        avail = query.filter(models.Availability.team_id == owner_id).first()
    else:
        avail = query.filter(models.Availability.worker_id == owner_id).first()

    if not avail:
        return

    release_count = min(booking.workers_required, avail.booked_slots)
    avail.booked_slots = max(0, avail.booked_slots - release_count)
    avail.available_slots = min(avail.total_slots, avail.available_slots + release_count)
    avail.status = _derive_status(avail.available_slots, avail.booked_slots)
    db.flush()


def assign_booking_members(db: Session, booking: models.Booking) -> None:
    """Populate BookingMember rows once a booking is accepted."""
    if booking.members:
        return

    if booking.target_type == "worker" and booking.worker:
        db.add(
            models.BookingMember(
                booking_id=booking.id,
                worker_id=booking.worker.id,
                member_name=booking.worker.user.name,
                daily_wage=booking.daily_wage_per_worker,
                attendance_status="assigned",
            )
        )
    elif booking.target_type == "team" and booking.team:
        active_members = [m for m in booking.team.members if m.is_active][: booking.workers_required]
        for m in active_members:
            db.add(
                models.BookingMember(
                    booking_id=booking.id,
                    worker_id=m.worker_id,
                    team_member_id=m.id,
                    member_name=m.member_name,
                    daily_wage=booking.daily_wage_per_worker,
                    attendance_status="assigned",
                )
            )
        # If team size exceeds named roster entries, assign numbered slots
        remaining = booking.workers_required - len(active_members)
        for idx in range(remaining):
            db.add(
                models.BookingMember(
                    booking_id=booking.id,
                    member_name=f"{booking.team.team_name} Member #{len(active_members) + idx + 1}",
                    daily_wage=booking.daily_wage_per_worker,
                    attendance_status="assigned",
                )
            )

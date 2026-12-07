"""OTP-based authentication and role registration routes."""

import random
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _serialize_user(user: models.User) -> schemas.UserOut:
    return schemas.UserOut(
        id=user.id,
        phone=user.phone,
        name=user.name,
        role=user.role,
        language=user.language,
        village=user.village,
        mandal=user.mandal,
        district=user.district,
        lat=user.lat,
        lng=user.lng,
        profile_photo=user.profile_photo,
        is_verified=user.is_verified,
        is_active=user.is_active,
        farmer_id=user.farmer_profile.id if user.farmer_profile else None,
        worker_id=user.worker_profile.id if user.worker_profile else None,
        team_ids=[t.id for t in user.led_teams],
    )


@router.post("/request-otp")
def request_otp(payload: schemas.OTPRequestIn, db: Session = Depends(get_db)):
    """Issue a 6-digit SMS OTP challenge and return an origin-bound preview for pilot testing."""
    code = f"{random.randint(100000, 999999)}"
    challenge = models.OTPChallenge(
        phone=payload.phone,
        code=code,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
        consumed=False,
    )
    db.add(challenge)
    db.commit()

    existing = db.query(models.User).filter(models.User.phone == payload.phone).first()
    return {
        "status": "otp_sent",
        "phone": payload.phone,
        "existing_user": existing is not None,
        "existing_role": existing.role if existing else None,
        "existing_name": existing.name if existing else None,
        "demo_otp": code,
        "sms_preview": f"Your Pani Mitra verification code is {code}.\n\n@localhost #{code}",
    }


@router.post("/verify-otp", response_model=schemas.UserOut)
def verify_otp(payload: schemas.OTPVerifyIn, db: Session = Depends(get_db)):
    """Verify OTP and log in or register a Farmer, Team Leader, or Individual Worker."""
    now = datetime.now(timezone.utc)
    challenge = (
        db.query(models.OTPChallenge)
        .filter(
            models.OTPChallenge.phone == payload.phone,
            models.OTPChallenge.code == payload.code,
            models.OTPChallenge.consumed.is_(False),
        )
        .order_by(models.OTPChallenge.id.desc())
        .first()
    )

    # Allow 123456 as universal pilot test OTP in addition to requested OTPs
    if not challenge and payload.code != "123456":
        raise HTTPException(status_code=400, detail="Invalid or expired OTP code")

    if challenge:
        exp = challenge.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        if exp < now:
            raise HTTPException(status_code=400, detail="OTP code expired")
        challenge.consumed = True

    user = db.query(models.User).filter(models.User.phone == payload.phone).first()
    if not user:
        if not payload.name or not payload.name.strip():
            raise HTTPException(status_code=400, detail="Name is required for new registration")
        user = models.User(
            phone=payload.phone,
            name=payload.name.strip(),
            role=payload.role or "farmer",
            language=payload.language or "te",
            village=payload.village or "Vuyyuru",
            mandal=payload.mandal or "Vuyyuru",
            district=payload.district or "Krishna",
            lat=payload.lat if payload.lat is not None else 16.365,
            lng=payload.lng if payload.lng is not None else 80.845,
            is_verified=False,
            is_active=True,
        )
        db.add(user)
        db.flush()

        if user.role == "farmer":
            db.add(models.Farmer(user_id=user.id, farm_size_acres=3.0, primary_crops="Paddy"))
        elif user.role == "worker":
            db.add(
                models.Worker(
                    user_id=user.id,
                    bio="Independent rural worker",
                    experience_years=2,
                    expected_daily_wage=500,
                    preferred_distance_km=15,
                    is_independent=True,
                )
            )
        elif user.role == "team_leader":
            db.add(
                models.Team(
                    leader_user_id=user.id,
                    team_name=f"{user.name} Labour Team",
                    team_size=10,
                    daily_wage_per_worker=500,
                    village=user.village,
                    mandal=user.mandal,
                    district=user.district,
                    lat=user.lat,
                    lng=user.lng,
                    available_locations=f"{user.village}, {user.mandal}",
                )
            )
    else:
        if not user.is_active:
            raise HTTPException(status_code=403, detail="Account deactivated by administrator")

    db.commit()
    db.refresh(user)
    return _serialize_user(user)


@router.get("/demo-users", response_model=list[schemas.UserOut])
def list_demo_users(db: Session = Depends(get_db)):
    """Return representative accounts for each role so pilot evaluators can switch roles easily."""
    users = db.query(models.User).filter(models.User.is_active.is_(True)).order_by(models.User.id.asc()).all()
    return [_serialize_user(u) for u in users]


@router.get("/me/{user_id}", response_model=schemas.UserOut)
def get_me(user_id: int, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return _serialize_user(user)


@router.patch("/me/{user_id}", response_model=schemas.UserOut)
def update_me(user_id: int, payload: schemas.UserUpdateIn, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return _serialize_user(user)

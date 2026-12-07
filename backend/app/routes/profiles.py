"""Profile, Team, TeamMember, and Skill management routes (Modules 1 & 5E)."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/api", tags=["profiles"])


def _serialize_team(team: models.Team) -> dict:
    return {
        "id": team.id,
        "leader_user_id": team.leader_user_id,
        "leader_name": team.leader.name if team.leader else "",
        "team_name": team.team_name,
        "description": team.description,
        "team_size": team.team_size,
        "daily_wage_per_worker": team.daily_wage_per_worker,
        "working_hours": team.working_hours,
        "has_transport": team.has_transport,
        "available_locations": team.available_locations,
        "village": team.village,
        "mandal": team.mandal,
        "district": team.district,
        "lat": team.lat,
        "lng": team.lng,
        "languages_spoken": team.languages_spoken,
        "experience_years": team.experience_years,
        "is_verified": team.is_verified,
        "avg_rating": round(team.avg_rating, 1),
        "total_reviews": team.total_reviews,
        "skills": [schemas.SkillOut.model_validate(ws.skill).model_dump() for ws in team.skills if ws.skill],
        "members": [schemas.TeamMemberOut.model_validate(m).model_dump() for m in team.members],
    }


def _serialize_worker(worker: models.Worker) -> dict:
    return {
        "id": worker.id,
        "user_id": worker.user_id,
        "name": worker.user.name,
        "phone": worker.user.phone,
        "village": worker.user.village,
        "mandal": worker.user.mandal,
        "district": worker.user.district,
        "lat": worker.user.lat,
        "lng": worker.user.lng,
        "is_verified": worker.user.is_verified,
        "bio": worker.bio,
        "experience_years": worker.experience_years,
        "expected_daily_wage": worker.expected_daily_wage,
        "preferred_distance_km": worker.preferred_distance_km,
        "working_hours": worker.working_hours,
        "has_transport": worker.has_transport,
        "languages_spoken": worker.languages_spoken,
        "emergency_contact": worker.emergency_contact,
        "is_independent": worker.is_independent,
        "total_days_employed": worker.total_days_employed,
        "avg_rating": round(worker.avg_rating, 1),
        "total_reviews": worker.total_reviews,
        "skills": [schemas.SkillOut.model_validate(ws.skill).model_dump() for ws in worker.skills if ws.skill],
    }


@router.get("/teams/{team_id}")
def get_team(team_id: int, db: Session = Depends(get_db)):
    team = db.query(models.Team).filter(models.Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    reviews = (
        db.query(models.Review)
        .filter(models.Review.target_type == "team", models.Review.team_id == team_id)
        .order_by(models.Review.created_at.desc())
        .all()
    )
    data = _serialize_team(team)
    data["reviews"] = [
        {
            "id": r.id,
            "reviewer_name": r.reviewer.name if r.reviewer else "Verified Farmer",
            "punctuality": r.punctuality,
            "quality": r.quality,
            "behaviour": r.behaviour,
            "coordination": r.coordination,
            "overall": r.overall,
            "comment": r.comment,
            "is_verified_booking": r.is_verified_booking,
            "created_at": r.created_at.isoformat(),
        }
        for r in reviews
    ]
    return data


@router.post("/teams/{leader_user_id}")
def create_team(leader_user_id: int, payload: schemas.TeamCreateUpdateIn, db: Session = Depends(get_db)):
    leader = db.query(models.User).filter(models.User.id == leader_user_id).first()
    if not leader:
        raise HTTPException(status_code=404, detail="Leader user not found")

    team = models.Team(
        leader_user_id=leader_user_id,
        team_name=payload.team_name,
        description=payload.description,
        team_size=payload.team_size,
        daily_wage_per_worker=payload.daily_wage_per_worker,
        working_hours=payload.working_hours,
        has_transport=payload.has_transport,
        available_locations=payload.available_locations or leader.village,
        village=payload.village or leader.village,
        mandal=payload.mandal or leader.mandal,
        district=payload.district or leader.district,
        lat=payload.lat if payload.lat is not None else leader.lat,
        lng=payload.lng if payload.lng is not None else leader.lng,
        languages_spoken=payload.languages_spoken,
        experience_years=payload.experience_years,
    )
    db.add(team)
    db.flush()
    for sid in payload.skill_ids:
        db.add(models.WorkerSkill(team_id=team.id, skill_id=sid, experience_years=payload.experience_years))
    db.commit()
    db.refresh(team)
    return _serialize_team(team)


@router.put("/teams/{team_id}")
def update_team(team_id: int, payload: schemas.TeamCreateUpdateIn, db: Session = Depends(get_db)):
    team = db.query(models.Team).filter(models.Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")

    for field in [
        "team_name",
        "description",
        "team_size",
        "daily_wage_per_worker",
        "working_hours",
        "has_transport",
        "available_locations",
        "village",
        "mandal",
        "district",
        "lat",
        "lng",
        "languages_spoken",
        "experience_years",
    ]:
        val = getattr(payload, field)
        if val is not None:
            setattr(team, field, val)

    if payload.skill_ids is not None:
        db.query(models.WorkerSkill).filter(models.WorkerSkill.team_id == team.id).delete()
        for sid in payload.skill_ids:
            db.add(models.WorkerSkill(team_id=team.id, skill_id=sid, experience_years=team.experience_years))

    db.commit()
    db.refresh(team)
    return _serialize_team(team)


@router.post("/teams/{team_id}/members", response_model=schemas.TeamMemberOut)
def add_team_member(team_id: int, payload: schemas.TeamMemberIn, db: Session = Depends(get_db)):
    team = db.query(models.Team).filter(models.Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    member = models.TeamMember(
        team_id=team_id,
        member_name=payload.member_name,
        member_phone=payload.member_phone,
        primary_skill=payload.primary_skill,
    )
    db.add(member)
    db.commit()
    db.refresh(member)
    return member


@router.delete("/teams/{team_id}/members/{member_id}")
def remove_team_member(team_id: int, member_id: int, db: Session = Depends(get_db)):
    member = (
        db.query(models.TeamMember)
        .filter(models.TeamMember.id == member_id, models.TeamMember.team_id == team_id)
        .first()
    )
    if not member:
        raise HTTPException(status_code=404, detail="Team member not found")
    db.delete(member)
    db.commit()
    return {"status": "deleted"}


@router.get("/workers/{worker_id}")
def get_worker(worker_id: int, db: Session = Depends(get_db)):
    worker = db.query(models.Worker).filter(models.Worker.id == worker_id).first()
    if not worker:
        raise HTTPException(status_code=404, detail="Worker not found")
    reviews = (
        db.query(models.Review)
        .filter(models.Review.target_type == "worker", models.Review.worker_id == worker_id)
        .order_by(models.Review.created_at.desc())
        .all()
    )
    data = _serialize_worker(worker)
    data["reviews"] = [
        {
            "id": r.id,
            "reviewer_name": r.reviewer.name if r.reviewer else "Verified Farmer",
            "punctuality": r.punctuality,
            "quality": r.quality,
            "behaviour": r.behaviour,
            "coordination": r.coordination,
            "overall": r.overall,
            "comment": r.comment,
            "is_verified_booking": r.is_verified_booking,
            "created_at": r.created_at.isoformat(),
        }
        for r in reviews
    ]
    return data


@router.patch("/workers/{worker_id}")
def update_worker(worker_id: int, payload: schemas.WorkerProfileUpdateIn, db: Session = Depends(get_db)):
    worker = db.query(models.Worker).filter(models.Worker.id == worker_id).first()
    if not worker:
        raise HTTPException(status_code=404, detail="Worker not found")
    data = payload.model_dump(exclude_unset=True)
    skill_ids = data.pop("skill_ids", None)
    for field, val in data.items():
        setattr(worker, field, val)
    if skill_ids is not None:
        db.query(models.WorkerSkill).filter(models.WorkerSkill.worker_id == worker.id).delete()
        for sid in skill_ids:
            db.add(models.WorkerSkill(worker_id=worker.id, skill_id=sid, experience_years=worker.experience_years))
    db.commit()
    db.refresh(worker)
    return _serialize_worker(worker)


@router.get("/farmers/{farmer_id}")
def get_farmer(farmer_id: int, db: Session = Depends(get_db)):
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")
    return {
        "id": farmer.id,
        "user_id": farmer.user_id,
        "name": farmer.user.name,
        "phone": farmer.user.phone,
        "village": farmer.user.village,
        "mandal": farmer.user.mandal,
        "district": farmer.user.district,
        "lat": farmer.user.lat,
        "lng": farmer.user.lng,
        "is_verified": farmer.user.is_verified,
        "farm_size_acres": farmer.farm_size_acres,
        "primary_crops": farmer.primary_crops,
        "emergency_contact": farmer.emergency_contact,
    }


@router.patch("/farmers/{farmer_id}")
def update_farmer(farmer_id: int, payload: schemas.FarmerProfileUpdateIn, db: Session = Depends(get_db)):
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")
    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(farmer, field, val)
    db.commit()
    db.refresh(farmer)
    return {"status": "updated"}

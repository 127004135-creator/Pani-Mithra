"""Skill catalog and nearby worker/team discovery with fair-opportunity ranking."""

from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from .. import models, schemas
from ..database import get_db
from ..services.matching import approx_coords, compute_fair_score, haversine_km, mask_phone

router = APIRouter(prefix="/api", tags=["discovery"])


@router.get("/skills", response_model=List[schemas.SkillOut])
def list_skills(db: Session = Depends(get_db)):
    """Return all 12 agricultural & rural work skill categories."""
    return db.query(models.Skill).order_by(models.Skill.id.asc()).all()


@router.get("/discovery", response_model=List[schemas.DiscoveryItemOut])
def discover_workforce(
    work_date: Optional[str] = Query(None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    skill_id: Optional[int] = None,
    workers_required: int = Query(1, ge=1, le=200),
    max_distance_km: Optional[int] = Query(None, ge=1, le=100),
    max_wage: Optional[int] = Query(None, ge=50, le=5000),
    min_rating: Optional[float] = Query(None, ge=0.0, le=5.0),
    entity_type: Optional[str] = Query(None, pattern=r"^(team|worker)$"),
    farmer_lat: Optional[float] = None,
    farmer_lng: Optional[float] = None,
    sort_by: str = Query("fair", pattern=r"^(fair|rating|distance|wage)$"),
    db: Session = Depends(get_db),
):
    """Discover nearby labour teams and independent workers with privacy & fair ranking."""
    results: List[schemas.DiscoveryItemOut] = []

    if entity_type in (None, "team"):
        teams = db.query(models.Team).join(models.User, models.Team.leader_user_id == models.User.id).filter(
            models.User.is_active.is_(True)
        ).all()
        for team in teams:
            skill_objs = [ws.skill for ws in team.skills if ws.skill]
            skill_matched = True if skill_id is None else any(s.id == skill_id for s in skill_objs)
            if skill_id is not None and not skill_matched:
                continue
            if max_wage is not None and team.daily_wage_per_worker > max_wage:
                continue
            if min_rating is not None and team.total_reviews > 0 and team.avg_rating < min_rating:
                continue

            dist = haversine_km(farmer_lat, farmer_lng, team.lat, team.lng)
            if max_distance_km is not None and dist is not None and dist > max_distance_km:
                continue

            avail_slots = team.team_size
            avail_status = "available"
            if work_date:
                avail = (
                    db.query(models.Availability)
                    .filter(
                        models.Availability.owner_type == "team",
                        models.Availability.team_id == team.id,
                        models.Availability.date == work_date,
                    )
                    .first()
                )
                if avail:
                    avail_slots = avail.available_slots
                    avail_status = avail.status

            if avail_status == "unavailable" or avail_slots < workers_required:
                continue

            alat, alng = approx_coords(team.lat, team.lng)
            score = compute_fair_score(
                skill_matched=skill_matched,
                available_slots=avail_slots,
                workers_required=workers_required,
                distance_km=dist,
                avg_rating=team.avg_rating,
                total_reviews=team.total_reviews,
                is_verified=team.is_verified,
            )
            results.append(
                schemas.DiscoveryItemOut(
                    entity_type="team",
                    id=team.id,
                    user_id=team.leader_user_id,
                    name=team.team_name,
                    leader_name=team.leader.name,
                    phone_masked=mask_phone(team.leader.phone),
                    village=team.village,
                    mandal=team.mandal,
                    district=team.district,
                    approx_lat=alat,
                    approx_lng=alng,
                    distance_km=dist,
                    daily_wage_per_worker=team.daily_wage_per_worker,
                    working_hours=team.working_hours,
                    has_transport=team.has_transport,
                    languages_spoken=team.languages_spoken,
                    experience_years=team.experience_years,
                    is_verified=team.is_verified,
                    avg_rating=round(team.avg_rating, 1),
                    total_reviews=team.total_reviews,
                    total_slots=team.team_size,
                    available_slots_on_date=avail_slots,
                    availability_status=avail_status,
                    skills=[schemas.SkillOut.model_validate(s) for s in skill_objs],
                    fair_score=score,
                    is_new_talent=team.total_reviews < 2,
                    description=team.description,
                )
            )

    if entity_type in (None, "worker") and workers_required <= 1:
        workers = db.query(models.Worker).join(models.User, models.Worker.user_id == models.User.id).filter(
            models.User.is_active.is_(True),
            models.Worker.is_independent.is_(True),
        ).all()
        for worker in workers:
            skill_objs = [ws.skill for ws in worker.skills if ws.skill]
            skill_matched = True if skill_id is None else any(s.id == skill_id for s in skill_objs)
            if skill_id is not None and not skill_matched:
                continue
            if max_wage is not None and worker.expected_daily_wage > max_wage:
                continue
            if min_rating is not None and worker.total_reviews > 0 and worker.avg_rating < min_rating:
                continue

            dist = haversine_km(farmer_lat, farmer_lng, worker.user.lat, worker.user.lng)
            if max_distance_km is not None and dist is not None and dist > max_distance_km:
                continue

            avail_slots = 1
            avail_status = "available"
            if work_date:
                avail = (
                    db.query(models.Availability)
                    .filter(
                        models.Availability.owner_type == "worker",
                        models.Availability.worker_id == worker.id,
                        models.Availability.date == work_date,
                    )
                    .first()
                )
                if avail:
                    avail_slots = avail.available_slots
                    avail_status = avail.status

            if avail_status == "unavailable" or avail_slots < 1:
                continue

            alat, alng = approx_coords(worker.user.lat, worker.user.lng)
            score = compute_fair_score(
                skill_matched=skill_matched,
                available_slots=avail_slots,
                workers_required=1,
                distance_km=dist,
                avg_rating=worker.avg_rating,
                total_reviews=worker.total_reviews,
                is_verified=worker.user.is_verified,
            )
            results.append(
                schemas.DiscoveryItemOut(
                    entity_type="worker",
                    id=worker.id,
                    user_id=worker.user_id,
                    name=worker.user.name,
                    leader_name=None,
                    phone_masked=mask_phone(worker.user.phone),
                    village=worker.user.village,
                    mandal=worker.user.mandal,
                    district=worker.user.district,
                    approx_lat=alat,
                    approx_lng=alng,
                    distance_km=dist,
                    daily_wage_per_worker=worker.expected_daily_wage,
                    working_hours=worker.working_hours,
                    has_transport=worker.has_transport,
                    languages_spoken=worker.languages_spoken,
                    experience_years=worker.experience_years,
                    is_verified=worker.user.is_verified,
                    avg_rating=round(worker.avg_rating, 1),
                    total_reviews=worker.total_reviews,
                    total_slots=1,
                    available_slots_on_date=avail_slots,
                    availability_status=avail_status,
                    skills=[schemas.SkillOut.model_validate(s) for s in skill_objs],
                    fair_score=score,
                    is_new_talent=worker.total_reviews < 2,
                    description=worker.bio,
                )
            )

    if sort_by == "rating":
        results.sort(key=lambda x: (x.avg_rating, x.total_reviews), reverse=True)
    elif sort_by == "distance":
        results.sort(key=lambda x: x.distance_km if x.distance_km is not None else 9999.0)
    elif sort_by == "wage":
        results.sort(key=lambda x: x.daily_wage_per_worker)
    else:
        results.sort(key=lambda x: x.fair_score, reverse=True)

    return results

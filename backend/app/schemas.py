"""Pydantic request and response schemas for Pani Mitra API."""

from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class SkillOut(BaseModel):
    id: int
    slug: str
    name_en: str
    name_te: str
    category: str
    icon: str

    model_config = {"from_attributes": True}


class OTPRequestIn(BaseModel):
    phone: str = Field(..., min_length=10, max_length=15, pattern=r"^\d{10,15}$")


class OTPVerifyIn(BaseModel):
    phone: str = Field(..., min_length=10, max_length=15, pattern=r"^\d{10,15}$")
    code: str = Field(..., min_length=6, max_length=6, pattern=r"^\d{6}$")
    name: Optional[str] = None
    role: Optional[Literal["farmer", "team_leader", "worker", "admin"]] = "farmer"
    language: Optional[Literal["te", "en"]] = "te"
    village: Optional[str] = ""
    mandal: Optional[str] = ""
    district: Optional[str] = ""
    lat: Optional[float] = None
    lng: Optional[float] = None


class UserOut(BaseModel):
    id: int
    phone: str
    name: str
    role: str
    language: str
    village: str
    mandal: str
    district: str
    lat: Optional[float] = None
    lng: Optional[float] = None
    profile_photo: Optional[str] = None
    is_verified: bool
    is_active: bool
    farmer_id: Optional[int] = None
    worker_id: Optional[int] = None
    team_ids: List[int] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class UserUpdateIn(BaseModel):
    name: Optional[str] = None
    language: Optional[Literal["te", "en"]] = None
    village: Optional[str] = None
    mandal: Optional[str] = None
    district: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None


class TeamMemberIn(BaseModel):
    member_name: str = Field(..., min_length=2, max_length=120)
    member_phone: str = ""
    primary_skill: str = "Harvesting"


class TeamMemberOut(BaseModel):
    id: int
    team_id: int
    worker_id: Optional[int] = None
    member_name: str
    member_phone: str
    primary_skill: str
    is_active: bool

    model_config = {"from_attributes": True}


class TeamCreateUpdateIn(BaseModel):
    team_name: str = Field(..., min_length=2, max_length=150)
    description: str = ""
    team_size: int = Field(10, ge=1, le=200)
    daily_wage_per_worker: int = Field(500, ge=100, le=5000)
    working_hours: str = "07:00 AM - 02:00 PM"
    has_transport: bool = True
    available_locations: str = ""
    village: str = ""
    mandal: str = ""
    district: str = ""
    lat: Optional[float] = None
    lng: Optional[float] = None
    languages_spoken: str = "Telugu"
    experience_years: int = Field(1, ge=0, le=60)
    skill_ids: List[int] = Field(default_factory=list)


class WorkerProfileUpdateIn(BaseModel):
    bio: Optional[str] = None
    experience_years: Optional[int] = Field(None, ge=0, le=60)
    expected_daily_wage: Optional[int] = Field(None, ge=100, le=5000)
    preferred_distance_km: Optional[int] = Field(None, ge=1, le=100)
    working_hours: Optional[str] = None
    has_transport: Optional[bool] = None
    languages_spoken: Optional[str] = None
    emergency_contact: Optional[str] = None
    is_independent: Optional[bool] = None
    skill_ids: Optional[List[int]] = None


class FarmerProfileUpdateIn(BaseModel):
    farm_size_acres: Optional[float] = Field(None, ge=0.1, le=500)
    primary_crops: Optional[str] = None
    emergency_contact: Optional[str] = None


class AvailabilityUpsertIn(BaseModel):
    owner_type: Literal["worker", "team"]
    owner_id: int
    date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    status: Literal["available", "partially_available", "booked", "unavailable"]
    available_slots: int = Field(..., ge=0, le=200)
    total_slots: Optional[int] = Field(None, ge=1, le=200)
    notes: str = ""


class AvailabilityOut(BaseModel):
    id: int
    owner_type: str
    worker_id: Optional[int] = None
    team_id: Optional[int] = None
    date: str
    status: str
    total_slots: int
    available_slots: int
    booked_slots: int
    notes: str

    model_config = {"from_attributes": True}


class DiscoveryItemOut(BaseModel):
    entity_type: Literal["team", "worker"]
    id: int
    user_id: int
    name: str
    leader_name: Optional[str] = None
    phone_masked: str
    village: str
    mandal: str
    district: str
    approx_lat: Optional[float] = None
    approx_lng: Optional[float] = None
    distance_km: Optional[float] = None
    daily_wage_per_worker: int
    working_hours: str
    has_transport: bool
    languages_spoken: str
    experience_years: int
    is_verified: bool
    avg_rating: float
    total_reviews: int
    total_slots: int
    available_slots_on_date: int
    availability_status: str
    skills: List[SkillOut]
    fair_score: float
    is_new_talent: bool
    description: str = ""


class BookingCreateIn(BaseModel):
    farmer_id: int
    target_type: Literal["team", "worker"]
    target_id: int
    skill_id: Optional[int] = None
    work_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    work_time: str = "07:00 AM"
    workers_required: int = Field(1, ge=1, le=200)
    village: str = ""
    mandal: str = ""
    district: str = ""
    farm_lat: Optional[float] = None
    farm_lng: Optional[float] = None
    exact_address: str = ""
    is_urgent: bool = False
    notes: str = ""


class BookingActionIn(BaseModel):
    actor_user_id: int
    reason: str = ""
    consent_exact_location: bool = True


class PaymentCreateIn(BaseModel):
    payer_user_id: int
    payment_type: Literal["advance", "final"]
    method: Literal["upi", "cash"] = "upi"
    upi_ref: str = ""
    notes: str = ""


class ReviewCreateIn(BaseModel):
    reviewer_user_id: int
    punctuality: int = Field(..., ge=1, le=5)
    quality: int = Field(..., ge=1, le=5)
    behaviour: int = Field(..., ge=1, le=5)
    coordination: int = Field(..., ge=1, le=5)
    comment: str = ""


class UrgentRequestCreateIn(BaseModel):
    farmer_id: int
    skill_id: Optional[int] = None
    workers_required: int = Field(..., ge=1, le=200)
    work_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    work_time: str = "07:00 AM"
    radius_km: int = Field(10, ge=5, le=50)
    wage_per_worker: int = Field(500, ge=100, le=5000)
    village: str = ""
    mandal: str = ""
    district: str = ""
    lat: Optional[float] = None
    lng: Optional[float] = None
    notes: str = ""


class UrgentClaimIn(BaseModel):
    target_type: Literal["team", "worker"]
    target_id: int
    actor_user_id: int


class ComplaintCreateIn(BaseModel):
    reporter_user_id: int
    against_user_id: Optional[int] = None
    booking_id: Optional[int] = None
    category: str = Field(..., min_length=2, max_length=60)
    description: str = Field(..., min_length=5, max_length=1000)


class ComplaintUpdateIn(BaseModel):
    status: Literal["open", "investigating", "resolved", "dismissed"]
    admin_notes: str = ""


class NotificationOut(BaseModel):
    id: int
    user_id: int
    type: str
    title_en: str
    title_te: str
    message_en: str
    message_te: str
    related_booking_id: Optional[int] = None
    channel: str
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}

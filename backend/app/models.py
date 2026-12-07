"""SQLAlchemy ORM models for the Pani Mitra rural workforce platform."""

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    phone = Column(String(15), unique=True, index=True, nullable=False)
    name = Column(String(120), nullable=False)
    role = Column(String(20), nullable=False, default="farmer")  # farmer | team_leader | worker | admin
    language = Column(String(10), nullable=False, default="te")  # te | en
    village = Column(String(100), nullable=False, default="")
    mandal = Column(String(100), nullable=False, default="")
    district = Column(String(100), nullable=False, default="")
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    profile_photo = Column(Text, nullable=True)
    is_verified = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    farmer_profile = relationship("Farmer", back_populates="user", uselist=False, cascade="all, delete-orphan")
    worker_profile = relationship("Worker", back_populates="user", uselist=False, cascade="all, delete-orphan")
    led_teams = relationship("Team", back_populates="leader", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")


class OTPChallenge(Base):
    __tablename__ = "otp_challenges"

    id = Column(Integer, primary_key=True, index=True)
    phone = Column(String(15), index=True, nullable=False)
    code = Column(String(6), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    consumed = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Farmer(Base):
    __tablename__ = "farmers"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    farm_size_acres = Column(Float, default=2.0, nullable=False)
    primary_crops = Column(String(200), default="Paddy", nullable=False)
    emergency_contact = Column(String(15), default="", nullable=False)

    user = relationship("User", back_populates="farmer_profile")
    bookings = relationship("Booking", back_populates="farmer", cascade="all, delete-orphan")


class Worker(Base):
    __tablename__ = "workers"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    bio = Column(Text, default="", nullable=False)
    experience_years = Column(Integer, default=1, nullable=False)
    expected_daily_wage = Column(Integer, default=500, nullable=False)
    preferred_distance_km = Column(Integer, default=15, nullable=False)
    working_hours = Column(String(50), default="07:00 AM - 02:00 PM", nullable=False)
    has_transport = Column(Boolean, default=False, nullable=False)
    languages_spoken = Column(String(120), default="Telugu", nullable=False)
    emergency_contact = Column(String(15), default="", nullable=False)
    is_independent = Column(Boolean, default=True, nullable=False)
    total_days_employed = Column(Integer, default=0, nullable=False)
    avg_rating = Column(Float, default=0.0, nullable=False)
    total_reviews = Column(Integer, default=0, nullable=False)

    user = relationship("User", back_populates="worker_profile")
    skills = relationship("WorkerSkill", back_populates="worker", cascade="all, delete-orphan")
    availability = relationship("Availability", back_populates="worker", cascade="all, delete-orphan")
    team_memberships = relationship("TeamMember", back_populates="worker")


class Team(Base):
    __tablename__ = "teams"

    id = Column(Integer, primary_key=True, index=True)
    leader_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    team_name = Column(String(150), nullable=False)
    description = Column(Text, default="", nullable=False)
    team_size = Column(Integer, default=10, nullable=False)
    daily_wage_per_worker = Column(Integer, default=500, nullable=False)
    working_hours = Column(String(50), default="07:00 AM - 02:00 PM", nullable=False)
    has_transport = Column(Boolean, default=True, nullable=False)
    available_locations = Column(String(250), default="", nullable=False)
    village = Column(String(100), nullable=False, default="")
    mandal = Column(String(100), nullable=False, default="")
    district = Column(String(100), nullable=False, default="")
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    languages_spoken = Column(String(120), default="Telugu", nullable=False)
    experience_years = Column(Integer, default=3, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    avg_rating = Column(Float, default=0.0, nullable=False)
    total_reviews = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    leader = relationship("User", back_populates="led_teams")
    members = relationship("TeamMember", back_populates="team", cascade="all, delete-orphan")
    skills = relationship("WorkerSkill", back_populates="team", cascade="all, delete-orphan")
    availability = relationship("Availability", back_populates="team", cascade="all, delete-orphan")


class TeamMember(Base):
    """Stores team-member links separately so a worker can also work independently."""
    __tablename__ = "team_members"

    id = Column(Integer, primary_key=True, index=True)
    team_id = Column(Integer, ForeignKey("teams.id", ondelete="CASCADE"), nullable=False)
    worker_id = Column(Integer, ForeignKey("workers.id", ondelete="SET NULL"), nullable=True)
    member_name = Column(String(120), nullable=False)
    member_phone = Column(String(15), default="", nullable=False)
    primary_skill = Column(String(80), default="Harvesting", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    team = relationship("Team", back_populates="members")
    worker = relationship("Worker", back_populates="team_memberships")


class Skill(Base):
    __tablename__ = "skills"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(60), unique=True, index=True, nullable=False)
    name_en = Column(String(100), nullable=False)
    name_te = Column(String(120), nullable=False)
    category = Column(String(50), nullable=False, default="agriculture")
    icon = Column(String(40), nullable=False, default="sprout")


class WorkerSkill(Base):
    __tablename__ = "worker_skills"

    id = Column(Integer, primary_key=True, index=True)
    worker_id = Column(Integer, ForeignKey("workers.id", ondelete="CASCADE"), nullable=True)
    team_id = Column(Integer, ForeignKey("teams.id", ondelete="CASCADE"), nullable=True)
    skill_id = Column(Integer, ForeignKey("skills.id", ondelete="CASCADE"), nullable=False)
    experience_years = Column(Integer, default=1, nullable=False)

    worker = relationship("Worker", back_populates="skills")
    team = relationship("Team", back_populates="skills")
    skill = relationship("Skill")


class Availability(Base):
    """Calendar schedule supporting full, partial (group), and booked slots."""
    __tablename__ = "availability"
    __table_args__ = (
        UniqueConstraint("owner_type", "worker_id", "team_id", "date", name="uq_availability_owner_date"),
    )

    id = Column(Integer, primary_key=True, index=True)
    owner_type = Column(String(10), nullable=False)  # worker | team
    worker_id = Column(Integer, ForeignKey("workers.id", ondelete="CASCADE"), nullable=True)
    team_id = Column(Integer, ForeignKey("teams.id", ondelete="CASCADE"), nullable=True)
    date = Column(String(10), index=True, nullable=False)  # YYYY-MM-DD
    status = Column(String(25), nullable=False, default="available")  # available | partially_available | booked | unavailable
    total_slots = Column(Integer, default=1, nullable=False)
    available_slots = Column(Integer, default=1, nullable=False)
    booked_slots = Column(Integer, default=0, nullable=False)
    notes = Column(String(200), default="", nullable=False)

    worker = relationship("Worker", back_populates="availability")
    team = relationship("Team", back_populates="availability")


class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(Integer, ForeignKey("farmers.id", ondelete="CASCADE"), nullable=False)
    target_type = Column(String(10), nullable=False)  # team | worker
    team_id = Column(Integer, ForeignKey("teams.id", ondelete="SET NULL"), nullable=True)
    worker_id = Column(Integer, ForeignKey("workers.id", ondelete="SET NULL"), nullable=True)
    skill_id = Column(Integer, ForeignKey("skills.id", ondelete="SET NULL"), nullable=True)
    work_date = Column(String(10), index=True, nullable=False)  # YYYY-MM-DD
    work_time = Column(String(30), default="07:00 AM", nullable=False)
    workers_required = Column(Integer, default=1, nullable=False)
    village = Column(String(100), default="", nullable=False)
    mandal = Column(String(100), default="", nullable=False)
    district = Column(String(100), default="", nullable=False)
    farm_lat = Column(Float, nullable=True)
    farm_lng = Column(Float, nullable=True)
    exact_location_shared = Column(Boolean, default=False, nullable=False)
    exact_address = Column(String(250), default="", nullable=False)
    daily_wage_per_worker = Column(Integer, default=500, nullable=False)
    total_estimated_wage = Column(Integer, default=500, nullable=False)
    advance_percentage = Column(Integer, default=20, nullable=False)
    advance_amount = Column(Integer, default=100, nullable=False)
    remaining_amount = Column(Integer, default=400, nullable=False)
    is_urgent = Column(Boolean, default=False, nullable=False)
    status = Column(String(20), default="pending", index=True, nullable=False)
    # status: pending | accepted | advance_paid | in_progress | completed | rejected | cancelled
    cancellation_reason = Column(String(250), default="", nullable=False)
    cancelled_by = Column(String(20), default="", nullable=False)
    notes = Column(Text, default="", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    farmer = relationship("Farmer", back_populates="bookings")
    team = relationship("Team")
    worker = relationship("Worker")
    skill = relationship("Skill")
    members = relationship("BookingMember", back_populates="booking", cascade="all, delete-orphan")
    payments = relationship("Payment", back_populates="booking", cascade="all, delete-orphan")
    reviews = relationship("Review", back_populates="booking", cascade="all, delete-orphan")


class BookingMember(Base):
    __tablename__ = "booking_members"

    id = Column(Integer, primary_key=True, index=True)
    booking_id = Column(Integer, ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False)
    worker_id = Column(Integer, ForeignKey("workers.id", ondelete="SET NULL"), nullable=True)
    team_member_id = Column(Integer, ForeignKey("team_members.id", ondelete="SET NULL"), nullable=True)
    member_name = Column(String(120), nullable=False)
    daily_wage = Column(Integer, default=500, nullable=False)
    attendance_status = Column(String(20), default="assigned", nullable=False)

    booking = relationship("Booking", back_populates="members")


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    booking_id = Column(Integer, ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False)
    payer_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    payee_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    payment_type = Column(String(20), nullable=False)  # advance | final | refund
    amount = Column(Integer, nullable=False)
    method = Column(String(20), default="upi", nullable=False)  # upi | cash
    upi_ref = Column(String(80), default="", nullable=False)
    status = Column(String(20), default="confirmed", nullable=False)  # pending | confirmed | refunded
    notes = Column(String(250), default="", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    booking = relationship("Booking", back_populates="payments")


class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    booking_id = Column(Integer, ForeignKey("bookings.id", ondelete="CASCADE"), unique=True, nullable=False)
    reviewer_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    target_type = Column(String(10), nullable=False)  # team | worker
    team_id = Column(Integer, ForeignKey("teams.id", ondelete="CASCADE"), nullable=True)
    worker_id = Column(Integer, ForeignKey("workers.id", ondelete="CASCADE"), nullable=True)
    punctuality = Column(Integer, nullable=False)
    quality = Column(Integer, nullable=False)
    behaviour = Column(Integer, nullable=False)
    coordination = Column(Integer, nullable=False)
    overall = Column(Float, nullable=False)
    comment = Column(Text, default="", nullable=False)
    is_verified_booking = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    booking = relationship("Booking", back_populates="reviews")
    reviewer = relationship("User")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    type = Column(String(40), nullable=False)
    title_en = Column(String(150), nullable=False)
    title_te = Column(String(150), nullable=False)
    message_en = Column(Text, nullable=False)
    message_te = Column(Text, nullable=False)
    related_booking_id = Column(Integer, nullable=True)
    channel = Column(String(20), default="in_app", nullable=False)
    is_read = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="notifications")


class Complaint(Base):
    __tablename__ = "complaints"

    id = Column(Integer, primary_key=True, index=True)
    reporter_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    against_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    booking_id = Column(Integer, ForeignKey("bookings.id", ondelete="SET NULL"), nullable=True)
    category = Column(String(60), nullable=False)
    description = Column(Text, nullable=False)
    status = Column(String(25), default="open", nullable=False)  # open | investigating | resolved | dismissed
    admin_notes = Column(Text, default="", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    resolved_at = Column(DateTime(timezone=True), nullable=True)

    reporter = relationship("User", foreign_keys=[reporter_user_id])
    against_user = relationship("User", foreign_keys=[against_user_id])


class UrgentRequest(Base):
    """Broadcast urgent work requirement (Module 5B)."""
    __tablename__ = "urgent_requests"

    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(Integer, ForeignKey("farmers.id", ondelete="CASCADE"), nullable=False)
    skill_id = Column(Integer, ForeignKey("skills.id", ondelete="SET NULL"), nullable=True)
    workers_required = Column(Integer, nullable=False)
    work_date = Column(String(10), nullable=False)
    work_time = Column(String(30), default="07:00 AM", nullable=False)
    radius_km = Column(Integer, default=10, nullable=False)
    wage_per_worker = Column(Integer, default=500, nullable=False)
    village = Column(String(100), default="", nullable=False)
    mandal = Column(String(100), default="", nullable=False)
    district = Column(String(100), default="", nullable=False)
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    notes = Column(Text, default="", nullable=False)
    status = Column(String(20), default="open", nullable=False)  # open | claimed | expired | cancelled
    claimed_by_booking_id = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    farmer = relationship("Farmer")
    skill = relationship("Skill")

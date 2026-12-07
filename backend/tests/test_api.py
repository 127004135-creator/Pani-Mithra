"""End-to-end API tests for Pani Mitra core workflows."""

from datetime import date, timedelta
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.seed import seed_database


def _create_test_client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    seed_database(db)
    db.close()

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_otp_registration_and_independent_worker():
    client = _create_test_client()
    r = client.post("/api/auth/request-otp", json={"phone": "9900112233"})
    assert r.status_code == 200
    otp = r.json()["demo_otp"]
    assert len(otp) == 6

    v = client.post(
        "/api/auth/verify-otp",
        json={
            "phone": "9900112233",
            "code": otp,
            "name": "Sitaiah",
            "role": "worker",
            "language": "te",
            "village": "Vuyyuru",
            "mandal": "Vuyyuru",
            "district": "Krishna",
        },
    )
    assert v.status_code == 200
    user = v.json()
    assert user["role"] == "worker"
    assert user["worker_id"] is not None
    assert user["team_ids"] == []


def test_discovery_filters_and_privacy_masking():
    client = _create_test_client()
    skills = client.get("/api/skills").json()
    assert len(skills) == 12

    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    res = client.get(
        "/api/discovery",
        params={"work_date": tomorrow, "max_distance_km": 10, "farmer_lat": 16.365, "farmer_lng": 80.845},
    )
    assert res.status_code == 200
    items = res.json()
    assert len(items) >= 2
    for item in items:
        assert "****" in item["phone_masked"]
        assert item["distance_km"] <= 10.0


def test_partial_team_booking_and_double_booking_prevention():
    client = _create_test_client()
    d5 = (date.today() + timedelta(days=5)).isoformat()

    # Team 1 has 15 members; leader sets partial availability of 8 members for d5
    up = client.put(
        "/api/availability",
        json={
            "owner_type": "team",
            "owner_id": 1,
            "date": d5,
            "status": "partially_available",
            "available_slots": 8,
            "notes": "8 members available",
        },
    )
    assert up.status_code == 200
    assert up.json()["available_slots"] == 8

    # Farmer 1 books 5 of the 8 available members
    b1 = client.post(
        "/api/bookings",
        json={
            "farmer_id": 1,
            "target_type": "team",
            "target_id": 1,
            "skill_id": 1,
            "work_date": d5,
            "workers_required": 5,
            "exact_address": "Canal Road Plot 7",
        },
    )
    assert b1.status_code == 200
    b1_data = b1.json()
    assert b1_data["exact_location_shared"] is False
    assert b1_data["advance_amount"] == 500  # 20% of 5 * 500 = 2500

    # Farmer 2 simultaneously requests 4 members for the same date
    b2 = client.post(
        "/api/bookings",
        json={
            "farmer_id": 2,
            "target_type": "team",
            "target_id": 1,
            "skill_id": 1,
            "work_date": d5,
            "workers_required": 4,
        },
    )
    assert b2.status_code == 200
    b2_id = b2.json()["id"]

    # Leader accepts b1 (5 slots locked -> 3 slots remain)
    acc1 = client.post(f"/api/bookings/{b1_data['id']}/accept", json={"actor_user_id": 3})
    assert acc1.status_code == 200
    assert acc1.json()["exact_location_shared"] is True
    assert acc1.json()["exact_address"] == "Canal Road Plot 7"

    # Trying to accept b2 (4 slots needed, only 3 left) MUST fail with 409 Conflict!
    acc2 = client.post(f"/api/bookings/{b2_id}/accept", json={"actor_user_id": 3})
    assert acc2.status_code == 409
    assert "Double-booking prevented" in acc2.json()["detail"]

    # Pay advance -> complete -> pay final -> submit verified review
    pay_adv = client.post(
        f"/api/bookings/{b1_data['id']}/payments",
        json={"payer_user_id": 1, "payment_type": "advance", "method": "upi"},
    )
    assert pay_adv.status_code == 200
    assert pay_adv.json()["status"] == "advance_paid"

    # Cannot review before completion
    bad_rev = client.post(
        f"/api/bookings/{b1_data['id']}/review",
        json={"reviewer_user_id": 1, "punctuality": 5, "quality": 5, "behaviour": 5, "coordination": 5, "comment": "Too early"},
    )
    assert bad_rev.status_code == 400

    comp = client.post(f"/api/bookings/{b1_data['id']}/complete", json={"actor_user_id": 3})
    assert comp.status_code == 200
    assert comp.json()["status"] == "completed"

    pay_fin = client.post(
        f"/api/bookings/{b1_data['id']}/payments",
        json={"payer_user_id": 1, "payment_type": "final", "method": "upi"},
    )
    assert pay_fin.status_code == 200

    rev = client.post(
        f"/api/bookings/{b1_data['id']}/review",
        json={"reviewer_user_id": 1, "punctuality": 5, "quality": 5, "behaviour": 5, "coordination": 5, "comment": "Great work!"},
    )
    assert rev.status_code == 200
    assert rev.json()["review"]["overall"] == 5.0


def test_cancellation_releases_slots_and_refunds_advance():
    client = _create_test_client()
    d6 = (date.today() + timedelta(days=6)).isoformat()

    b = client.post(
        "/api/bookings",
        json={"farmer_id": 1, "target_type": "worker", "target_id": 1, "skill_id": 4, "work_date": d6, "workers_required": 1},
    ).json()
    client.post(f"/api/bookings/{b['id']}/accept", json={"actor_user_id": 6})
    client.post(f"/api/bookings/{b['id']}/payments", json={"payer_user_id": 1, "payment_type": "advance", "method": "upi"})

    cancelled = client.post(
        f"/api/bookings/{b['id']}/cancel",
        json={"actor_user_id": 1, "reason": "Rain delay"},
    )
    assert cancelled.status_code == 200
    data = cancelled.json()
    assert data["status"] == "cancelled"
    assert any(p["payment_type"] == "refund" and p["status"] == "refunded" for p in data["payments"])

    # Slot should be available again
    av = client.get("/api/availability/worker/1").json()
    row = [x for x in av if x["date"] == d6][0]
    assert row["available_slots"] == 1
    assert row["status"] == "available"


def test_urgent_request_and_admin_overview():
    client = _create_test_client()
    d1 = (date.today() + timedelta(days=1)).isoformat()
    u = client.post(
        "/api/urgent-requests",
        json={
            "farmer_id": 1,
            "skill_id": 1,
            "workers_required": 5,
            "work_date": d1,
            "radius_km": 15,
            "wage_per_worker": 550,
            "notes": "Urgent harvest",
        },
    )
    assert u.status_code == 200
    uid = u.json()["id"]

    claimed = client.post(
        f"/api/urgent-requests/{uid}/claim",
        json={"target_type": "team", "target_id": 2, "actor_user_id": 4},
    )
    assert claimed.status_code == 200
    assert claimed.json()["status"] == "accepted"

    overview = client.get("/api/admin/overview")
    assert overview.status_code == 200
    assert overview.json()["kpis"]["total_users"] >= 8
    assert len(overview.json()["village_stats"]) >= 3

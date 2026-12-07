"""Seed realistic 3-village pilot data for Pani Mitra."""

from datetime import date, timedelta
from sqlalchemy.orm import Session
from . import models


SKILLS_CATALOG = [
    ("harvesting", "Harvesting", "వరి కోత / పంట కోత", "agriculture", "wheat"),
    ("weed_removal", "Weed Removal", "కలుపు తీత", "agriculture", "sprout"),
    ("plantation", "Plantation", "నాట్లు వేయడం", "agriculture", "trees"),
    ("tractor_driving", "Tractor Driving", "ట్రాక్టర్ డ్రైవింగ్", "machinery", "tractor"),
    ("irrigation", "Irrigation", "నీటి పారుదల", "agriculture", "droplets"),
    ("spraying", "Spraying", "మందు పిచికారీ", "agriculture", "spray-can"),
    ("ploughing", "Ploughing", "దున్నుట", "agriculture", "tractor"),
    ("fertilizer", "Fertilizer Application", "ఎరువులు వేయడం", "agriculture", "package"),
    ("loading", "Loading & Unloading", "లోడింగ్ & అన్‌లోడింగ్", "logistics", "truck"),
    ("construction", "Construction Labour", "నిర్మాణ కూలీ", "skilled", "hammer"),
    ("electrician_plumbing", "Electrician & Plumbing", "ఎలక్ట్రీషియన్ & ప్లంబింగ్", "skilled", "wrench"),
    ("general_maintenance", "General Farm Maintenance", "సాధారణ వ్యవసాయ పనులు", "agriculture", "shovel"),
]


def seed_database(db: Session) -> None:
    """Populate initial skills and 3-village pilot data if the database is empty."""
    if db.query(models.Skill).count() > 0:
        return

    skill_map: dict[str, models.Skill] = {}
    for slug, name_en, name_te, category, icon in SKILLS_CATALOG:
        s = models.Skill(slug=slug, name_en=name_en, name_te=name_te, category=category, icon=icon)
        db.add(s)
        skill_map[slug] = s
    db.flush()

    today = date.today()
    d_past = (today - timedelta(days=4)).isoformat()
    d0 = today.isoformat()
    d1 = (today + timedelta(days=1)).isoformat()
    d2 = (today + timedelta(days=2)).isoformat()
    d3 = (today + timedelta(days=3)).isoformat()
    d4 = (today + timedelta(days=4)).isoformat()

    # 1. Farmers
    u_farmer1 = models.User(
        phone="9848011111",
        name="Raju Garu (రాజు)",
        role="farmer",
        language="te",
        village="Vuyyuru",
        mandal="Vuyyuru",
        district="Krishna",
        lat=16.365,
        lng=80.845,
        is_verified=True,
    )
    u_farmer2 = models.User(
        phone="9848022222",
        name="Srinivas Rao",
        role="farmer",
        language="en",
        village="Kankipadu",
        mandal="Kankipadu",
        district="Krishna",
        lat=16.432,
        lng=80.768,
        is_verified=True,
    )
    db.add_all([u_farmer1, u_farmer2])
    db.flush()

    farmer1 = models.Farmer(
        user_id=u_farmer1.id,
        farm_size_acres=6.5,
        primary_crops="Paddy, Sugarcane",
        emergency_contact="9848011119",
    )
    farmer2 = models.Farmer(
        user_id=u_farmer2.id,
        farm_size_acres=4.0,
        primary_crops="Paddy, Turmeric",
        emergency_contact="9848022229",
    )
    db.add_all([farmer1, farmer2])
    db.flush()

    # 2. Team Leaders & Teams
    u_leader1 = models.User(
        phone="9848033333",
        name="Venkataiah (వెంకటయ్య)",
        role="team_leader",
        language="te",
        village="Vuyyuru",
        mandal="Vuyyuru",
        district="Krishna",
        lat=16.371,
        lng=80.852,
        is_verified=True,
    )
    u_leader2 = models.User(
        phone="9848044444",
        name="Subba Rao",
        role="team_leader",
        language="te",
        village="Pamidimukkala",
        mandal="Pamidimukkala",
        district="Krishna",
        lat=16.305,
        lng=80.875,
        is_verified=True,
    )
    u_leader3 = models.User(
        phone="9848055555",
        name="Anjaneyulu",
        role="team_leader",
        language="en",
        village="Kankipadu",
        mandal="Kankipadu",
        district="Krishna",
        lat=16.438,
        lng=80.772,
        is_verified=False,
    )
    db.add_all([u_leader1, u_leader2, u_leader3])
    db.flush()

    team1 = models.Team(
        leader_user_id=u_leader1.id,
        team_name="Sri Lakshmi Labour Team",
        description="Experienced paddy harvesting, weed removal & plantation team with own auto-rickshaw transport.",
        team_size=15,
        daily_wage_per_worker=500,
        working_hours="06:30 AM - 01:30 PM",
        has_transport=True,
        available_locations="Vuyyuru, Pamidimukkala, Kankipadu",
        village="Vuyyuru",
        mandal="Vuyyuru",
        district="Krishna",
        lat=16.371,
        lng=80.852,
        languages_spoken="Telugu",
        experience_years=8,
        is_verified=True,
        avg_rating=4.8,
        total_reviews=1,
    )
    team2 = models.Team(
        leader_user_id=u_leader2.id,
        team_name="Godavari Rythu Mitra Team",
        description="Reliable agricultural team for harvesting, irrigation channels, and crop spraying.",
        team_size=10,
        daily_wage_per_worker=480,
        working_hours="07:00 AM - 02:00 PM",
        has_transport=True,
        available_locations="Pamidimukkala, Vuyyuru",
        village="Pamidimukkala",
        mandal="Pamidimukkala",
        district="Krishna",
        lat=16.305,
        lng=80.875,
        languages_spoken="Telugu",
        experience_years=5,
        is_verified=True,
        avg_rating=4.6,
        total_reviews=0,
    )
    team3 = models.Team(
        leader_user_id=u_leader3.id,
        team_name="Kisan Shakti Team",
        description="Loading/unloading paddy bags, construction labour, and general farm maintenance.",
        team_size=12,
        daily_wage_per_worker=520,
        working_hours="07:30 AM - 03:30 PM",
        has_transport=False,
        available_locations="Kankipadu, Vuyyuru",
        village="Kankipadu",
        mandal="Kankipadu",
        district="Krishna",
        lat=16.438,
        lng=80.772,
        languages_spoken="Telugu, Hindi",
        experience_years=4,
        is_verified=False,
        avg_rating=0.0,
        total_reviews=0,
    )
    db.add_all([team1, team2, team3])
    db.flush()

    for slug in ("harvesting", "weed_removal", "plantation", "fertilizer"):
        db.add(models.WorkerSkill(team_id=team1.id, skill_id=skill_map[slug].id, experience_years=8))
    for slug in ("harvesting", "ploughing", "irrigation", "spraying"):
        db.add(models.WorkerSkill(team_id=team2.id, skill_id=skill_map[slug].id, experience_years=5))
    for slug in ("loading", "construction", "general_maintenance"):
        db.add(models.WorkerSkill(team_id=team3.id, skill_id=skill_map[slug].id, experience_years=4))

    team1_members = [
        ("Satyavati", "9848100001", "Harvesting"),
        ("Ramulu", "9848100002", "Harvesting"),
        ("Nagamani", "9848100003", "Weed Removal"),
        ("Koteswara Rao", "9848100004", "Plantation"),
        ("Mangamma", "9848100005", "Harvesting"),
        ("Pullayya", "9848100006", "Fertilizer Application"),
        ("Seshamma", "9848100007", "Weed Removal"),
        ("Veerayya", "9848100008", "Harvesting"),
    ]
    for m_name, m_phone, m_skill in team1_members:
        db.add(
            models.TeamMember(
                team_id=team1.id,
                member_name=m_name,
                member_phone=m_phone,
                primary_skill=m_skill,
            )
        )

    # 3. Independent Workers (No team required!)
    u_w1 = models.User(
        phone="9848066666",
        name="Lakshmi Narayana",
        role="worker",
        language="te",
        village="Vuyyuru",
        mandal="Vuyyuru",
        district="Krishna",
        lat=16.360,
        lng=80.840,
        is_verified=True,
    )
    u_w2 = models.User(
        phone="9848077777",
        name="Padmavathi (పద్మావతి)",
        role="worker",
        language="te",
        village="Pamidimukkala",
        mandal="Pamidimukkala",
        district="Krishna",
        lat=16.312,
        lng=80.868,
        is_verified=True,
    )
    u_w3 = models.User(
        phone="9848088888",
        name="Ramesh Babu",
        role="worker",
        language="en",
        village="Kankipadu",
        mandal="Kankipadu",
        district="Krishna",
        lat=16.425,
        lng=80.775,
        is_verified=True,
    )
    db.add_all([u_w1, u_w2, u_w3])
    db.flush()

    w1 = models.Worker(
        user_id=u_w1.id,
        bio="Licensed tractor operator and power sprayer specialist.",
        experience_years=7,
        expected_daily_wage=650,
        preferred_distance_km=20,
        working_hours="06:00 AM - 02:00 PM",
        has_transport=True,
        languages_spoken="Telugu",
        emergency_contact="9848066669",
        is_independent=True,
        total_days_employed=24,
        avg_rating=4.9,
        total_reviews=2,
    )
    w2 = models.Worker(
        user_id=u_w2.id,
        bio="Independent daily-wage worker for weeding, paddy transplantation & harvesting.",
        experience_years=3,
        expected_daily_wage=450,
        preferred_distance_km=12,
        working_hours="07:00 AM - 01:30 PM",
        has_transport=False,
        languages_spoken="Telugu",
        emergency_contact="9848077779",
        is_independent=True,
        total_days_employed=5,
        avg_rating=0.0,
        total_reviews=0,
    )
    w3 = models.Worker(
        user_id=u_w3.id,
        bio="Motor pump repair, drip irrigation setup, and farm electrical maintenance.",
        experience_years=6,
        expected_daily_wage=700,
        preferred_distance_km=25,
        working_hours="08:00 AM - 04:00 PM",
        has_transport=True,
        languages_spoken="Telugu, English",
        emergency_contact="9848088889",
        is_independent=True,
        total_days_employed=18,
        avg_rating=4.7,
        total_reviews=1,
    )
    db.add_all([w1, w2, w3])
    db.flush()

    for slug in ("tractor_driving", "ploughing", "spraying"):
        db.add(models.WorkerSkill(worker_id=w1.id, skill_id=skill_map[slug].id, experience_years=7))
    for slug in ("weed_removal", "plantation", "harvesting"):
        db.add(models.WorkerSkill(worker_id=w2.id, skill_id=skill_map[slug].id, experience_years=3))
    for slug in ("electrician_plumbing", "irrigation", "general_maintenance"):
        db.add(models.WorkerSkill(worker_id=w3.id, skill_id=skill_map[slug].id, experience_years=6))

    # 4. Admin Coordinator
    u_admin = models.User(
        phone="9848099999",
        name="Village Coordinator (Admin)",
        role="admin",
        language="en",
        village="Vuyyuru",
        mandal="Vuyyuru",
        district="Krishna",
        lat=16.366,
        lng=80.846,
        is_verified=True,
    )
    db.add(u_admin)
    db.flush()

    # 5. Availability Calendar (including partial team availability: 8 of 15 members!)
    db.add_all(
        [
            models.Availability(
                owner_type="team",
                team_id=team1.id,
                date=d0,
                status="booked",
                total_slots=15,
                available_slots=0,
                booked_slots=15,
                notes="Full team booked in Vuyyuru East",
            ),
            models.Availability(
                owner_type="team",
                team_id=team1.id,
                date=d1,
                status="partially_available",
                total_slots=15,
                available_slots=8,
                booked_slots=7,
                notes="8 of 15 members available for nearby harvesting",
            ),
            models.Availability(
                owner_type="team",
                team_id=team1.id,
                date=d2,
                status="available",
                total_slots=15,
                available_slots=15,
                booked_slots=0,
            ),
            models.Availability(
                owner_type="team",
                team_id=team1.id,
                date=d3,
                status="available",
                total_slots=15,
                available_slots=15,
                booked_slots=0,
            ),
            models.Availability(
                owner_type="team",
                team_id=team2.id,
                date=d1,
                status="available",
                total_slots=10,
                available_slots=10,
                booked_slots=0,
            ),
            models.Availability(
                owner_type="team",
                team_id=team2.id,
                date=d2,
                status="partially_available",
                total_slots=10,
                available_slots=6,
                booked_slots=4,
            ),
            models.Availability(
                owner_type="worker",
                worker_id=w1.id,
                date=d1,
                status="available",
                total_slots=1,
                available_slots=1,
                booked_slots=0,
            ),
            models.Availability(
                owner_type="worker",
                worker_id=w1.id,
                date=d2,
                status="booked",
                total_slots=1,
                available_slots=0,
                booked_slots=1,
            ),
            models.Availability(
                owner_type="worker",
                worker_id=w2.id,
                date=d1,
                status="available",
                total_slots=1,
                available_slots=1,
                booked_slots=0,
            ),
            models.Availability(
                owner_type="worker",
                worker_id=w3.id,
                date=d1,
                status="available",
                total_slots=1,
                available_slots=1,
                booked_slots=0,
            ),
        ]
    )

    # 6. Sample Completed Booking with Verified Review & Advance+Final Payments
    b_completed = models.Booking(
        farmer_id=farmer1.id,
        target_type="team",
        team_id=team1.id,
        skill_id=skill_map["harvesting"].id,
        work_date=d_past,
        work_time="07:00 AM",
        workers_required=10,
        village="Vuyyuru",
        mandal="Vuyyuru",
        district="Krishna",
        farm_lat=16.365,
        farm_lng=80.845,
        exact_location_shared=True,
        exact_address="Survey No. 42, Canal Bund Road, Vuyyuru",
        daily_wage_per_worker=500,
        total_estimated_wage=5000,
        advance_percentage=20,
        advance_amount=1000,
        remaining_amount=4000,
        status="completed",
        notes="Paddy harvesting for 4 acres.",
    )
    # Active accepted booking awaiting work on d4
    b_upcoming = models.Booking(
        farmer_id=farmer2.id,
        target_type="worker",
        worker_id=w1.id,
        skill_id=skill_map["tractor_driving"].id,
        work_date=d4,
        work_time="06:30 AM",
        workers_required=1,
        village="Kankipadu",
        mandal="Kankipadu",
        district="Krishna",
        farm_lat=16.432,
        farm_lng=80.768,
        exact_location_shared=True,
        exact_address="Near Rice Mill, Kankipadu",
        daily_wage_per_worker=650,
        total_estimated_wage=650,
        advance_percentage=20,
        advance_amount=130,
        remaining_amount=520,
        status="advance_paid",
        notes="Tractor ploughing 2 acres.",
    )
    # Pending booking request for Venkataiah to accept/reject
    b_pending = models.Booking(
        farmer_id=farmer1.id,
        target_type="team",
        team_id=team1.id,
        skill_id=skill_map["weed_removal"].id,
        work_date=d2,
        work_time="07:00 AM",
        workers_required=6,
        village="Vuyyuru",
        mandal="Vuyyuru",
        district="Krishna",
        farm_lat=16.365,
        farm_lng=80.845,
        exact_location_shared=False,
        exact_address="Survey No. 42, Canal Bund Road, Vuyyuru",
        daily_wage_per_worker=500,
        total_estimated_wage=3000,
        advance_percentage=20,
        advance_amount=600,
        remaining_amount=2400,
        status="pending",
        notes="Weed removal in paddy nursery.",
    )
    db.add_all([b_completed, b_upcoming, b_pending])
    db.flush()

    db.add_all(
        [
            models.Payment(
                booking_id=b_completed.id,
                payer_user_id=u_farmer1.id,
                payee_user_id=u_leader1.id,
                payment_type="advance",
                amount=1000,
                method="upi",
                upi_ref="UPI-4091827361",
                status="confirmed",
                notes="20% advance payment via UPI",
            ),
            models.Payment(
                booking_id=b_completed.id,
                payer_user_id=u_farmer1.id,
                payee_user_id=u_leader1.id,
                payment_type="final",
                amount=4000,
                method="upi",
                upi_ref="UPI-4091998812",
                status="confirmed",
                notes="Final wage settlement via UPI",
            ),
            models.Payment(
                booking_id=b_upcoming.id,
                payer_user_id=u_farmer2.id,
                payee_user_id=u_w1.id,
                payment_type="advance",
                amount=130,
                method="upi",
                upi_ref="UPI-4092001122",
                status="confirmed",
                notes="20% advance payment via UPI",
            ),
        ]
    )

    db.add(
        models.Review(
            booking_id=b_completed.id,
            reviewer_user_id=u_farmer1.id,
            target_type="team",
            team_id=team1.id,
            punctuality=5,
            quality=5,
            behaviour=5,
            coordination=4,
            overall=4.8,
            comment="Completed the harvesting work on time. Very cooperative team.",
            is_verified_booking=True,
        )
    )

    # 7. Urgent Work Requirement (Section 5B)
    db.add(
        models.UrgentRequest(
            farmer_id=farmer1.id,
            skill_id=skill_map["harvesting"].id,
            workers_required=8,
            work_date=d1,
            work_time="07:00 AM",
            radius_km=10,
            wage_per_worker=550,
            village="Vuyyuru",
            mandal="Vuyyuru",
            district="Krishna",
            lat=16.365,
            lng=80.845,
            notes="Urgent paddy harvesting before forecasted rain tomorrow evening!",
            status="open",
        )
    )

    # 8. Notifications & Sample Complaint
    db.add_all(
        [
            models.Notification(
                user_id=u_leader1.id,
                type="booking_request",
                title_en="New Booking Request",
                title_te="కొత్త పని బుకింగ్ అభ్యర్థన",
                message_en=f"Raju Garu requested 6 workers for Weed Removal on {d2}.",
                message_te=f"రాజు గారు {d2}న కలుపు తీత కోసం 6 మంది కూలీలను అభ్యర్థించారు.",
                related_booking_id=b_pending.id,
            ),
            models.Notification(
                user_id=u_w2.id,
                type="urgent_work",
                title_en="Urgent Work within 10 km",
                title_te="10 కి.మీ లోపు తక్షణ పని అవకాశం",
                message_en=f"Need 8 workers for Harvesting tomorrow 7:00 AM in Vuyyuru (₹550/day).",
                message_te="వుయ్యూరులో రేపు ఉదయం 7 గంటలకు వరి కోత కోసం 8 మంది కూలీలు కావాలి (₹550/రోజు).",
            ),
            models.Notification(
                user_id=u_farmer1.id,
                type="payment_received",
                title_en="Booking Completed & Reviewed",
                title_te="బుకింగ్ పూర్తయింది & రివ్యూ నమోదైంది",
                message_en="Your ₹5,000 wage settlement with Sri Lakshmi Labour Team is recorded.",
                message_te="శ్రీ లక్ష్మి లేబర్ టీమ్‌కు ₹5,000 వేతన చెల్లింపు నమోదైంది.",
                related_booking_id=b_completed.id,
            ),
        ]
    )

    db.add(
        models.Complaint(
            reporter_user_id=u_farmer2.id,
            against_user_id=u_leader3.id,
            category="Profile Verification",
            description="Requesting village coordinator verification check for new team registration in Kankipadu.",
            status="investigating",
            admin_notes="Scheduled phone + village check with Kankipadu panchayat.",
        )
    )

    db.commit()

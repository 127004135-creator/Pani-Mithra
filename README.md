# Pani Mitra (పని మిత్రుడు) — Rural Workforce Booking & Employment Platform

> **"పని కోసం వెతకక్కర్లేదు… పని మీ దగ్గరకే!"**  
> *Find work. Book workers. Build opportunities.*

Pani Mitra connects rural farmers, labour teams, and independent daily-wage workers through an accessible, bilingual (**Telugu + English**) mobile-first web application and admin dashboard backed by FastAPI + SQLAlchemy.

## Implemented Modules

1. **Worker & Team Registration + OTP Auth (`backend/app/routes/auth.py`, `profiles.py`)**
   - Mobile OTP authentication (with WebOTP support + 1-tap demo role switcher for pilot testing).
   - Separate storage of `Teams` and `Team_Members` so any worker can also register and work independently.
2. **Skill-Based Worker Classification (`backend/app/seed.py`)**
   - All 12 agricultural & rural skills (Harvesting, Weed Removal, Plantation, Tractor Driving, Irrigation, Spraying, Ploughing, Fertilizer Application, Loading & Unloading, Construction Labour, Electrician & Plumbing, General Farm Maintenance) with multi-skill support.
3. **Calendar & Double-Booking Prevention (`backend/app/routes/availability.py`, `services/booking_service.py`)**
   - 14-day availability calendar supporting full, unavailable, and **partial team booking** (e.g., 8 of 15 members available).
   - Atomic slot locking when a booking is accepted; automatic slot release on cancellation.
4. **Nearby Discovery & OpenStreetMap (`backend/app/routes/discovery.py`, `frontend/src/components/NearbyMap.tsx`)**
   - Distance filters (`5 km`, `10 km`, `20 km`, `30 km`), Haversine distance calculation, approximate location privacy before acceptance, and **Fair Opportunity Distribution** scoring so new workers remain discoverable.
5. **Advance Payment & Wage Management (`backend/app/routes/bookings.py`)**
   - Automated 20% UPI advance & 80% remaining wage calculation, payment history, and cancellation refund records.
6. **Verified Ratings & Reviews**
   - 4-dimension ratings (Punctuality, Quality, Behaviour, Coordination) restricted strictly to completed, verified bookings.
7. **Urgent Work, Voice Search, Notifications & Worker Welfare**
   - Urgent Work broadcast within radius; Telugu/English voice-to-work parsing; bilingual notifications; worker earnings & days-employed dashboard; grievance reporting.
8. **Admin Dashboard (`frontend/src/components/AdminDashboard.tsx`)**
   - Village-wise pilot statistics, user verification/moderation, live bookings monitor, and dispute/complaint resolution.

## Quick Start (Windows PowerShell)

### 1. Start the FastAPI Backend
```powershell
cd C:\Users\adity\.gemini\antigravity\scratch\pani-mitra\backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

### 2. Start the React + Vite Frontend
```powershell
cd C:\Users\adity\.gemini\antigravity\scratch\pani-mitra\frontend
npm run dev
```

Open `http://localhost:5173` in your browser (or mobile viewport in DevTools).

## Running Backend Tests
```powershell
cd C:\Users\adity\.gemini\antigravity\scratch\pani-mitra\backend
.\.venv\Scripts\python.exe -m pytest -v
```

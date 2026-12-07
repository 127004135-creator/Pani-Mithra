"""FastAPI entrypoint for the Pani Mitra rural workforce platform."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import Base, SessionLocal, engine
from .routes import admin, auth, availability, bookings, discovery, profiles
from .seed import seed_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="Pani Mitra API",
    description="Rural Workforce Booking & Employment Platform connecting Farmers, Labour Teams, and Independent Daily-Wage Workers.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(discovery.router)
app.include_router(profiles.router)
app.include_router(availability.router)
app.include_router(bookings.router)
app.include_router(admin.router)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "app": "Pani Mitra", "tagline_te": "పని కోసం వెతకక్కర్లేదు… పని మీ దగ్గరకే!"}

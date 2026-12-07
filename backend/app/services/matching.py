"""Geospatial distance, privacy masking, and fair-opportunity ranking."""

import math
from typing import Optional, Tuple


def haversine_km(
    lat1: Optional[float],
    lng1: Optional[float],
    lat2: Optional[float],
    lng2: Optional[float],
) -> Optional[float]:
    """Calculate great-circle distance in kilometers between two coordinates."""
    if lat1 is None or lng1 is None or lat2 is None or lng2 is None:
        return None
    r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(r * c, 1)


def approx_coords(lat: Optional[float], lng: Optional[float]) -> Tuple[Optional[float], Optional[float]]:
    """Return village-level approximate coordinates (~1.1 km) before booking consent."""
    if lat is None or lng is None:
        return None, None
    return round(lat, 2), round(lng, 2)


def mask_phone(phone: str) -> str:
    """Protect phone privacy before a booking is accepted."""
    if len(phone) <= 4:
        return "****"
    return f"{phone[:4]}****{phone[-2:]}"


def compute_fair_score(
    *,
    skill_matched: bool,
    available_slots: int,
    workers_required: int,
    distance_km: Optional[float],
    avg_rating: float,
    total_reviews: int,
    is_verified: bool,
) -> float:
    """Compute a balanced recommendation score (Section 5F).

    Prevents a winner-take-all bias by combining relevance, proximity,
    verified reliability, and a newcomer visibility boost.
    """
    score = 0.0
    if skill_matched:
        score += 30.0
    if available_slots >= workers_required:
        score += 25.0
    elif available_slots > 0:
        score += 10.0

    if distance_km is not None:
        score += max(0.0, 20.0 - min(distance_km, 30.0) * 0.65)
    else:
        score += 10.0

    if total_reviews > 0:
        score += (avg_rating / 5.0) * 15.0
    else:
        # Fair opportunity boost for newly registered workers without reviews yet
        score += 12.0

    if is_verified:
        score += 10.0

    return round(score, 1)


from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session

from fastapi import Query
from sqlalchemy import func
from models import User, Trip, Route, Booking
from seed_data import DESK_NOW

from db import get_db
from models import User
from schemas import (
    HealthResponse,
    RegisterRequest,
    LoginRequest,
    TokenResponse,
    UserResponse,
    TripPageResponse,
    TripResponse
)
from security import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user
)

app = FastAPI(title="SeatDesk API")


def get_trip_details(trip: Trip, db: Session):
    booked_seats = db.query(
        func.coalesce(func.sum(Booking.seats), 0)
    ).filter(
        Booking.trip_id == trip.id,
        Booking.status != "cancelled"
    ).scalar()

    seats_left = trip.total_seats - booked_seats

    return {
        "id": trip.id,
        "origin": trip.route.origin,
        "destination": trip.route.destination,
        "operator": trip.operator,
        "departure_at": trip.departure_at,
        "bus_type": trip.bus_type,
        "fare_inr": trip.fare_inr,
        "seats_left": seats_left
    }



# --------------------------------------------------
# 1. HEALTH CHECK
# --------------------------------------------------

@app.get("/health", response_model=HealthResponse)
def health_check():
    return {"status": "ok"}


# --------------------------------------------------
# 2. USER REGISTRATION
# --------------------------------------------------

@app.post(
    "/auth/register",
    response_model=TokenResponse,
    status_code=201
)
def register(
    request: RegisterRequest,
    db: Session = Depends(get_db)
):
    # bcrypt supports a maximum of 72 password bytes
    if len(request.password.encode("utf-8")) > 72:
        raise HTTPException(
            status_code=422,
            detail="Password cannot exceed 72 bytes"
        )

    # Check whether email already exists
    existing_user = db.query(User).filter(
        User.email == request.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    # Hash password
    password_hash = hash_password(request.password)

    # New registrations must always be passengers
    new_user = User(
        email=request.email,
        password_hash=password_hash,
        full_name=request.full_name,
        role="passenger"
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    # Generate JWT
    token = create_access_token(new_user)

    return {
        "access_token": token,
        "token_type": "bearer"
    }


# --------------------------------------------------
# 3. USER LOGIN
# --------------------------------------------------

@app.post("/auth/login", response_model=TokenResponse)
def login(
    request: LoginRequest,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.email == request.email
    ).first()

    # Same error for unknown email and incorrect password
    if user is None or not verify_password(
        request.password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Wrong email or password"
        )

    token = create_access_token(user)

    return {
        "access_token": token,
        "token_type": "bearer"
    }


# --------------------------------------------------
# 4. CURRENT LOGGED-IN USER
# --------------------------------------------------

@app.get("/auth/me", response_model=UserResponse)
def get_me(
    current_user: User = Depends(get_current_user)
):
    return current_user



@app.get("/trips", response_model=TripPageResponse)
def get_trips(
    origin: str | None = None,
    destination: str | None = None,
    bus_type: str | None = None,
    max_fare: int | None = Query(default=None, gt=0),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db)
):
    query = db.query(Trip).join(Route)

    # Only future trips
    query = query.filter(
        Trip.departure_at >= DESK_NOW
    )

    # Origin filter
    if origin:
        query = query.filter(
            func.lower(Route.origin) == origin.lower()
        )

    # Destination filter
    if destination:
        query = query.filter(
            func.lower(Route.destination) == destination.lower()
        )

    # Bus type filter
    if bus_type:
        query = query.filter(
            func.lower(Trip.bus_type) == bus_type.lower()
        )

    # Maximum fare filter
    if max_fare is not None:
        query = query.filter(
            Trip.fare_inr <= max_fare
        )

    # Total matching trips before pagination
    total = query.count()

    # Sort and paginate
    trips = (
        query.order_by(Trip.id.asc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    items = [
        get_trip_details(trip, db)
        for trip in trips
    ]

    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit
    }


@app.get("/trips/{trip_id}", response_model=TripResponse)
def get_trip_by_id(
    trip_id: int,
    db: Session = Depends(get_db)
):
    trip = db.query(Trip).filter(Trip.id == trip_id).first()

    if trip is None:
        raise HTTPException(
            status_code=404,
            detail="Trip not found"
        )

    return get_trip_details(trip, db)
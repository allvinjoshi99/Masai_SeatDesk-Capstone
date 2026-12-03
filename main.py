import time
from datetime import datetime
from fastapi import FastAPI, Depends, HTTPException, Query, Request, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func,case
from models import User, Trip, Route, Booking, Ledger
from seed_data import DESK_NOW
from algo import merge_sorted
from llm_client import extract_trip_query
from advisories import ADVISORIES
from mock_llm import mock_embed
from algo import cosine_similarity

from db import get_db
from schemas import (
    HealthResponse,
    RegisterRequest,
    LoginRequest,
    TokenResponse,
    UserResponse,
    TripPageResponse,
    TripResponse,
    BookingCreateRequest,
    BookingResponse,
    BookingPageResponse,
    BookingStatusRequest,
    CancellationResponse,
    OperatorSummaryResponse,
    ReleaseStaleHoldsResponse,
    TripQuery,
    TripSearchRequest,
    TripSearchResponse,
    TimetableTripResponse
)
from security import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
    require_role
)

app = FastAPI(title="SeatDesk API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

@app.middleware("http")
async def process_time_middleware(
    request: Request,
    call_next
):
    start_time = time.perf_counter()

    response = await call_next(request)

    process_time = time.perf_counter() - start_time

    response.headers["X-Process-Time"] = str(process_time)

    print(
        f"{request.method} {request.url.path} "
        f"- {response.status_code} "
        f"- {process_time:.6f}s"
    )

    return response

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

def hours_until(departure_at: str, current_time: str):
    departure = datetime.strptime(
        departure_at, "%Y-%m-%d %H:%M:%S"
    )

    now = datetime.strptime(
        current_time, "%Y-%m-%d %H:%M:%S"
    )

    return (departure - now).total_seconds() / 3600

def write_notification(booking_id: int):
    with open("notifications.log", "a") as file:
        file.write(
            f"booking {booking_id}: Booking created successfully\n"
        )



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

    # Check bcrypt's maximum password length
    if len(request.password.encode("utf-8")) > 72:
        raise HTTPException(
            status_code=401,
            detail="Wrong email or password"
        )

    # Same error for unknown email and incorrect password
    if user is None or not verify_password(
        request.password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Wrong email or password"
        )

    # Generate JWT token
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

# --------------------------------------------------
# AI TRIP SEARCH
# --------------------------------------------------

@app.post("/ai/search", response_model=TripSearchResponse)
def ai_trip_search(
    request: TripSearchRequest,
    db: Session = Depends(get_db)
):
    # Step 1: Extract structured filters from natural language
    try:
        parsed = extract_trip_query(request.query)
    except ValueError:
        raise HTTPException(
            status_code=502,
            detail="Unable to understand the trip request"
        )

    # Step 2: Start with future trips
    query = db.query(Trip).join(Route).filter(
        Trip.departure_at >= DESK_NOW
    )

    # Step 3: Apply origin filter
    if parsed.origin:
        query = query.filter(
            func.lower(Route.origin) == parsed.origin.lower()
        )

    # Step 4: Apply destination filter
    if parsed.destination:
        query = query.filter(
            func.lower(Route.destination) == parsed.destination.lower()
        )

    # Step 5: Apply maximum fare filter
    if parsed.max_fare_inr is not None:
        query = query.filter(
            Trip.fare_inr <= parsed.max_fare_inr
        )

    # Step 6: Apply bus type filter
    if parsed.bus_type:
        query = query.filter(
            func.lower(Trip.bus_type) == parsed.bus_type.lower()
        )

    # Step 7: Get total matching trips
    total = query.count()

    # Step 8: Return first five trips sorted by ID
    trips = query.order_by(
        Trip.id.asc()
    ).limit(5).all()

    results = [
        get_trip_details(trip, db)
        for trip in trips
    ]

    return {
        "parsed": parsed.model_dump(),
        "total": total,
        "trips": results
    }


# POLICY SEARCH
@app.get("/advisories/search")
def search_advisories(
    q: str = Query(..., min_length=3),
    top_k: int = Query(default=3, ge=1, le=8)
):
    query_embedding = mock_embed(q)

    results = []

    for advisory in ADVISORIES:
        document_text = advisory["title"] + " " + advisory["text"]
        document_embedding = mock_embed(document_text)

        score = cosine_similarity(
            query_embedding,
            document_embedding
        )

        results.append({
            "id": advisory["id"],
            "title": advisory["title"],
            "score": round(score, 4)
        })

    results.sort(key=lambda item: (-item["score"], item["id"]))

    return results[:top_k]


# --------------------------------------------------
# PART C2 - COMBINED OPERATOR TIMETABLE
# --------------------------------------------------

@app.get("/routes/{route_id}/timetable",
    response_model=list[TimetableTripResponse],
)
def get_combined_timetable(
    route_id: int,
    operator_a: str = Query(...),
    operator_b: str = Query(...),
    db: Session = Depends(get_db)
):
    # Check whether route exists
    route = db.query(Route).filter(
        Route.id == route_id
    ).first()

    if route is None:
        raise HTTPException(
            status_code=404,
            detail="Route not found"
        )

    # Get upcoming trips for operator A
    trips_a = db.query(Trip).filter(
        Trip.route_id == route_id,
        Trip.operator == operator_a,
        Trip.departure_at >= DESK_NOW
    ).order_by(
        Trip.departure_at.asc()
    ).all()

    # Get upcoming trips for operator B
    trips_b = db.query(Trip).filter(
        Trip.route_id == route_id,
        Trip.operator == operator_b,
        Trip.departure_at >= DESK_NOW
    ).order_by(
        Trip.departure_at.asc()
    ).all()

    # Merge both sorted lists using C1 algorithm
    combined = merge_sorted(
        trips_a,
        trips_b,
        key=lambda trip: trip.departure_at
    )

    # Prepare response
    return [
        {
            "trip_id": trip.id,
            "operator": trip.operator,
            "departure_at": trip.departure_at
        }
        for trip in combined
    ]

# --------------------------------------------------
# 5. CREATE BOOKING
# --------------------------------------------------

@app.post(
    "/bookings",
    response_model=BookingResponse,
    status_code=201
)
def create_booking(
    request: BookingCreateRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("passenger"))
):
    # Check whether trip exists
    trip = db.query(Trip).filter(
        Trip.id == request.trip_id
    ).first()

    if trip is None:
        raise HTTPException(
            status_code=404,
            detail="Trip not found"
        )

    # Check whether trip has already departed
    if trip.departure_at < DESK_NOW:
        raise HTTPException(
            status_code=400,
            detail="Cannot book a departed trip"
        )

    # Calculate available seats
    trip_details = get_trip_details(trip, db)
    seats_left = trip_details["seats_left"]

    if request.seats > seats_left:
        raise HTTPException(
            status_code=400,
            detail=f"Only {seats_left} seats are left"
        )

    # Calculate booking amount on the server
    amount = request.seats * trip.fare_inr

    # Create booking
    new_booking = Booking(
        trip_id=trip.id,
        passenger_id=current_user.id,
        seats=request.seats,
        amount_inr=amount,
        status="held",
        created_at=DESK_NOW
    )

    db.add(new_booking)
    db.commit()
    db.refresh(new_booking)

    # Run notification after the response
    background_tasks.add_task(
        write_notification,
        new_booking.id
    )

    return new_booking

# --------------------------------------------------
# 6. GET BOOKINGS
# --------------------------------------------------

@app.get("/bookings", response_model=BookingPageResponse)
def get_bookings(
    status: str | None = None,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_role("passenger", "operator")
    )
):
    query = db.query(Booking)

    # Passengers can see only their own bookings
    if current_user.role == "passenger":
        query = query.filter(
            Booking.passenger_id == current_user.id
        )

    # Optional booking status filter
    if status:
        query = query.filter(
            Booking.status == status
        )

    # Total records before pagination
    total = query.count()

    # Sort and paginate
    bookings = (
        query.order_by(Booking.id.asc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    return {
        "items": bookings,
        "total": total,
        "page": page,
        "limit": limit
    }

# --------------------------------------------------
# 7. PAY FOR BOOKING
# --------------------------------------------------

@app.post(
    "/bookings/{booking_id}/pay",
    response_model=BookingResponse
)
def pay_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("passenger"))
):
    # Find booking
    booking = db.query(Booking).filter(
        Booking.id == booking_id
    ).first()

    if booking is None:
        raise HTTPException(
            status_code=404,
            detail="Booking not found"
        )

    # Verify booking ownership
    if booking.passenger_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot pay for another passenger's booking"
        )

    # Only held bookings can be paid
    if booking.status != "held":
        raise HTTPException(
            status_code=400,
            detail="Only held bookings can be paid"
        )

    # Confirm booking
    booking.status = "confirmed"

    # Add payment entry to ledger
    ledger_entry = Ledger(
        booking_id=booking.id,
        entry_type="charge",
        amount_inr=booking.amount_inr
    )

    db.add(ledger_entry)
    db.commit()
    db.refresh(booking)

    return booking

# --------------------------------------------------
# 8. UPDATE BOOKING STATUS
# --------------------------------------------------

@app.patch(
    "/bookings/{booking_id}/status",
    response_model=BookingResponse
)
def update_booking_status(
    booking_id: int,
    request: BookingStatusRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_role("operator", "conductor")
    )
):
    # Find booking
    booking = db.query(Booking).filter(
        Booking.id == booking_id
    ).first()

    if booking is None:
        raise HTTPException(
            status_code=404,
            detail="Booking not found"
        )

    # Validate allowed status transitions
    if (
        booking.status == "confirmed"
        and request.status == "boarded"
    ):
        booking.status = "boarded"

    elif (
        booking.status == "boarded"
        and request.status == "completed"
    ):
        booking.status = "completed"

    else:
        raise HTTPException(
            status_code=400,
            detail="Invalid booking status transition"
        )

    db.commit()
    db.refresh(booking)

    return booking

# --------------------------------------------------
# 9. CANCEL BOOKING
# --------------------------------------------------

@app.post(
    "/bookings/{booking_id}/cancel",
    response_model=CancellationResponse
)
def cancel_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("passenger"))
):
    # Find booking
    booking = db.query(Booking).filter(
        Booking.id == booking_id
    ).first()

    if booking is None:
        raise HTTPException(
            status_code=404,
            detail="Booking not found"
        )

    # Verify ownership
    if booking.passenger_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot cancel another passenger's booking"
        )

    # Only held and confirmed bookings can be cancelled
    if booking.status not in ["held", "confirmed"]:
        raise HTTPException(
            status_code=400,
            detail="Booking cannot be cancelled"
        )

    refund_amount = 0

    # Calculate refund only for confirmed bookings
    if booking.status == "confirmed":
        departure_time = booking.trip.departure_at

        remaining_hours = hours_until(
            departure_time,
            DESK_NOW
        )

        if remaining_hours >= 24:
            refund_percentage = 90
        elif remaining_hours >= 12:
            refund_percentage = 50
        else:
            refund_percentage = 0

        refund_amount = (
            booking.amount_inr * refund_percentage // 100
        )

    # Cancel booking
    booking.status = "cancelled"

    # Add refund ledger entry only when refund is positive
    if refund_amount > 0:
        refund_entry = Ledger(
            booking_id=booking.id,
            entry_type="refund",
            amount_inr=refund_amount
        )

        db.add(refund_entry)

    db.commit()

    return {
        "id": booking.id,
        "status": booking.status,
        "refund_inr": refund_amount
    }

# --------------------------------------------------
# 10. OPERATOR SUMMARY
# --------------------------------------------------

@app.get(
    "/operator/summary",
    response_model=OperatorSummaryResponse
)
def operator_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("operator"))
):
    # Calculate total revenue: charges minus refunds
    revenue = db.query(
        func.coalesce(
            func.sum(
                case(
                    (Ledger.entry_type == "charge", Ledger.amount_inr),
                    (Ledger.entry_type == "refund", -Ledger.amount_inr),
                    else_=0
                )
            ),
            0
        )
    ).scalar()

    # Count bookings grouped by status
    status_counts = db.query(
        Booking.status,
        func.count(Booking.id)
    ).group_by(
        Booking.status
    ).all()

    bookings_by_status = {
        status: count
        for status, count in status_counts
    }

    # Find the busiest route by booked seats
    busiest = (
        db.query(
            Route.id,
            Route.origin,
            Route.destination,
            func.sum(Booking.seats).label("total_seats")
        )
        .join(Trip, Trip.route_id == Route.id)
        .join(Booking, Booking.trip_id == Trip.id)
        .filter(Booking.status != "cancelled")
        .group_by(
            Route.id,
            Route.origin,
            Route.destination
        )
        .order_by(
            func.sum(Booking.seats).desc(),
            Route.id.asc()
        )
        .first()
    )

    if busiest:
        busiest_route = (
            f"{busiest.origin} to {busiest.destination}"
        )
        busiest_route_seats = busiest.total_seats
    else:
        busiest_route = None
        busiest_route_seats = 0

    return {
        "revenue_inr": revenue,
        "bookings_by_status": bookings_by_status,
        "busiest_route": busiest_route,
        "busiest_route_seats": busiest_route_seats
    }

# --------------------------------------------------
# 11. RELEASE STALE HOLDS
# --------------------------------------------------

@app.post(
    "/operator/release-stale-holds",
    response_model=ReleaseStaleHoldsResponse
)
def release_stale_holds(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("operator"))
):
    # Find all held bookings
    held_bookings = db.query(Booking).filter(
        Booking.status == "held"
    ).all()

    released_ids = []

    for booking in held_bookings:

        # Calculate how long the booking has been held
        held_minutes = hours_until(
            DESK_NOW,
            booking.created_at
        ) * 60

        # Release only bookings older than 15 minutes
        if held_minutes > 15:
            booking.status = "cancelled"
            released_ids.append(booking.id)

    # Save all changes
    db.commit()

    return {
        "released": len(released_ids),
        "booking_ids": released_ids
    }


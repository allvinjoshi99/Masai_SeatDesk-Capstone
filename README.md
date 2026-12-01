# Masai_SeatDesk-Capstone
Intercity Bus Booking System using FastAPI, SQLAlchemy, SQLite, Algorithms and JavaScript

## Part A – Database and SQL Reports

### 1. Seed Data Loading

Run the seed loader:

```bash
python load_seed.py
```

Expected output:

```text
loaded: users=20 routes=10 trips=50 bookings=110 ledger=102
```

**Verification:** Executed twice, including against an existing database. Both executions produced the expected output.

### 2. Database Schema

The database contains the following tables:

- users
- routes
- trips
- bookings
- ledger

All columns, data types, primary keys, foreign keys, and constraints follow the assignment schema.

Passwords are stored as bcrypt hashes. No plain-text passwords are stored in the database or committed to the repository.

### 3. SQL Reports (R1–R5)

SQL queries are available in `sql/reports.sql`.

#### R1 – Route-wise Booking Report

**Output:**

| origin    | destination | bookings | seats | amount_inr |
| --------- | ----------- | -------- | ----- | ---------- |
| Bengaluru | Chennai     | 6        | 24    | 16440      |
| Chennai   | Bengaluru   | 9        | 21    | 12230      |
| Bengaluru | Hyderabad   | 11       | 27    | 33070      |
| Hyderabad | Bengaluru   | 7        | 21    | 27900      |
| Pune      | Mumbai      | 8        | 21    | 6620       |
| Mumbai    | Pune        | 10       | 29    | 9730       |
| Mumbai    | Goa         | 7        | 17    | 15450      |
| Goa       | Mumbai      | 16       | 38    | 37440      |
| Pune      | Goa         | 8        | 24    | 22100      |
| Hyderabad | Pune        | 10       | 18    | 14220      |

#### R2 – Bus Type Revenue Report

**Output:**

| bus_type   | amount_inr |
| ---------- | ---------- |
| AC Seater  | 67750      |
| AC Sleeper | 70000      |

#### R3 – Trips Without Bookings

**Output:**

| id | origin    | destination | bookings |
| -- | --------- | ----------- | -------- |
| 13 | Bengaluru | Hyderabad   | 0        |
| 17 | Hyderabad | Bengaluru   | 0        |
| 20 | Hyderabad | Bengaluru   | 0        |
| 50 | Hyderabad | Pune        | 0        |

#### R4 – Held Bookings Before the Cut-off

**Output:**

| id  | created_at          |
| --- | ------------------- |
| 8   | 2026-12-01 08:40:00 |
| 11  | 2026-12-01 08:02:00 |
| 14  | 2026-12-01 08:34:00 |
| 25  | 2026-12-01 08:02:00 |
| 28  | 2026-12-01 08:07:00 |
| 58  | 2026-12-01 08:41:00 |
| 63  | 2026-12-01 08:44:00 |
| 78  | 2026-12-01 08:29:00 |
| 104 | 2026-12-01 08:36:00 |
| 105 | 2026-12-01 08:09:00 |
| 106 | 2026-12-01 08:20:00 |
| 107 | 2026-12-01 08:21:00 |

#### R5 – Ledger Summary

**Output:**

| entry_type | entries | amount_inr |
| ---------- | ------- | ---------- |
| charge     | 90      | 195670     |
| refund     | 12      | 12965      |

### 4. R3 Interpretation

The R3 query uses a LEFT JOIN to include trips even when they have no bookings.

- INNER JOIN returns 46 trips because trips without matching bookings are excluded.
- LEFT JOIN returns all 50 trips.
- COUNT(*) returns 1 for each unmatched trip because the LEFT JOIN produces a NULL-extended row.
- COUNT(b.id) returns 0 for trips without bookings because the booking ID is NULL.

Therefore, the correct query uses COUNT(b.id) = 0 to identify trips without bookings.

# Part B – FastAPI Backend and API Implementation

## 1. Overview

Part B implements the SeatDesk backend using FastAPI, SQLAlchemy and JWT authentication.

The application provides REST APIs for:

- User registration and authentication.
- Trip listing, filtering and pagination.
- Passenger booking creation.
- Booking payment and cancellation.
- Refund calculation.
- Booking status management.
- Operator booking management.
- Revenue and booking summaries.
- Stale booking hold release.

SQLite is the default database. PostgreSQL can also be configured through environment variables.

## 2. Technologies Used

- Python 3.11+
- FastAPI
- Uvicorn
- SQLAlchemy 2.x
- Pydantic v2
- SQLite
- PostgreSQL (optional)
- PyJWT
- bcrypt
- python-dotenv
- HTTPBearer

## 3. Project Structure

```text
MiniProject/
├── sql/
│   └── reports.sql
├── models.py
├── db.py
├── load_seed.py
├── seed_data.py
├── seed.json
├── schemas.py
├── security.py
├── main.py
├── mock_llm.py
├── advisories.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## 4. Environment Setup

### Step 1 – Create a virtual environment

```bash
python -m venv venv
```

### Step 2 – Activate the virtual environment

Windows:

```bash
venv\Scripts\activate
```

### Step 3 – Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4 – Configure environment variables

Copy `.env.example` to `.env`.

Example configuration:

```dotenv
DATABASE_URL=sqlite:///./seatdesk.db
JWT_SECRET=YOUR-SECRET-KEY-Do-Not-Use-In-Production
JWT_EXPIRE_MINUTES=60
LLM_MODE=MOCK
GEMINI_API_KEY=
```

The default configuration uses SQLite.

The actual `.env` file is excluded from Git. Only the example configuration is committed.

## 5. Database Initialization

Run the seed loader:

```bash
python load_seed.py
```

Expected output:

```text
loaded: users=20 routes=10 trips=50 bookings=110 ledger=102
```

The database must be freshly loaded before executing the reference walkthrough.

For PostgreSQL development, synchronize the database sequences after loading manually assigned seed IDs before creating new records.

## 6. Start the Application

Run:

```bash
uvicorn main:app --port 8000
```

The application runs at:

```text
http://127.0.0.1:8000
```

Swagger API documentation:

```text
http://127.0.0.1:8000/docs
```

All API endpoints can be tested through Swagger UI.

For authenticated endpoints, use the Authorize option and provide the JWT Bearer token.

## 7. Implemented API Endpoints

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | API health check |
| POST | `/auth/register` | Register a new passenger |
| POST | `/auth/login` | Authenticate and generate JWT |
| GET | `/auth/me` | Retrieve authenticated user details |

### Trips

| Method | Endpoint | Description |
|---|---|---|
| GET | `/trips` | List trips with filters and pagination |
| GET | `/trips/{trip_id}` | Retrieve trip details |

### Bookings

| Method | Endpoint | Description |
|---|---|---|
| POST | `/bookings` | Create a booking |
| GET | `/bookings` | Retrieve bookings according to user role |
| POST | `/bookings/{id}/pay` | Pay for a held booking |
| PATCH | `/bookings/{id}/status` | Update booking status |
| POST | `/bookings/{id}/cancel` | Cancel a booking and calculate refund |

### Operator

| Method | Endpoint | Description |
|---|---|---|
| GET | `/operator/summary` | Retrieve operator revenue and booking statistics |
| POST | `/operator/release-stale-holds` | Release stale booking holds |

## 8. Authentication and Authorization

The application uses JWT Bearer authentication.

Supported roles:

- Passenger
- Conductor
- Operator

Role-based permissions are enforced on the backend.

- Passengers can create and manage their own bookings.
- Conductors can update valid booking statuses.
- Operators can view all bookings and access operator-specific operations.

Passwords are stored using bcrypt hashing.

Password hashes are never exposed in API responses.

HTTP status codes:

| Status | Description |
|---|---|
| 200 | Successful request |
| 201 | Resource created |
| 400 | Invalid operation or business rule |
| 401 | Missing or invalid authentication |
| 403 | Insufficient permissions |
| 404 | Resource not found |
| 422 | Request validation error |

## 9. Booking Status Lifecycle

The booking status transitions are:

```text
held
  |
  | Payment successful
  v
confirmed
  |
  | Conductor boards passenger
  v
boarded
  |
  | Conductor completes journey
  v
completed
```

Cancellation is permitted only for held and confirmed bookings.

Completed or already-cancelled bookings cannot be cancelled.

## 10. Cancellation and Refund Calculation

Refund percentage depends on the time remaining before departure.

| Time before departure | Refund |
|---|---:|
| 24 hours or more | 90% |
| 12 hours to less than 24 hours | 50% |
| Less than 12 hours | 0% |

Refund calculation:

```python
refund = amount_inr * percentage // 100
```

Refund ledger entries are created only when the refund amount is greater than zero.

## 11. Middleware and Notifications

The application includes request-processing middleware.

Implemented functionality:

- Measures request processing time.
- Adds the `X-Process-Time` response header.
- Logs one line for every request.

Booking creation also generates a notification log entry.

Example:

```text
booking 111: Booking created successfully
```

The notification log is generated at runtime and excluded from Git.

## 12. CORS Configuration

The application allows exactly one frontend origin:

```text
http://localhost:5500
```

CORS verification:

| Origin | Result |
|---|---|
| `http://localhost:5500` | Allowed |
| `http://evil.test` | Rejected |

Verification results:

- The allowed origin successfully received the `Access-Control-Allow-Origin` response header.
- The unauthorized origin received HTTP 400.
- The unauthorized origin did not receive an `Access-Control-Allow-Origin` header.

---

# 13. Reference Walkthrough – W01 to W28

All 28 reference walkthrough checkpoints were executed in the prescribed order against the seeded database.

The following evidence records the requests, authenticated users, HTTP status codes and important response values.

All demo accounts use the assignment-provided password:

```text
SeatDesk@2026
```

Tokens are omitted because they are generated dynamically and differ between runs.

## Group 1 – Health Check and Authentication (W01–W07)

### W01 – Health Check

**Request**

```http
GET /health
```

**Authentication:** Not required.

**Expected and verified status:** 200 OK

**Response**

```json
{
  "status": "ok"
}
```

### W02 – Login with Incorrect Password

**Request**

```http
POST /auth/login
```

**Request body**

```json
{
  "email": "aarav@mail.test",
  "password": "WrongPassword"
}
```

**Authentication:** Not required.

**Expected and verified status:** 401 Unauthorized

**Response**

```json
{
  "detail": "Wrong email or password"
}
```

### W03 – Retrieve Authenticated User

**User:** Aarav

**Credentials**

```text
Email: aarav@mail.test
Password: SeatDesk@2026
```

**Request**

```http
GET /auth/me
```

**Expected and verified status:** 200 OK

**Important response values**

```json
{
  "id": 5,
  "email": "aarav@mail.test",
  "full_name": "Aarav Rao",
  "role": "passenger"
}
```

The response does not expose the password hash.

### W04 – Access Profile Without Token

**Request**

```http
GET /auth/me
```

**Authentication:** No token.

**Expected and verified status:** 401 Unauthorized

**Response**

```json
{
  "detail": "Could not validate credentials"
}
```

### W05 – Register a New Passenger

**Request**

```http
POST /auth/register
```

**Request body**

```json
{
  "email": "new.user@mail.test",
  "password": "Passw0rd!",
  "full_name": "New User"
}
```

**Authentication:** Not required.

**Expected and verified status:** 201 Created

**Result:** Passenger registration successful and JWT token generated.

### W06 – Register Duplicate Email

**Request**

```http
POST /auth/register
```

**Request body**

```json
{
  "email": "new.user@mail.test",
  "password": "Passw0rd!",
  "full_name": "New User"
}
```

**Expected and verified status:** 400 Bad Request

**Response**

```json
{
  "detail": "Email already registered"
}
```

### W07 – Register with Short Password

**Request**

```http
POST /auth/register
```

**Request body**

```json
{
  "email": "short.user@mail.test",
  "password": "abc123",
  "full_name": "Short User"
}
```

**Expected and verified status:** 422 Unprocessable Entity

**Result:** Pydantic validation rejected the password because it was shorter than the required minimum length.

## Group 2 – Trip Listing, Filtering and Pagination (W08–W14)

### W08 – Default Trip Listing

**Request**

```http
GET /trips
```

**Authentication:** Not required.

**Expected and verified status:** 200 OK

**Important response values**

| Field | Value |
|---|---:|
| Total trips | 40 |
| Page | 1 |
| Limit | 10 |

First-page trip IDs:

```text
2, 3, 4, 5, 7, 8, 9, 10, 12, 13
```

First trip details:

| Field | Value |
|---|---|
| Trip ID | 2 |
| Origin | Bengaluru |
| Destination | Chennai |
| Operator | Highway Kings |
| Departure | 2026-12-01 18:00:00 |
| Bus type | AC Sleeper |
| Fare | ₹920 |
| Seats left | 26 |

The `X-Process-Time` response header was also verified.

### W09 – Filter Trips by Origin and Destination

**Request**

```http
GET /trips?origin=Pune&destination=Goa
```

**Expected and verified status:** 200 OK

**Important response values**

```text
Total trips: 4
Trip IDs: 42, 43, 44, 45
```

### W10 – Filter Trips by Maximum Fare

**Request**

```http
GET /trips?max_fare=600
```

**Expected and verified status:** 200 OK

**Important response values**

```text
Total trips: 12
First-page IDs: 5, 8, 9, 10, 22, 23, 24, 25, 27, 28
```

### W11 – Combined Trip Filters

**Request**

```http
GET /trips?origin=pune&destination=goa&max_fare=800
```

**Expected and verified status:** 200 OK

**Important response values**

```text
Total trips: 2
Trip IDs: 42, 43
```

### W12 – Pagination

**Request**

```http
GET /trips?page=2&limit=15
```

**Expected and verified status:** 200 OK

**Important response values**

```text
Total trips: 40
Page: 2
Limit: 15
```

Page 2 trip IDs:

```text
20, 22, 23, 24, 25, 27, 28, 29, 30, 32, 33, 34, 35, 37, 38
```

### W13 – Invalid Trip Query Parameters

**Test 1**

```http
GET /trips?max_fare=0
```

**Expected and verified status:** 422 Unprocessable Entity

Reason: Maximum fare must be greater than zero.

**Test 2**

```http
GET /trips?limit=51
```

**Expected and verified status:** 422 Unprocessable Entity

Reason: Page limit cannot exceed 50.

### W14 – Retrieve Individual Trip Details

**Test 1**

```http
GET /trips/22
```

**Expected and verified status:** 200 OK

**Important response values**

| Field | Value |
|---|---|
| Trip ID | 22 |
| Origin | Pune |
| Destination | Mumbai |
| Operator | Highway Kings |
| Departure | 2026-12-01 18:00:00 |
| Bus type | AC Seater |
| Fare | ₹280 |
| Seats left | 35 |

**Test 2**

```http
GET /trips/999
```

**Expected and verified status:** 404 Not Found

**Response**

```json
{
  "detail": "Trip not found"
}
```

## Group 3 – Operator Permissions and Stale Holds (W15–W18)

### W15 – Passenger Access to Operator Summary

**User:** Aarav

**Request**

```http
GET /operator/summary
```

**Expected and verified status:** 403 Forbidden

**Response**

```json
{
  "detail": "You do not have permission to perform this action"
}
```

### W16 – Initial Operator Summary

**User:** ops.manager@seatdesk.test

**Request**

```http
GET /operator/summary
```

**Expected and verified status:** 200 OK

**Response values**

```json
{
  "revenue_inr": 182705,
  "bookings_by_status": {
    "confirmed": 62,
    "held": 14,
    "completed": 16,
    "cancelled": 18
  },
  "busiest_route": "Goa to Mumbai",
  "busiest_route_seats": 38
}
```

### W17 – Release Stale Booking Holds

**User:** ops.manager@seatdesk.test

**Request**

```http
POST /operator/release-stale-holds
```

**First call – Expected and verified status:** 200 OK

**Response**

```json
{
  "released": 12,
  "booking_ids": [
    8,
    11,
    14,
    25,
    28,
    58,
    63,
    78,
    104,
    105,
    106,
    107
  ]
}
```

**Second call – Expected and verified status:** 200 OK

**Response**

```json
{
  "released": 0,
  "booking_ids": []
}
```

The second call confirmed that previously released holds were not released again.

### W18 – Operator Summary After Releasing Stale Holds

**User:** ops.manager@seatdesk.test

**Request**

```http
GET /operator/summary
```

**Expected and verified status:** 200 OK

**Response values**

```json
{
  "revenue_inr": 182705,
  "bookings_by_status": {
    "confirmed": 62,
    "held": 2,
    "completed": 16,
    "cancelled": 30
  },
  "busiest_route": "Goa to Mumbai",
  "busiest_route_seats": 34
}
```

Revenue remained unchanged because releasing stale holds does not create ledger entries.

## Group 4 – Booking Creation and Payments (W19–W23)

### W19 – Create a Passenger Booking

**User:** Aarav

**Request**

```http
POST /bookings
```

**Request body**

```json
{
  "trip_id": 22,
  "seats": 3
}
```

**Expected and verified status:** 201 Created

**Response**

```json
{
  "id": 111,
  "trip_id": 22,
  "passenger_id": 5,
  "seats": 3,
  "amount_inr": 840,
  "status": "held",
  "created_at": "2026-12-01 09:00:00"
}
```

Additional verification:

- Trip 22 seats decreased from 35 to 32.
- Notification log contained:

```text
booking 111: Booking created successfully
```

### W20 – Booking Validation and Authorization

**User:** Aarav, except where specified.

**Test 1 – Zero seats**

```http
POST /bookings
```

```json
{
  "trip_id": 22,
  "seats": 0
}
```

Expected and verified: 422 Unprocessable Entity.

**Test 2 – More than six seats**

```http
POST /bookings
```

```json
{
  "trip_id": 22,
  "seats": 7
}
```

Expected and verified: 422 Unprocessable Entity.

**Test 3 – Invalid trip ID**

```http
POST /bookings
```

```json
{
  "trip_id": 999,
  "seats": 1
}
```

Expected and verified: 404 Not Found.

**Test 4 – Departed trip**

```http
POST /bookings
```

```json
{
  "trip_id": 1,
  "seats": 1
}
```

Expected and verified: 400 Bad Request.

**Test 5 – Request without authentication**

```http
POST /bookings
```

Expected and verified: 401 Unauthorized.

**Test 6 – Operator attempts passenger booking**

**User:** ops.manager@seatdesk.test

```http
POST /bookings
```

```json
{
  "trip_id": 22,
  "seats": 1
}
```

Expected and verified: 403 Forbidden.

### W21 – Book All Remaining Seats

**User:** Aarav

**Request**

```http
POST /bookings
```

**Request body**

```json
{
  "trip_id": 15,
  "seats": 6
}
```

The request was executed four times.

**Expected and verified results**

| Booking ID | Trip ID | Seats | Amount | Status |
|---|---:|---:|---:|---|
| 112 | 15 | 6 | ₹8,940 | held |
| 113 | 15 | 6 | ₹8,940 | held |
| 114 | 15 | 6 | ₹8,940 | held |
| 115 | 15 | 6 | ₹8,940 | held |

After four bookings:

```text
Trip ID: 15
Seats left: 0
```

**Fifth booking attempt**

```http
POST /bookings
```

```json
{
  "trip_id": 15,
  "seats": 1
}
```

**Expected and verified status:** 400 Bad Request

**Response**

```json
{
  "detail": "Only 0 seats are left"
}
```

### W22 – Payment and Booking Ownership

**Test 1 – Another passenger attempts payment**

**User:** Diya

```http
POST /bookings/111/pay
```

**Expected and verified status:** 403 Forbidden

**Response**

```json
{
  "detail": "You cannot pay for another passenger's booking"
}
```

**Test 2 – Booking owner pays**

**User:** Aarav

```http
POST /bookings/111/pay
```

**Expected and verified status:** 200 OK

Important response values:

```text
Booking ID: 111
Amount: ₹840
Status: confirmed
```

**Test 3 – Duplicate payment**

**User:** Aarav

```http
POST /bookings/111/pay
```

**Expected and verified status:** 400 Bad Request

**Response**

```json
{
  "detail": "Only held bookings can be paid"
}
```

### W23 – Operator Summary After Payment

**User:** ops.manager@seatdesk.test

**Request**

```http
GET /operator/summary
```

**Expected and verified status:** 200 OK

**Response values**

```json
{
  "revenue_inr": 183545,
  "bookings_by_status": {
    "confirmed": 63,
    "held": 6,
    "completed": 16,
    "cancelled": 30
  },
  "busiest_route": "Bengaluru to Hyderabad",
  "busiest_route_seats": 47
}
```

Revenue increased by ₹840 after booking 111 was paid.

## Group 5 – Booking Lifecycle and Cancellation (W24–W25)

### W24 – Booking Status Lifecycle

**Booking ID:** 111

**Test 1 – Passenger attempts status update**

**User:** Aarav

```http
PATCH /bookings/111/status
```

```json
{
  "status": "boarded"
}
```

Expected and verified: 403 Forbidden.

**Test 2 – Complete before boarding**

**User:** Conductor

```http
PATCH /bookings/111/status
```

```json
{
  "status": "completed"
}
```

Expected: 400 Bad Request because the booking must be boarded first.

**Test 3 – Invalid status value**

**User:** Conductor

```http
PATCH /bookings/111/status
```

```json
{
  "status": "held"
}
```

Expected: 422 Unprocessable Entity.

**Test 4 – Confirmed to boarded**

**User:** Conductor

```http
PATCH /bookings/111/status
```

```json
{
  "status": "boarded"
}
```

Expected and verified: 200 OK.

**Response status value:**

```text
boarded
```

**Test 5 – Boarded again**

**User:** Conductor

```http
PATCH /bookings/111/status
```

```json
{
  "status": "boarded"
}
```

Expected and verified: 400 Bad Request.

**Test 6 – Boarded to completed**

**User:** Conductor

```http
PATCH /bookings/111/status
```

```json
{
  "status": "completed"
}
```

Expected and verified: 200 OK.

**Response status value:**

```text
completed
```

**Test 7 – Completed to boarded**

**User:** Conductor

```http
PATCH /bookings/111/status
```

```json
{
  "status": "boarded"
}
```

Expected and verified: 400 Bad Request.

**Response**

```json
{
  "detail": "Invalid booking status transition"
}
```

**Test 8 – Cancel completed booking**

**User:** Aarav

```http
POST /bookings/111/cancel
```

Expected and verified: 400 Bad Request.

**Response**

```json
{
  "detail": "Booking cannot be cancelled"
}
```

### W25 – Cancellation and Refund Verification

**Test 1 – Dev cancels booking 3**

**User:** dev@mail.test

```http
POST /bookings/3/cancel
```

Expected and verified: 200 OK.

```json
{
  "id": 3,
  "status": "cancelled",
  "refund_inr": 740
}
```

**Test 2 – Ishaan cancels booking 18**

**User:** ishaan@mail.test

```http
POST /bookings/18/cancel
```

Expected and verified: 200 OK.

```json
{
  "id": 18,
  "status": "cancelled",
  "refund_inr": 2034
}
```

**Test 3 – Rohan cancels booking 1**

**User:** rohan@mail.test

```http
POST /bookings/1/cancel
```

Expected and verified: 200 OK.

```json
{
  "id": 1,
  "status": "cancelled",
  "refund_inr": 0
}
```

**Test 4 – Cancel the same booking again**

**User:** rohan@mail.test

```http
POST /bookings/1/cancel
```

Expected and verified: 400 Bad Request.

```json
{
  "detail": "Booking cannot be cancelled"
}
```

**Test 5 – Kabir cancels held booking 6**

**User:** kabir@mail.test

```http
POST /bookings/6/cancel
```

Expected and verified: 200 OK.

```json
{
  "id": 6,
  "status": "cancelled",
  "refund_inr": 0
}
```

No refund ledger entry is created for this zero-refund cancellation.

**Test 6 – Rohan attempts to cancel another passenger's booking**

**User:** rohan@mail.test

```http
POST /bookings/2/cancel
```

Expected and verified: 403 Forbidden.

```json
{
  "detail": "You cannot cancel another passenger's booking"
}
```

## Group 6 – Booking Access and Final Operator Summary (W26–W28)

### W26 – Operator Retrieves Held Bookings

**User:** ops.manager@seatdesk.test

**Request**

```http
GET /bookings?status=held
```

**Expected and verified status:** 200 OK

**Important response values**

```text
Total: 5
Page: 1
Limit: 10
Booking IDs: 38, 112, 113, 114, 115
```

### W27 – Booking Access by User Role

**Test 1 – Passenger retrieves own bookings**

**User:** Aarav

```http
GET /bookings
```

Expected and verified: 200 OK.

```text
Total: 15
Page: 1
Limit: 10
```

First-page booking IDs:

```text
22, 27, 28, 35, 41, 62, 72, 82, 91, 106
```

**Test 2 – Conductor attempts to retrieve bookings**

**User:** conductor.one@seatdesk.test

```http
GET /bookings
```

Expected and verified: 403 Forbidden.

**Response**

```json
{
  "detail": "You do not have permission to perform this action"
}
```

**Test 3 – Operator retrieves all bookings**

**User:** ops.manager@seatdesk.test

```http
GET /bookings
```

Expected and verified: 200 OK.

```text
Total bookings: 115
Page: 1
Limit: 10
```

The operator successfully retrieved the complete booking collection through pagination.

### W28 – Final Operator Summary

**User:** ops.manager@seatdesk.test

**Request**

```http
GET /operator/summary
```

**Expected and verified status:** 200 OK

**Final response**

```json
{
  "revenue_inr": 180771,
  "bookings_by_status": {
    "confirmed": 59,
    "held": 5,
    "completed": 17,
    "cancelled": 34
  },
  "busiest_route": "Bengaluru to Hyderabad",
  "busiest_route_seats": 45
}
```

Final summary verification:

| Field | Expected value | Verified value |
|---|---:|---:|
| Revenue | ₹180,771 | ₹180,771 |
| Confirmed | 59 | 59 |
| Held | 5 | 5 |
| Completed | 17 | 17 |
| Cancelled | 34 | 34 |
| Busiest route | Bengaluru to Hyderabad | Bengaluru to Hyderabad |
| Busiest route seats | 45 | 45 |

---

## 14. Final Part B Verification

All 28 reference walkthrough checkpoints (W01–W28) were executed in the prescribed order against the seeded database.

The following functionality was verified:

- Health check and authentication.
- Passenger registration and duplicate email validation.
- JWT authentication and authorization.
- Trip listing, filtering and pagination.
- Input validation and error handling.
- Role-based access restrictions.
- Booking creation and seat availability.
- Payment and booking ownership validation.
- Booking status lifecycle.
- Cancellation and refund calculation.
- Stale booking hold release.
- Operator revenue and booking summaries.
- Request-processing middleware.
- CORS restrictions.
- Background notification logging.

**Part B implementation and walkthrough verification completed.**


# Part C – Algorithms Toolkit and Assistant Layer

## C1. Algorithms Toolkit (`algo.py`)

The algorithms are implemented in plain Python using the standard library.

| Function | Description | Time complexity |
|---|---|---|
| `merge_sorted(a, b, key=lambda x: x)` | Merges two already-sorted lists using two pointers. Equal keys preserve the element from list `a` first. | O(n + m) |
| `second_highest_fare(fares)` | Finds the second-highest distinct fare in one pass. Returns `None` if it does not exist. | O(n) |
| `duplicate_bookings(bookings)` | Counts `(passenger_id, trip_id)` pairs and returns duplicated pairs in sorted order. | O(n + d log d), where `d` is the number of distinct pairs |
| `pairs_for_budget_nested(fares, budget)` | Finds all index pairs `(i, j)` where `i < j` and the two fares sum to the budget, using nested loops. | O(n²) |
| `pairs_for_budget_hashed(fares, budget)` | Uses a dictionary of previously seen fares to find complementary values in one pass; sorts the resulting index pairs. | O(n + p log p), where `p` is the number of matching pairs |

### C1 Verification

The implementation was tested against the supplied seed data.

- Second-highest distinct fare: `1500`
- Duplicate booking pairs: `[(6, 15), (15, 48), (18, 47), (20, 43)]`

For 50 fares, the budget-pair checkpoints produced:

| Budget | Matching index pairs | Nested comparisons | Hashed lookups |
|---|---|---:|---:|
| 1000 | `[(0, 25), (2, 24), (23, 42), (27, 42)]` | 1225 | 50 |
| 1500 | `[(0, 34), (2, 33), (17, 29), (20, 30), (20, 43), (25, 40), (35, 45), (35, 47), (42, 44), (45, 46), (46, 47)]` | 1225 | 50 |

The nested implementation checks every possible pair, so its comparison count is `n(n-1)/2` (1225 for 50 fares). The hashed implementation performs one complementary-fare dictionary lookup per input fare, so the reported lookup count is 50 and does not grow quadratically with the list length.

## C2. Combined Operator Timetable API

### Endpoint

```http
GET /routes/{route_id}/timetable?operator_a={operator_a}&operator_b={operator_b}
```

Both `operator_a` and `operator_b` are required query parameters.

The endpoint:

1. Checks that the route exists and returns `404 Not Found` for an unknown route.
2. Retrieves future trips for each requested operator on that route, using `DESK_NOW` as the cutoff.
3. Orders each operator's trips by `departure_at`.
4. Merges the two sorted trip lists using the C1 `merge_sorted()` function.
5. Returns the combined timetable in departure-time order.

Each response item contains `trip_id`, `operator`, and `departure_at`.

### C2 Verification

The following checkpoints were executed successfully:

| Checkpoint | Result |
|---|---|
| Route 1 with Coastline Express and Highway Kings | Trip IDs `[2, 3, 4, 5]`, ordered by departure time |
| Swap the two operator query parameters | Same ordered trip IDs `[2, 3, 4, 5]` |
| Highway Kings and an operator with no matching trips | Trip IDs `[2, 4]`; the empty operator contributes no items |
| Unknown route ID `999` | `404 Not Found`, `{"detail": "Route not found"}` |

**Part C1 and C2 implementation and checkpoint verification completed.**

### C3 – AI Trip Search

Implemented `POST /ai/search` to search trips using natural-language queries.

**Implementation:**
- Added `TripQuery` and `TripSearchRequest` Pydantic schemas.
- Created `llm_client.py` to process queries using the provided `mock_llm.py`.
- Extracts origin, destination, maximum fare, and bus type.
- Filters trips using the extracted values.
- Returns the parsed query, total matching trips, and up to 5 results.
- Returns HTTP 502 when the query cannot be understood.

**Testing Results:**

| Test query | Expected result | Status |
|---|---|---|
| Pune to Goa under 800 | 2 trips: IDs 42, 43 | Passed |
| AC Sleeper Mumbai to Goa below 1200 | 0 trips | Passed |
| Non-AC bus Hyderabad to Pune | 2 trips: IDs 47, 48 | Passed |
| Anything leaving Chennai | 4 trips: IDs 7–10 | Passed |
| Cheap bus to Bengaluru within 600 | 3 trips: IDs 8–10 | Passed |
| hello there | HTTP 502 | Passed |
| Delhi to Jaipur under 500 | HTTP 502 | Passed |

**Result:** All 7 C3 test cases passed.

### C4 – Policy Search

Implemented `GET /advisories/search` using cosine similarity and mock embeddings.

**Implementation:**
- Added `cosine_similarity()` to `algo.py`.
- Uses `mock_embed()` from the provided `mock_llm.py`.
- Searches advisory documents using their title and text.
- Sorts results by similarity score (descending), with advisory ID as the tie-breaker.
- Supports `q` (minimum 3 characters) and `top_k` (1–8, default 3).
- Returns advisory ID, title, and similarity score rounded to 4 decimal places.

**Testing Results:**

| Test query | Expected top result | Status |
|---|---|---|
| refund for cancelling a ticket | Cancellation and refund policy (0.4042) | Passed |
| luggage kg allowance | Luggage allowance (0.6236) | Passed |
| pay seat hold within minutes | Seat hold timer (0.6025) | Passed |
| child ticket | Child fares (0.4243) | Passed |
| Query `ab` | HTTP 422 validation error | Passed |

**Result:** All C4 test cases passed.
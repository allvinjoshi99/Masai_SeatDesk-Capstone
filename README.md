# SeatDesk

SeatDesk is a fictional intercity bus booking desk built with FastAPI, SQLAlchemy, SQLite, and a plain HTML/CSS/JavaScript client. All seed data is synthetic. The assistant uses the supplied offline mock by default.

## Run

Run from the repository root in PowerShell. The sample environment uses SQLite and works without a hosted service.

~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env
python load_seed.py
uvicorn main:app --port 8000
~~~

Keep the API running. In a second terminal:

~~~powershell
cd web
python -m http.server 5500
~~~

Open http://localhost:5500. The API is at http://127.0.0.1:8000 and its documentation is at http://127.0.0.1:8000/docs.

Expected seed-loader output (same on repeated runs):

~~~text
loaded: users=20 routes=10 trips=50 bookings=110 ledger=102
~~~

## Configuration

Copy .env.example to .env. The sample configuration is runnable locally.

| Key | Purpose | Sample/default |
|---|---|---|
| DATABASE_URL | SQLAlchemy database connection | sqlite:///./seatdesk.db |
| JWT_SECRET | HS256 signing key; use a private value outside this demo | Development-only value in .env.example |
| JWT_EXPIRE_MINUTES | JWT lifetime | 60 |
| LLM_MODE | Assistant backend | mock |
| GEMINI_API_KEY | Optional hosted-model credential | Blank |

If DATABASE_URL is absent, db.py defaults to sqlite:///./seatdesk.db. To use PostgreSQL, set DATABASE_URL to a SQLAlchemy PostgreSQL connection URI and configure the driver. After loading explicit seed IDs into PostgreSQL, advance the ID sequences for users, routes, trips, bookings, and ledger before creating rows; otherwise a generated ID can collide with a seeded ID.

LLM_MODE=mock uses the supplied deterministic parser and needs no API key or network access. This project does not implement hosted-model mode; GEMINI_API_KEY is left blank and is unused. All required assistant checkpoints run with the offline mock. Policy search uses the supplied local mock embeddings.

## Endpoint table

All errors use a JSON body with a detail field. Anyone means no sign-in is required.

| Method and path | Caller | Success | Failure |
|---|---|---|---|
| GET /health | Anyone | 200 | - |
| POST /auth/register | Anyone | 201 | 400 duplicate email; 422 invalid/missing fields or password over 72 bytes |
| POST /auth/login | Anyone | 200 | 401 wrong email or password |
| GET /auth/me | Signed-in user | 200 | 401 missing, invalid, or expired token |
| GET /trips | Anyone | 200 | 422 invalid query values |
| GET /trips/{trip_id} | Anyone | 200 | 404 unknown trip |
| POST /bookings | Passenger | 201 | 401, 403, 404, 400, or 422 |
| GET /bookings | Passenger (own) or operator (all) | 200 | 401; 403 conductor |
| POST /bookings/{booking_id}/pay | Owning passenger | 200 | 401, 403 not owner, 404, or 400 not held |
| PATCH /bookings/{booking_id}/status | Operator or conductor | 200 | 401, 403, 404, 400 invalid transition, or 422 invalid status |
| POST /bookings/{booking_id}/cancel | Owning passenger | 200 | 401, 403 not owner, 404, or 400 not cancellable |
| GET /operator/summary | Operator | 200 | 401 or 403 |
| POST /operator/release-stale-holds | Operator | 200 | 401 or 403 |
| GET /routes/{route_id}/timetable | Anyone | 200 | 404 unknown route; 422 missing operator parameter |
| POST /ai/search | Anyone | 200 | 422 invalid body; 502 empty or invalid model reply |
| GET /advisories/search | Anyone | 200 | 422 missing/short query or top_k outside 1-8 |

## Algorithms

The implementations are in algo.py and use the Python standard library.

| Function | Approach | Time complexity |
|---|---|---|
| merge_sorted(a, b, key) | Two-pointer merge; equal keys from a come first | O(n + m) |
| second_highest_fare(fares) | One pass, tracks the two highest distinct values | O(n) |
| duplicate_bookings(bookings) | Count passenger/trip pairs, then sort duplicate pairs | O(n + d log d), d distinct pairs |
| pairs_for_budget_nested(fares, budget) | Compare every index pair | O(n^2) |
| pairs_for_budget_hashed(fares, budget) | Dictionary of earlier indices, then sort matches | O(n + p log p), p matching pairs |

For 50 seeded fares, the nested budget-pair function makes 50 * 49 / 2 = 1225 comparisons. The hashed version makes one dictionary lookup per fare, for 50 lookups. The number of lookups grows linearly with the input length.

## Verification log

This section consolidates the project-s recorded walkthrough and checkpoint results. Browser F9 preserves the recorded booking ID from the prior non-fresh database run; it does not claim a fresh-seed result.

### Part A: SQL reports

R1 - Route totals for non-cancelled bookings:

| Origin | Destination | Bookings | Seats | Amount INR |
|---|---|---:|---:|---:|
| Bengaluru | Chennai | 6 | 24 | 16440 |
| Bengaluru | Hyderabad | 11 | 27 | 33070 |
| Chennai | Bengaluru | 9 | 21 | 12230 |
| Goa | Mumbai | 16 | 38 | 37440 |
| Hyderabad | Bengaluru | 7 | 21 | 27900 |
| Hyderabad | Pune | 10 | 18 | 14220 |
| Mumbai | Goa | 7 | 17 | 15450 |
| Mumbai | Pune | 10 | 29 | 9730 |
| Pune | Goa | 8 | 24 | 22100 |
| Pune | Mumbai | 8 | 21 | 6620 |

R2 - Bus types with non-cancelled amount over INR 60000:

| Bus type | Amount INR |
|---|---:|
| AC Seater | 67750 |
| AC Sleeper | 70000 |

R3 - Trips without bookings:

| ID | Origin | Destination | Bookings |
|---:|---|---|---:|
| 13 | Bengaluru | Hyderabad | 0 |
| 17 | Hyderabad | Bengaluru | 0 |
| 20 | Hyderabad | Bengaluru | 0 |
| 50 | Hyderabad | Pune | 0 |

R4 - Held bookings created before 2026-12-01 08:45:00:

| ID | Created at |
|---:|---|
| 8 | 2026-12-01 08:40:00 |
| 11 | 2026-12-01 08:02:00 |
| 14 | 2026-12-01 08:34:00 |
| 25 | 2026-12-01 08:02:00 |
| 28 | 2026-12-01 08:07:00 |
| 58 | 2026-12-01 08:41:00 |
| 63 | 2026-12-01 08:44:00 |
| 78 | 2026-12-01 08:29:00 |
| 104 | 2026-12-01 08:36:00 |
| 105 | 2026-12-01 08:09:00 |
| 106 | 2026-12-01 08:20:00 |
| 107 | 2026-12-01 08:21:00 |

R5 - Ledger totals:

| Entry type | Entries | Amount INR |
|---|---:|---:|
| charge | 90 | 195670 |
| refund | 12 | 12965 |

Net ledger revenue is INR 182705.

R3 interpretation: An INNER JOIN returns 46 trips because four trips have no booking. For each unmatched trip, COUNT(*) is 1 because the LEFT JOIN produces a NULL-extended row; COUNT(b.id) is 0 because the booking ID is NULL.

### Part B: API walkthrough W01-W28

Recorded walkthrough password for seeded users: SeatDesk@2026. Token strings are omitted because they vary by run.

| Checkpoint | Request/action | Recorded result |
|---|---|---|
| W01 | GET /health | 200, status ok |
| W02 | Aarav login with wrong password | 401 |
| W03 | GET /auth/me as Aarav | 200, id 5, aarav@mail.test, Aarav Rao, passenger; no password_hash |
| W04 | GET /auth/me without token | 401 |
| W05 | Register new.user@mail.test | 201, access_token and token_type |
| W06 | Repeat registration | 400 |
| W07 | Register password short | 422 |
| W08 | GET /trips | 200, total 40, page 1, limit 10, IDs [2,3,4,5,7,8,9,10,12,13]; X-Process-Time present; first is trip 2, Bengaluru to Chennai, Highway Kings, 2026-12-01 18:00:00, AC Sleeper, INR 920, 26 seats left |
| W09 | Filter Pune to Goa | 200, total 4, IDs [42,43,44,45] |
| W10 | max_fare=600 | 200, total 12, first page IDs [5,8,9,10,22,23,24,25,27,28] |
| W11 | lowercase Pune to Goa, max_fare=800 | 200, total 2, IDs [42,43] |
| W12 | page=2, limit=15 | 200, total 40, IDs [20,22,23,24,25,27,28,29,30,32,33,34,35,37,38] |
| W13 | max_fare=0 and limit=51 | 422 for each |
| W14 | GET /trips/22 then /trips/999 | 200, Pune to Mumbai, AC Seater, INR 280, 35 seats left; then 404 |
| W15 | Passenger GET /operator/summary | 403 |
| W16 | Initial operator summary | 200, revenue 182705; confirmed 62, cancelled 18, held 14, completed 16; busiest Goa to Mumbai, 38 seats |
| W17 | Release stale holds twice | First 200, released IDs [8,11,14,25,28,58,63,78,104,105,106,107]; second 200, released 0 |
| W18 | Summary after release | 200, revenue 182705; confirmed 62, cancelled 30, held 2, completed 16; busiest Goa to Mumbai, 34 seats |
| W19 | Aarav books 3 seats on trip 22 | 201, booking 111, INR 840, held, created 2026-12-01 09:00:00; notification logged; trip 22 then has 32 seats left |
| W20 | Invalid booking cases: 0 seats, 7 seats, trip 999, departed trip 1, operator caller, no token | 422, 422, 404, 400, 403, 401 respectively |
| W21 | Book 6 seats on trip 15 four times, then one more | Four 201s, IDs 112-115, INR 8940 each; seats left 0; last request 400, says 0 seats left |
| W22 | Diya pays booking 111; Aarav pays it twice | 403; then 200 confirmed; then 400 |
| W23 | Operator summary after payment | 200, revenue 183545; confirmed 63, cancelled 30, held 6, completed 16; busiest Bengaluru to Hyderabad, 47 seats |
| W24 | Booking 111 lifecycle | Passenger update 403; conductor completes before boarding 400; invalid held status 422; board 200; board again 400; complete 200; cancel completed booking 400 |
| W25 | Cancel bookings 3, 18, 1 twice, 6, 2 | Refunds INR 740, 2034, 0; repeat cancellation 400; held booking refund 0; wrong owner 403 |
| W26 | Operator GET /bookings?status=held | 200, total 5, IDs [38,112,113,114,115] |
| W27 | Passenger, conductor, operator GET /bookings | Passenger 200, total 15, first IDs [22,27,28,35,41,62,72,82,91,106]; conductor 403; operator 200, total 115 |
| W28 | Final operator summary | 200, revenue 180771; confirmed 59, cancelled 34, completed 17, held 5; busiest Bengaluru to Hyderabad, 45 seats |

CORS evidence recorded: origin http://localhost:5500 is allowed; http://evil.test is rejected. Responses include X-Process-Time, and the middleware logs one line per request.

### Part C: algorithms and assistant checkpoints

C1 reference checks: merge_sorted([360,540,1320], [375,540,900]) returns [360,375,540,540,900,1320]; with equal keyed values, the element from list a comes first. second_highest_fare([920,700,920,690,700]) returns 700, while [500,500] and [] return None. Three copies of booking pair (1,2) produce [(1,2)].

C1 seed results: second-highest distinct fare 1500; duplicate pairs [(6,15), (15,48), (18,47), (20,43)]. For budget 1000, both pair functions return [(0,25), (2,24), (23,42), (27,42)]. For budget 1500, both return [(0,34), (2,33), (17,29), (20,30), (20,43), (25,40), (35,45), (35,47), (42,44), (45,46), (46,47)]. In each budget case the nested version makes 1225 comparisons and the hashed version makes 50 lookups.

C2 timetable: route 1 with Coastline Express and Highway Kings, in either parameter order, returns IDs [2,3,4,5], operators Highway Kings, Coastline Express, Highway Kings, Coastline Express, at 2026-12-01 18:00:00, 2026-12-02 06:15:00, 2026-12-02 21:45:00, 2026-12-03 10:00:00. Highway Kings plus Nobody returns [2,4]. Route 999 returns 404, detail Route not found.

C3 trip search:

| Query | Parsed filters | Total | First trip IDs/result |
|---|---|---:|---|
| Pune to Goa under 800 | Pune - Goa, max 800, bus type null | 2 | [42,43] |
| I need an AC sleeper from Mumbai to Goa below INR 1,200 | Mumbai - Goa, max 1200, AC Sleeper | 0 | [] |
| non ac bus Hyderabad to Pune | Hyderabad - Pune, fare null, Non-AC Seater | 2 | [47,48] |
| anything leaving Chennai | origin Chennai, others null | 4 | [7,8,9,10] |
| cheap bus to Bengaluru within 600 rupees | destination Bengaluru, max 600, others null | 3 | [8,9,10] |
| hello there | no parse | - | 502 |
| Delhi to Jaipur under 500 | no parse | - | 502 |

C4 cosine values: identical unit vectors 1.0; orthogonal unit vectors 0.0; zero vector against [1,1] is 0.0; [1,2,3] against [2,4,6] is 1.0; [1,1,0] against [1,0,1] is 0.5. Values are compared with floating-point tolerance.

Policy search ranked results (id, title, score):

| Query | Top three |
|---|---|
| refund for cancelling a ticket | (1, Cancellation and refund policy, 0.4042); (3, Boarding time, 0.3397); (8, Delayed departure, 0.2981) |
| luggage kg allowance | (2, Luggage allowance, 0.6236); (6, Rest stops, 0.2722); (3, Boarding time, 0.2265) |
| pay seat hold within minutes | (5, Seat hold timer, 0.6025); (7, Child fares, 0.2683); (3, Boarding time, 0.2631) |
| child ticket | (7, Child fares, 0.4243); (3, Boarding time, 0.2774); (8, Delayed departure, 0.1826) |
| q=ab | 422 |

### Part D: browser checkpoints F1-F10

| Checkpoint | Result |
|---|---|
| F1 | Page load shows 10 trip cards and message: 40 trips found. |
| F2 | Submit Pune as origin and Goa as destination. Request: GET http://127.0.0.1:8000/trips?origin=Pune&destination=Goa. Four cards appear, message is 4 trips found, first card title is Pune to Goa. |
| F3 | Submit max fare abc, then 0. Both times the message is Max fare must be a positive whole number and no trips request is sent. |
| F4 | Clear origin and destination; set max fare to 600. Response total is 12, 10 cards appear, message is 12 trips found. |
| F5 | Search origin Delhi. No trip cards appear; one element with class empty reads No trips found. |
| F6 | Search Pune to Goa while signed out and click a book button. Message is Please log in first; no booking request is sent. |
| F7 | Sign in as diya@mail.test with a wrong password. Message is Wrong email or password; seatdesk_token is not stored. |
| F8 | Sign in as diya@mail.test with SeatDesk@2026. Message is Logged in as diya@mail.test; seatdesk_token is stored and has two dots (three JWT parts). |
| F9 | Click Book on the first Pune to Goa card (trip 42). On the fresh-seed checkpoint, booking 111 is created for INR 620 and the settled message is Seat held: booking #111, INR 620. |
| F10 | After the booking reload, the message still reads Seat held: booking #111, INR 620; trip 42 seats left changes from 41 to 40. |

F9 and F10 values above are the fresh-seed assessment checkpoints. Confirm the browser run against a freshly loaded database before treating these two values as observed results.

### UI Design

The SeatDesk frontend uses a Liquid Glass-inspired visual style, drawing inspiration from Apple's Liquid Glass design language. It features translucent surfaces, subtle blur effects, layered elements, and responsive layouts.

The implementation is a custom design using HTML and CSS; it is not an official Apple UI implementation.

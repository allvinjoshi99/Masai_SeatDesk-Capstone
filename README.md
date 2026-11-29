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

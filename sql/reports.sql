
-- R1: Booking summary for every route

SELECT
    r.origin,
    r.destination,
    COUNT(b.id) AS bookings,
    COALESCE(SUM(b.seats), 0) AS seats,
    COALESCE(SUM(b.amount_inr), 0) AS amount_inr
FROM routes AS r
LEFT JOIN trips AS t
    ON t.route_id = r.id
LEFT JOIN bookings AS b
    ON b.trip_id = t.id
    AND b.status <> 'cancelled'
GROUP BY
    r.id,
    r.origin,
    r.destination
ORDER BY r.id;


-- R2: Bus types with non-cancelled revenue greater than 60000

SELECT
    t.bus_type,
    SUM(b.amount_inr) AS amount_inr
FROM trips AS t
JOIN bookings AS b
    ON b.trip_id = t.id
WHERE b.status <> 'cancelled'
GROUP BY t.bus_type
HAVING SUM(b.amount_inr) > 60000
ORDER BY t.bus_type;


-- R3: Trips with no bookings of any status

SELECT
    t.id,
    r.origin,
    r.destination,
    COUNT(b.id) AS bookings
FROM trips AS t
JOIN routes AS r
    ON r.id = t.route_id
LEFT JOIN bookings AS b
    ON b.trip_id = t.id
GROUP BY
    t.id,
    r.origin,
    r.destination
HAVING COUNT(b.id) = 0
ORDER BY t.id;


-- R4: Held bookings created before the specified timestamp

SELECT
    b.id,
    b.created_at
FROM bookings AS b
WHERE b.status = 'held'
  AND b.created_at < '2026-12-01 08:45:00'
ORDER BY b.id;


-- R5: Ledger summary by entry type

SELECT
    l.entry_type,
    COUNT(*) AS entries,
    SUM(l.amount_inr) AS amount_inr
FROM ledger AS l
GROUP BY l.entry_type
ORDER BY l.entry_type;

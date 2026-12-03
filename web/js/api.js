
const API_BASE_URL = "http://127.0.0.1:8000";

// Build the trip search URL.
// Parameters are added in the required order.
function buildTripsUrl(origin, destination, maxFare) {
    let url = API_BASE_URL + "/trips";
    const params = [];

    if (origin.trim() !== "") {
        params.push("origin=" + encodeURIComponent(origin.trim()));
    }

    if (destination.trim() !== "") {
        params.push("destination=" + encodeURIComponent(destination.trim()));
    }

    if (maxFare.trim() !== "") {
        params.push("max_fare=" + encodeURIComponent(maxFare.trim()));
    }

    if (params.length > 0) {
        url += "?" + params.join("&");
    }

    return url;
}

// GET trips
function getTrips(url) {
    return fetch(url);
}

// POST login
function loginUser(email, password) {
    return fetch(API_BASE_URL + "/auth/login", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            email: email,
            password: password
        })
    });
}

// POST booking
function createBooking(tripId, token) {
    return fetch(API_BASE_URL + "/bookings", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "Authorization": "Bearer " + token
        },
        body: JSON.stringify({
            trip_id: Number(tripId),
            seats: 1
        })
    });
}

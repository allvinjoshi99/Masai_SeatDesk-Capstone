
const loginForm = document.getElementById("login-form");
const searchForm = document.getElementById("search-form");

const message = document.getElementById("message");
const tripList = document.getElementById("trip-list");

// Display messages
function showMessage(text) {
    message.textContent = text;
}

// Load and display trips
function loadTrips(updateMessage = true) {
    const origin = document.getElementById("origin").value;
    const destination = document.getElementById("destination").value;
    const maxFare = document.getElementById("max-fare").value;

    const url = buildTripsUrl(origin, destination, maxFare);

    getTrips(url)
        .then(res => res.json())
        .then(data => {
            tripList.textContent = "";

            if (data.items.length === 0) {
                const emptyMessage = document.createElement("p");
                emptyMessage.className = "empty";
                emptyMessage.textContent = "No trips found";
                tripList.appendChild(emptyMessage);
            } else {
                data.items.forEach(trip => {
                    const card = document.createElement("article");
                    card.className = "trip-card";

                    const heading = document.createElement("h3");
                    heading.textContent =
                        trip.origin + " to " + trip.destination;
                    card.appendChild(heading);

                    const operator = document.createElement("p");
                    operator.textContent =
                        trip.operator + " - " + trip.bus_type;
                    card.appendChild(operator);

                    const departure = document.createElement("p");
                    departure.textContent = trip.departure_at;
                    card.appendChild(departure);

                    const fare = document.createElement("p");
                    fare.textContent = "INR " + trip.fare_inr;
                    card.appendChild(fare);

                    const seats = document.createElement("p");
                    seats.textContent = trip.seats_left + " seats left";
                    card.appendChild(seats);

                    const bookButton = document.createElement("button");
                    bookButton.className = "book-btn";
                    bookButton.setAttribute("data-trip-id", trip.id);
                    bookButton.textContent = "Book Seat";
                    card.appendChild(bookButton);

                    tripList.appendChild(card);
                });
            }

            if (updateMessage) {
                showMessage(data.total + " trips found");
            }
        })
        .catch(() => {
            showMessage("Could not reach SeatDesk");
        });
}

// Validate and submit trip search
searchForm.addEventListener("submit", function(event) {
    event.preventDefault();

    const maxFare = document.getElementById("max-fare").value.trim();

    if (maxFare !== "") {
        if (!/^[1-9]\d*$/.test(maxFare)) {
            showMessage("Max fare must be a positive whole number");
            return;
        }
    }

    loadTrips();
});

// Login form
loginForm.addEventListener("submit", function(event) {
    event.preventDefault();

    const email = document.getElementById("email").value;
    const password = document.getElementById("password").value;

    loginUser(email, password)
        .then(res => res.json().then(data => ({
            status: res.status,
            data: data
        })))
        .then(result => {
            if (result.status === 200) {
                localStorage.setItem(
                    "seatdesk_token",
                    result.data.access_token
                );

                showMessage("Logged in as " + email);
            } else {
                showMessage(result.data.detail);
            }
        })
        .catch(() => {
            showMessage("Could not reach SeatDesk");
        });
});

// Event delegation: one click listener on trip-list
tripList.addEventListener("click", function(event) {
    const target = event.target;

    if (!target.classList.contains("book-btn")) {
        return;
    }

    const tripId = target.getAttribute("data-trip-id");
    const token = localStorage.getItem("seatdesk_token");

    if (!token) {
        showMessage("Please log in first");
        return;
    }

    createBooking(tripId, token)
        .then(res => res.json().then(data => ({
            status: res.status,
            data: data
        })))
        .then(result => {
            if (result.status === 201) {
                showMessage(
                    "Seat held: booking #" +
                    result.data.id +
                    ", INR " +
                    result.data.amount_inr
                );

                // Reload cards without replacing the booking message
                loadTrips(false);
            } else {
                showMessage(result.data.detail);
            }
        })
        .catch(() => {
            showMessage("Could not reach SeatDesk");
        });
});

// Load trips when the page opens
loadTrips();

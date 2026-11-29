
import bcrypt

from db import engine, SessionLocal, Base
from models import User, Route, Trip, Booking, Ledger
from seed_data import build


def load():

    # Get seed data
    data = build()

    # Drop and recreate tables
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:

        # 1. Insert users
        password_hash = bcrypt.hashpw(
            data["demo_password"].encode(),
            bcrypt.gensalt()
        ).decode()

        users = [
            User(
                id=u["id"],
                email=u["email"],
                password_hash=password_hash,
                full_name=u["full_name"],
                role=u["role"]
            )
            for u in data["users"]
        ]

        db.add_all(users)
        db.commit()

        # 2. Insert routes
        routes = [
            Route(**r)
            for r in data["routes"]
        ]

        db.add_all(routes)
        db.commit()

        # 3. Insert trips
        trips = [
            Trip(**t)
            for t in data["trips"]
        ]

        db.add_all(trips)
        db.commit()

        # 4. Insert bookings
        bookings = [
            Booking(**b)
            for b in data["bookings"]
        ]

        db.add_all(bookings)
        db.commit()

        # 5. Insert ledger
        ledger = [
            Ledger(id=i + 1, **entry)
            for i, entry in enumerate(data["ledger"])
        ]

        db.add_all(ledger)
        db.commit()

        print(
            f"loaded: users={len(users)} routes={len(routes)} "
            f"trips={len(trips)} bookings={len(bookings)} "
            f"ledger={len(ledger)}"
        )

    finally:
        db.close()


if __name__ == "__main__":
    load()

"""End-to-end smoke test for N-PARK SUPREME.

Runs Flask's test client against the PostgreSQL database configured in
DATABASE_URL. Point it at a dedicated test database (the GitHub Actions
workflow provisions a fresh `carparking_test` database for every run).
On first import the app creates its tables and seeds the default admin
user (`admin` / `admin123`) and five demo slots.

Usage (PowerShell):
    $env:DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/carparking_test"
    $env:SECRET_KEY = "test-secret"
    python tests/smoke_test.py
"""

import io
import os
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

if not os.environ.get("DATABASE_URL"):
    raise SystemExit("DATABASE_URL must be set to a dedicated test PostgreSQL database.")
if not os.environ.get("SECRET_KEY"):
    os.environ["SECRET_KEY"] = "smoke-test-secret"
os.environ.setdefault("FLASK_DEBUG", "false")


def main():
    import app as app_module

    flask_app = app_module.app
    flask_app.config["TESTING"] = True
    client = flask_app.test_client()

    suffix = uuid.uuid4().hex[:8]
    customer_email = f"customer-{suffix}@test.local"
    partner_email = f"partner-{suffix}@test.local"
    customer_password = "smoke-pass-123"
    uploaded_before = set(os.listdir("static/uploads")) if os.path.isdir("static/uploads") else set()

    try:
        # Public pages
        for path in ("/", "/register", "/partner_register"):
            response = client.get(path)
            assert response.status_code == 200, f"GET {path} returned {response.status_code}"

        # Customer registration, login, and dashboard pages
        response = client.post(
            "/register",
            data={
                "name": "Smoke Customer",
                "email": customer_email,
                "phone": "9999999999",
                "password": customer_password,
            },
            follow_redirects=False,
        )
        assert response.status_code == 302, "customer registration failed"

        response = client.post(
            "/login",
            data={"username": customer_email, "password": customer_password},
            follow_redirects=False,
        )
        assert response.status_code == 302 and response.headers["Location"].endswith("/dashboard"), "customer login failed"
        for path in ("/dashboard", "/my_info", "/subscription", "/my_applications"):
            response = client.get(path)
            assert response.status_code == 200, f"GET {path} returned {response.status_code}"

        # Partner registration, land submission (with uploads), and application view
        response = client.post(
            "/register-partner",
            data={
                "name": "Smoke Partner",
                "email": partner_email,
                "phone": "8888888888",
                "aadhar": "123456789012",
                "pan": "ABCDE1234F",
                "password": "smoke-pass-123",
            },
            follow_redirects=False,
        )
        assert response.status_code == 302, "partner registration failed"

        client.get("/logout")
        response = client.post(
            "/login",
            data={"username": partner_email, "password": "smoke-pass-123"},
            follow_redirects=False,
        )
        assert response.status_code == 302 and response.headers["Location"].endswith("/partner"), "partner login failed"
        assert client.get("/partner").status_code == 200

        response = client.post(
            "/partner/submit_parking",
            data={
                "slot_number": f"Smoke Plaza {suffix}, Test Road",
                "type": "4-wheeler",
                "capacity": "2",
                "lat": "20.0110",
                "lng": "73.7903",
                "photo": (io.BytesIO(b"fake-image-bytes"), "smoke_photo.jpg"),
                "doc": (io.BytesIO(b"fake-doc-bytes"), "smoke_doc.pdf"),
            },
            content_type="multipart/form-data",
            follow_redirects=False,
        )
        assert response.status_code == 302, "partner parking submission failed"
        assert client.get("/my_applications").status_code == 200

        with flask_app.app_context():
            application = app_module.ParkingApplication.query.filter_by(
                location_name=f"Smoke Plaza {suffix}, Test Road"
            ).first()
            assert application is not None and application.status == "pending", "parking application was not created"
            application_id = application.id
            partner_id = application.partner_id
            slots_before_approval = app_module.ParkingSlot.query.count()

        # Admin console, God Mode, and application approval
        client.get("/logout")
        response = client.post(
            "/login",
            data={"username": "admin", "password": "admin123"},
            follow_redirects=False,
        )
        assert response.status_code == 302 and response.headers["Location"].endswith("/admin"), (
            "default admin login failed (expected admin / admin123 in a fresh test database)"
        )
        for path in ("/admin", "/god", "/my_info", "/subscription"):
            response = client.get(path)
            assert response.status_code == 200, f"GET {path} returned {response.status_code}"

        settlement = client.get("/api/daily-settlement")
        assert settlement.status_code == 200 and isinstance(settlement.get_json(), list), "settlement endpoint failed"

        response = client.get(f"/admin/approve_application/{application_id}", follow_redirects=False)
        assert response.status_code == 302, "application approval redirect failed"
        with flask_app.app_context():
            slots_after_approval = app_module.ParkingSlot.query.count()
            assert slots_after_approval >= slots_before_approval + 2, "approval did not create the requested capacity"

        # Customer booking: pending -> cancel -> book again -> staff confirms arrival
        client.get("/logout")
        client.post("/login", data={"username": customer_email, "password": customer_password})

        response = client.post(
            "/api/book",
            json={"plate_number": "MH-12-AB-1234", "vehicle_type": "4-wheeler", "service_type": "self"},
        )
        assert response.get_json().get("success") is True, "booking a slot failed"

        with flask_app.app_context():
            pending_booking = app_module.Booking.query.order_by(app_module.Booking.id.desc()).first()
            assert pending_booking.status == "pending"
            cancelled_slot_id = pending_booking.slot_id

        response = client.post(f"/api/cancel_booking/{pending_booking.id}")
        assert response.get_json().get("success") is True, "cancelling a pending booking failed"
        with flask_app.app_context():
            assert app_module.db.session.get(app_module.Booking, pending_booking.id) is None
            assert app_module.db.session.get(app_module.ParkingSlot, cancelled_slot_id).is_occupied is False

        response = client.post(
            "/api/book",
            json={"plate_number": "MH-12-AB-1234", "vehicle_type": "4-wheeler", "service_type": "self"},
        )
        assert response.get_json().get("success") is True, "second booking failed"
        with flask_app.app_context():
            booking = app_module.Booking.query.order_by(app_module.Booking.id.desc()).first()
            booking_id = booking.id

        client.get("/logout")
        client.post("/login", data={"username": "admin", "password": "admin123"})
        response = client.post(f"/api/confirm_arrival/{booking_id}")
        assert response.get_json().get("success") is True, "admin could not confirm arrival"

        # Offline (cash) flow: customer initiates, partner confirms
        client.get("/logout")
        client.post("/login", data={"username": customer_email, "password": customer_password})
        bill = client.get(f"/api/get_bill/{booking_id}")
        assert bill.get_json().get("success") is True and bill.get_json()["amount"] >= 50, "bill calculation failed"

        response = client.post(f"/api/init_offline_payment/{booking_id}")
        assert response.get_json().get("success") is True, "offline payment initiation failed"
        assert client.get(f"/api/booking_status/{booking_id}").get_json().get("status") == "offline_pending"

        client.get("/logout")
        client.post("/login", data={"username": partner_email, "password": "smoke-pass-123"})
        response = client.post(f"/api/confirm_offline_payment/{booking_id}")
        assert response.get_json().get("success") is True, "partner could not confirm offline payment"
        with flask_app.app_context():
            booking = app_module.db.session.get(app_module.Booking, booking_id)
            assert booking.status == "completed" and booking.total_price >= 50
            assert app_module.db.session.get(app_module.ParkingSlot, booking.slot_id).is_occupied is False

        # Online (simulated) flow: book -> confirm arrival -> pay online
        client.get("/logout")
        client.post("/login", data={"username": customer_email, "password": customer_password})
        response = client.post(
            "/api/book",
            json={"plate_number": "MH-12-EF-9012", "vehicle_type": "4-wheeler", "service_type": "self"},
        )
        assert response.get_json().get("success") is True, "online-flow booking failed"
        with flask_app.app_context():
            online_booking_id = app_module.Booking.query.order_by(app_module.Booking.id.desc()).first().id

        client.get("/logout")
        client.post("/login", data={"username": "admin", "password": "admin123"})
        assert client.post(f"/api/confirm_arrival/{online_booking_id}").get_json().get("success") is True

        client.get("/logout")
        client.post("/login", data={"username": customer_email, "password": customer_password})
        response = client.post(f"/api/init_online_payment/{online_booking_id}")
        assert response.get_json().get("success") is True, "online payment simulation failed"
        with flask_app.app_context():
            online_booking = app_module.db.session.get(app_module.Booking, online_booking_id)
            assert online_booking.status == "completed"
            assert online_booking.razorpay_payment_id == f"LOCAL_ONLINE_{online_booking_id}"

        # Admin block / unblock toggle
        client.get("/logout")
        client.post("/login", data={"username": "admin", "password": "admin123"})
        assert client.get(f"/admin/toggle-block/{partner_id}").status_code == 302
        with flask_app.app_context():
            assert app_module.db.session.get(app_module.User, partner_id).is_active is False
        assert client.get(f"/admin/toggle-block/{partner_id}").status_code == 302
        with flask_app.app_context():
            assert app_module.db.session.get(app_module.User, partner_id).is_active is True

        print("SMOKE TEST PASSED")
    finally:
        if os.path.isdir("static/uploads"):
            created = set(os.listdir("static/uploads")) - uploaded_before
            for name in created:
                if "smoke_photo" in name or "smoke_doc" in name:
                    try:
                        os.remove(os.path.join("static/uploads", name))
                    except OSError:
                        pass


if __name__ == "__main__":
    main()

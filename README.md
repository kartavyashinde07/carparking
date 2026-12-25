# Smart Car Parking Management System

**N-PARK SUPREME** — find a slot on a live map, book it, park, and settle the bill, with dedicated consoles for drivers, parking partners, and administrators.

[![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.0.3-000000?logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.x-D71F00?logo=sqlalchemy&logoColor=white)](https://www.sqlalchemy.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Leaflet](https://img.shields.io/badge/Leaflet-1.9.4-199900?logo=leaflet&logoColor=white)](https://leafletjs.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![CI](https://github.com/kartavyashinde07/carparking/actions/workflows/ci.yml/badge.svg)](https://github.com/kartavyashinde07/carparking/actions/workflows/ci.yml)

---

## Problem Statement

Searching for parking in busy urban areas wastes fuel, time, and road space, while independent parking-land owners have no simple way to publish their capacity or manage bookings. **N-PARK SUPREME** centralises the whole workflow in one role-based web application:

- **Drivers** discover available parking on an interactive map, reserve a slot, navigate to it, and pay for their session.
- **Parking partners** list their land with a map-picked location, upload verification documents, and manage live arrivals and cash payments.
- **Administrators** approve partner applications, manage parking locations, monitor live sessions, and track commission revenue.

---

## Key Features

### Customer (Driver)
- Account registration and login with hashed passwords (Werkzeug `generate_password_hash`), 30-day permanent sessions, and blocked-account handling.
- Interactive **Leaflet** map (OpenStreetMap tiles) with live slot markers showing available slots per location.
- Browser **geolocation** with a "Nearest Parking (< 5 km)" list that shows distances and lets the user focus a lot on the map.
- Slot booking with vehicle plate number and vehicle type (`4-wheeler` / `2-wheeler`), plus a one-click **Google Maps directions** link for the selected lot.
- Pending bookings (30-minute arrival hold) with a live countdown and self-service cancellation.
- Session billing computed server-side when the driver ends the session.
- Two payment modes: **online** (instant, simulated locally) and **offline / cash at counter** with a 3-minute staff-confirmation timer.
- In-page payment receipt, expandable booking logs, profile page (`/my_info`), and a subscription plans page (`/subscription`).

### Parking Partner
- Dedicated partner registration storing Aadhar and PAN details in `PartnerDetail`.
- Partner console (`/partner`) with a map picker: click on the Leaflet map or search an address through **Nominatim** forward/reverse geocoding to capture latitude/longitude.
- Submit new parking land: location name, supported vehicle type (`4-wheeler`, `2-wheeler`, `both`), capacity, land photo, and verification document. Uploads are stored under `static/uploads/` with sanitised filenames.
- Application history page (`/my_applications`) showing pending / approved / rejected status.
- Live slot availability grouped by location, with expandable slot-level details.
- Incoming arrival confirmations and offline-payment confirmations, with searchable pending lists.
- Revenue cards: net revenue after the 20% admin commission, cash-in-hand, and online wallet totals.

### Administrator
- Admin console (`/admin`) with summary statistics, add-parking modal (map-picked coordinates + capacity), and soft-delete of parking locations.
- Review partner applications with inline map, photo, and document links, then approve (automatically generates the requested number of slots linked to the partner) or reject.
- Live slot status grouped by location, pending arrivals, pending offline payments, recent bookings, and registered users with search, pagination, and expandable details.
- Block / unblock non-admin users.
- **God Mode** (`/god`, admin-only): partner KYC overview, partner blocking, live 20% commission revenue, and a settlement simulation trigger.

### Data & Configuration
- Six SQLAlchemy models persisted in **PostgreSQL**: `User`, `PartnerDetail`, `Vehicle`, `ParkingSlot`, `ParkingApplication`, and `Booking`.
- Automatic first-run initialisation: creates tables, seeds five 4-wheeler slots (`A1`–`A5` near Nashik) and the default admin user.
- Additive schema updates (`ALTER TABLE ... ADD COLUMN IF NOT EXISTS`) for existing databases.
- Configuration through environment variables loaded from `.env`; no credentials are stored in source code.

---

## How a Booking Works

| Step | Who | Endpoint | Result |
| --- | --- | --- | --- |
| Select a lot on the map and submit plate + vehicle type | Customer | `POST /api/book` | Booking created as `pending`; slot marked occupied; 30-minute arrival timer starts |
| Confirm the customer has arrived | Partner / Admin | `POST /api/confirm_arrival/<booking_id>` | Booking becomes `active` |
| End the parking session | Customer | `GET /api/get_bill/<booking_id>` | Server calculates the bill from elapsed time |
| Pay online | Customer | `POST /api/init_online_payment/<booking_id>` | Booking marked `completed`; slot released; reference stored as `LOCAL_ONLINE_<booking_id>` |
| Pay offline (cash) | Customer, then Partner / Admin | `POST /api/init_offline_payment/<booking_id>` then `POST /api/confirm_offline_payment/<booking_id>` | Status moves to `offline_pending` (180-second window) and then `completed`; slot released |
| Cancel a pending booking | Customer | `POST /api/cancel_booking/<booking_id>` | Pending booking and its vehicle record are removed; slot is released |

**Billing rules (`calculate_bill` in `app.py`):**
- Elapsed time is rounded up to a minimum of **1 hour**.
- Standard `self` parking is billed at **₹50/hour** (the current UI offers self-parking).
- A `valet` rate of **₹150/hour** is implemented in the billing function and API, but there is no valet button in the current UI.

**Expiry behaviour:**
- Pending bookings older than 30 minutes are cleaned up when the customer's dashboard next loads.
- An unconfirmed offline payment reverts the booking to `active` after 180 seconds; the browser countdown triggers the cancel endpoint and the dashboard also reconciles stale records on load.

**Commission & settlement:**
- Partner revenue is displayed net of a **20% platform commission** (`raw_revenue * 0.8`).
- God Mode displays the admin's 20% share of completed bookings and provides a simulated settlement trigger.

---

## Tech Stack

| Layer | Technology | How it is used |
| --- | --- | --- |
| Backend | Python 3.13, Flask 3.0.3 | Routing, sessions, Jinja2 rendering, JSON APIs |
| ORM & Database | Flask-SQLAlchemy 3.1.1, SQLAlchemy 2.x, PostgreSQL 17 | Models, queries, auto-initialisation |
| Database Driver | psycopg2-binary | PostgreSQL connection driver |
| Security & Config | Werkzeug 3.0.3, python-dotenv | Password hashing, `secure_filename`, environment configuration |
| Frontend | HTML5, CSS3, Vanilla JavaScript (ES6), Jinja2 | Templates, modals, timers, pagination, receipts |
| Maps & Location | Leaflet 1.9.4, OpenStreetMap tiles, Nominatim, Geolocation API | Live parking map, address search/reverse geocoding, nearby list |
| Typography | Google Fonts — Inter, Orbitron, Rajdhani | UI styling |
| Serving | Gunicorn + `Procfile` | Production WSGI entry point (`gunicorn app:app`) |
| CI | GitHub Actions | Python syntax check + smoke test against PostgreSQL 17 |

> PostgreSQL is the only supported database engine — `app.py` validates that `DATABASE_URL` starts with `postgresql://` (or `postgres://`).

---

## Architecture

```text
+-----------------------------------------------------------+
|  Browser                                                  |
|  Jinja2 templates + vanilla JS + Leaflet 1.9.4            |
|  (OpenStreetMap tiles, Nominatim geocoding, geolocation)  |
+-----------------------------+-----------------------------+
                              | HTTP (pages + JSON APIs)
                              v
+-----------------------------------------------------------+
|  Flask application (app.py)                               |
|  - Session authentication + role guards                   |
|    (customer / partner / admin)                           |
|  - Server-rendered pages and JSON endpoints               |
|  - Booking lifecycle, billing, commissions, uploads       |
+-----------------------------+-----------------------------+
                              | SQLAlchemy ORM (psycopg2)
                              v
+-----------------------------------------------------------+
|  PostgreSQL 17  (DATABASE_URL -> car_db)                  |
|  user · partner_detail · vehicle · parking_slot           |
|  parking_application · booking                            |
+-----------------------------------------------------------+

Uploads: local disk at static/uploads/ (gitignored)
```

---

## Project Structure

```text
carparking/
├── .github/
│   └── workflows/
│       └── ci.yml                  # Syntax check + smoke test on PostgreSQL 17
├── docs/
│   └── screenshots/                # Drop UI screenshots here
├── static/
│   ├── assets/
│   │   ├── car_sequence/           # Background frames (0192.jpg is the hero background)
│   │   └── login_bg.png
│   ├── css/
│   │   └── style.css               # Shared dark "N-PARK SUPREME" theme
│   ├── js/
│   │   └── main.js                 # Password toggle + login error focus
│   └── uploads/                    # Runtime partner uploads (gitignored)
├── templates/
│   ├── index.html                  # Login page
│   ├── register.html               # Customer registration
│   ├── partner_register.html       # Partner onboarding
│   ├── dashboard.html              # Customer dashboard, map, booking & payment flow
│   ├── partner_dashboard.html      # Partner console
│   ├── admin_dashboard.html        # Admin console
│   ├── god_mode.html               # Admin KYC / settlement overview
│   ├── my_applications.html        # Partner application history
│   ├── my_info.html                # Session profile details
│   └── subscription.html           # Subscription plans (static UI)
├── tests/
│   └── smoke_test.py               # End-to-end smoke test using Flask's test client
├── app.py                          # Models, routes, APIs, DB initialisation
├── setup.py                        # Optional standalone seed script (admin + slots)
├── Procfile                        # Gunicorn process definition
├── requirements.txt
├── .env.example                    # Environment variable template
├── .gitignore
├── CONTRIBUTING.md
├── LICENSE
└── README.md
```

---

## Getting Started

### Prerequisites

- **Git**
- **Python 3.11+** (developed and tested on Python 3.13)
- **PostgreSQL 17** running locally on port `5432` (any recent PostgreSQL release should work)

### Quickstart (Windows PowerShell)

```powershell
# 1. Clone the repository
git clone https://github.com/kartavyashinde07/carparking.git
cd carparking

# 2. Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create the environment file
Copy-Item .env.example .env
```

Create the database (choose one):

```powershell
psql -U postgres -c "CREATE DATABASE car_db;"
```

```sql
-- Or from an existing psql session:
CREATE DATABASE car_db;
```

Edit `.env` and set your real PostgreSQL credentials and a secret key:

```env
DATABASE_URL=postgresql://postgres:your_password@localhost:5432/car_db
SECRET_KEY=replace-with-a-long-random-string
FLASK_DEBUG=true
```

Generate a strong secret key with:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Start the app:

```powershell
python app.py
```

Open **http://127.0.0.1:5000** in your browser. On first start the app creates the tables, seeds five slots (`A1`–`A5` near Nashik) and creates the default admin account.

> If PowerShell blocks the activation script, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in the same terminal and try again.

### Environment Variables

| Variable | Required | Description |
| --- | --- | --- |
| `DATABASE_URL` | Yes | PostgreSQL connection string (`postgresql://user:password@host:port/dbname`) |
| `SECRET_KEY` | Yes | Flask session signing key — use a long random value |
| `FLASK_DEBUG` | No | Enables Flask debug mode when running `python app.py` (default `true` in code; use `false` in production) |

### Demo Credentials

| Role | ID / Email | Password | How it is created |
| --- | --- | --- | --- |
| Admin | `admin` | `admin123` | Auto-seeded on first run by `init_db()` |
| Customer | any email | your choice | Create an account at `/register` |
| Partner | any email | your choice | Apply at `/partner_register`, then sign in and submit parking land from `/partner` |

After a partner submits a parking land application, sign in as the admin and approve it from `/admin` to generate the parking slots.

> Change the default admin password before exposing the app publicly. The seeded credentials and simulated payments are intended for academic/demo use.

### Running the Smoke Test

The test script uses a dedicated database and exercises registration, partner onboarding, admin approval, booking, arrival confirmation, billing, both payment modes, and blocking:

```powershell
# Create an empty test database once
psql -U postgres -c "CREATE DATABASE carparking_test;"

$env:DATABASE_URL = "postgresql://postgres:your_password@localhost:5432/carparking_test"
$env:SECRET_KEY = "smoke-test-secret"
python tests/smoke_test.py
```

GitHub Actions runs the same smoke test on every push and pull request against a PostgreSQL 17 service container (see `.github/workflows/ci.yml`).

### Production Notes

- The included `Procfile` starts the app with `gunicorn app:app` on platforms such as Render/Railway. Set `DATABASE_URL`, `SECRET_KEY`, and `FLASK_DEBUG=false` in the hosting dashboard.
- `python setup.py` is an optional standalone script that ensures the tables, five default slots, and admin user exist.
- Uploaded partner files are written to `static/uploads/` on local disk; use object storage (S3/Cloudinary) for multi-instance deployments.

---

## Routes & API Overview

| Area | Endpoints |
| --- | --- |
| Authentication | `/`, `/login`, `/logout`, `/register`, `/partner_register`, `/register-partner` |
| Customer | `/dashboard`, `/my_info`, `/subscription` |
| Partner | `/partner`, `/partner/submit_parking`, `/my_applications` |
| Admin | `/admin`, `/admin/add_slot`, `/admin/delete_location`, `/admin/approve_application/<id>`, `/admin/reject_application/<id>`, `/admin/toggle-block/<user_id>` |
| God Mode | `/god`, `/god/toggle-block/<user_id>`, `/api/daily-settlement` |
| Booking APIs | `POST /api/book`, `POST /api/confirm_arrival/<id>`, `POST /api/cancel_booking/<id>`, `GET /api/get_bill/<id>`, `GET /api/booking_status/<id>` |
| Payment APIs | `POST /api/init_online_payment/<id>`, `POST /api/verify_payment` (stub), `POST /api/init_offline_payment/<id>`, `POST /api/confirm_offline_payment/<id>`, `POST /api/cancel_offline_payment/<id>` |

---

## Screenshots

Screenshots of the running application will be added here. To publish them, save images under `docs/screenshots/` and uncomment the markup below (adjust file names as needed).

<!--
![Login page](docs/screenshots/login.png)

| Customer dashboard | Partner console |
| --- | --- |
| ![Customer dashboard with Leaflet map](docs/screenshots/customer-dashboard.png) | ![Partner console](docs/screenshots/partner-dashboard.png) |

| Admin console | God Mode |
| --- | --- |
| ![Admin console](docs/screenshots/admin-dashboard.png) | ![God Mode](docs/screenshots/god-mode.png) |
-->

---

## Demo Notes & Known Limitations

This project is a complete academic/demo application. The following points describe its current boundaries honestly:

- **Payments are simulated.** There is no live payment gateway in this version. Online payment marks the booking as paid locally and records `LOCAL_ONLINE_<booking_id>`; legacy `razorpay_*` columns remain in the `Booking` model for schema compatibility, and `/api/verify_payment` is a stub that returns success.
- **Subscription page is presentational.** `/subscription` shows three plan cards; the upgrade buttons display an alert and no plan or payment is persisted.
- **Settlement is a simulation.** `/api/daily-settlement` returns a fixed ₹500 transfer per partner, and the nightly 8:30 PM settlement is not scheduled automatically.
- **Receipt history is partial.** Payment completion renders an in-page receipt; the "See Receipt" buttons in booking logs currently show a placeholder alert.
- **Partner KYC documents at registration are not persisted.** Partner registration stores Aadhar/PAN in `PartnerDetail`, while land photos and verification documents are uploaded per parking-land application from the partner console.
- **Expiry is reconciled lazily.** The 30-minute pending-booking cleanup runs when the customer dashboard loads; the 180-second offline timer is enforced by the browser plus the same dashboard reconciliation.
- **Hardening still recommended for production.** CSRF tokens, rate limiting, password reset, upload content validation, and stricter object-level authorization are not implemented; the default admin password should be changed before any public deployment.
- **Third-party map services.** Map tiles (OpenStreetMap), geocoding (Nominatim), and navigation links (Google Maps) depend on public services and their usage policies.

---

## Roadmap / Future Enhancements

- Integrate a real payment gateway (e.g., Razorpay) with server-side signature and webhook verification, replacing the simulated online payment.
- Persist subscription plans, billing history, and downloadable e-receipts.
- Move schema evolution to Alembic migrations and add database constraint hardening.
- Expand automated testing with pytest coverage plus linting and type checks in CI.
- Add email/SMS reminders for arrival deadlines, payment confirmation, and settlements.
- Production hardening: CSRF protection, rate limiting, upload validation, and password reset flows.
- Docker Compose setup and one-click deployment with a managed PostgreSQL database.
- Ratings/feedback for parking locations and a mobile-friendly PWA experience.

---

## Contributing

Contributions, bug reports, and suggestions are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.

## License

This project is licensed under the **MIT License** — see [LICENSE](LICENSE) for details.

Copyright (c) 2026 Kartavya Shinde.

## Author

**Kartavya Shinde**

- GitHub: [@kartavyashinde07](https://github.com/kartavyashinde07)
- Repository: [kartavyashinde07/carparking](https://github.com/kartavyashinde07/carparking)

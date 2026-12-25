from app import app, db, User, ParkingSlot
from werkzeug.security import generate_password_hash

with app.app_context():
    print("Creating tables in PostgreSQL...")
    db.create_all()

    if ParkingSlot.query.count() == 0:
        print("Adding default parking slots...")
        for i in range(1, 6):
            db.session.add(ParkingSlot(
                slot_number=f"A{i}",
                type="4-wheeler",
                lat=20.009 + (i * 0.001),
                lng=73.785
            ))

    if not User.query.filter_by(email="admin").first():
        print("Adding Admin user...")
        db.session.add(User(
            name="System Admin",
            email="admin",
            phone="0000000000",
            password_hash=generate_password_hash("admin123"),
            role="admin"
        ))

    db.session.commit()
    print("PostgreSQL Database is ready! You can now run app.py")
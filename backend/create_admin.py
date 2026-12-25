import re
import getpass
import traceback

from app import app
from extensions import db, password_hasher
from models import User, AuditLog, utc_now


def create_admin():

    print("\n===== DEEPGUARD AI ADMIN SETUP =====")

    name = input("Enter admin name: ").strip()
    email = input("Enter admin email: ").strip().lower()

    if not 2 <= len(name) <= 100:
        print("[ERROR] Invalid name.")
        return

    if len(email) > 254 or not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+", email
    ):
        print("[ERROR] Invalid email.")
        return

    while True:

        password = getpass.getpass(
            "Create admin password: "
        )

        print("Password length:", len(password))

        if not 12 <= len(password) <= 128:
            print("[ERROR] Use 12-128 characters.")
            continue

        if not re.search(r"[A-Z]", password):
            print("[ERROR] Add a capital letter.")
            continue

        if not re.search(r"[a-z]", password):
            print("[ERROR] Add a small letter.")
            continue

        if not re.search(r"[0-9]", password):
            print("[ERROR] Add a number.")
            continue

        if not re.search(r"[^A-Za-z0-9\s]", password):
            print("[ERROR] Add a special character.")
            continue

        confirm_password = getpass.getpass(
            "Confirm admin password: "
        )

        if password != confirm_password:
            print("[ERROR] Passwords do not match.")
            continue

        print("[PASS] Password validation successful.")
        break

    with app.app_context():

        try:

            print("[INFO] Checking database...")

            existing_admin = User.query.filter_by(
                role="admin"
            ).first()

            if existing_admin:
                print("[ERROR] Admin already exists.")
                return

            existing_user = User.query.filter_by(
                email=email
            ).first()

            if existing_user:
                print("[ERROR] Email already registered.")
                return

            print("[INFO] Generating secure password hash...")

            admin = User(
                name=name,
                email=email,
                password_hash=password_hasher.hash(password),
                role="admin",
                status="active",
                created_at=utc_now(),
                updated_at=utc_now(),
                password_changed_at=utc_now(),
                must_change_password=False
            )

            db.session.add(admin)
            db.session.flush()

            print("[INFO] Creating audit log...")

            audit = AuditLog(
                actor_id=None,
                target_user_id=admin.id,
                action="ADMIN_ACCOUNT_CREATED",
                entity_type="USER",
                entity_id=str(admin.id),
                new_values={
                    "role": "admin",
                    "status": "active"
                },
                created_at=utc_now()
            )

            db.session.add(audit)
            db.session.commit()

            print("\n===== ADMIN CREATED SUCCESSFULLY =====")
            print("Admin ID:", admin.id)
            print("Name:", admin.name)
            print("Email:", admin.email)
            print("Role:", admin.role)
            print("Status:", admin.status)
            print("Audit log: CREATED")
            print("Password storage: ARGON2 HASH")
            print("======================================")

        except Exception:

            db.session.rollback()

            print("[ERROR] Admin creation failed.")
            traceback.print_exc()


if __name__ == "__main__":

    try:
        create_admin()

    except KeyboardInterrupt:
        print("\n[CANCELLED] Setup cancelled by user.")
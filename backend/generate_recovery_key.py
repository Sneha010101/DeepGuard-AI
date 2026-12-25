from sqlalchemy import text

from app import app
from extensions import db
from models import User, AuditLog, utc_now

from recovery_service import generate_recovery_key


def main():

    print("\n===== ADMIN RECOVERY KEY GENERATOR =====\n")

    email = input(
        "Enter registered administrator email: "
    ).strip().lower()

    with app.app_context():

        try:

            db.session.execute(
                text("BEGIN IMMEDIATE")
            )

            user = User.query.filter_by(
                email=email,
                role="admin",
                status="active"
            ).first()

            if user is None:

                db.session.rollback()

                print("Active administrator not found.")
                return

            key, expires_at = generate_recovery_key(user)

            audit = AuditLog(
                actor_id=None,
                target_user_id=user.id,
                action="ADMIN_RECOVERY_KEY_GENERATED",
                entity_type="USER",
                entity_id=str(user.id),
                new_values={
                    "expires_at": expires_at.isoformat(),
                    "source": "local_cli"
                },
                created_at=utc_now()
            )

            db.session.add(audit)
            db.session.commit()

            print("\nRecovery key generated successfully.")

            print("\nRecovery Key:")
            print(key)

            print("\nExpires at:")
            print(expires_at.isoformat())

            print(
                "\nStore this key securely."
                "\nIt will not be displayed again."
                "\nGenerating another key invalidates this key."
            )

        except Exception:

            db.session.rollback()

            print("Recovery key generation failed.")
            raise


if __name__ == "__main__":
    main()
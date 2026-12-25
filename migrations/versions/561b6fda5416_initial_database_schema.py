"""Initial database schema."""

from alembic import op
import sqlalchemy as sa


revision = "561b6fda5416"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():

    op.create_table(
        "users",

        sa.Column(
            "id", sa.Integer(),
            primary_key=True,
            nullable=False
        ),

        sa.Column(
            "name", sa.String(100),
            nullable=False
        ),

        sa.Column(
            "email", sa.String(254),
            nullable=False
        ),

        sa.Column(
            "password_hash", sa.String(255),
            nullable=False
        ),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False
        )
    )

    op.create_index(
        "ix_users_email",
        "users",
        ["email"],
        unique=True
    )

    op.create_table(
        "detection_history",

        sa.Column(
            "id", sa.Integer(),
            primary_key=True,
            nullable=False
        ),

        sa.Column(
            "user_id", sa.Integer(),
            nullable=False
        ),

        sa.Column(
            "detection_type",
            sa.String(50),
            nullable=False
        ),

        sa.Column(
            "file_name",
            sa.String(255),
            nullable=True
        ),

        sa.Column(
            "prediction",
            sa.String(50),
            nullable=False
        ),

        sa.Column(
            "confidence",
            sa.Float(),
            nullable=True
        ),

        sa.Column(
            "analysis_result",
            sa.JSON(),
            nullable=False
        ),

        sa.Column(
            "verification_session_id",
            sa.String(64),
            nullable=True
        ),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False
        ),

        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"]
        ),

        sa.UniqueConstraint(
            "verification_session_id"
        )
    )

    op.create_index(
        "ix_detection_history_user_id",
        "detection_history",
        ["user_id"]
    )

    op.create_index(
        "ix_detection_history_created_at",
        "detection_history",
        ["created_at"]
    )


def downgrade():

    op.drop_index(
        "ix_detection_history_created_at",
        table_name="detection_history"
    )

    op.drop_index(
        "ix_detection_history_user_id",
        table_name="detection_history"
    )

    op.drop_table("detection_history")

    op.drop_index(
        "ix_users_email",
        table_name="users"
    )

    op.drop_table("users")
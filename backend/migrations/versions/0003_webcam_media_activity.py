"""Describe how often and what each webcam publishes.

- refreshSeconds becomes refreshMinutes: webcam intervals are counted in
  minutes. Existing values are converted, rounded to the nearest minute, and
  a non-null value never drops below 1 minute.
- mediaType (IMAGE, VIDEO, LIVE) tells what the webcam publishes. A LIVE
  webcam streams continuously and has no refresh interval.
- activityStatus (ACTIVE, SUSPECTED_INACTIVE, INACTIVE) comes from the age of
  the latest media: under 1 day, 1 to 10 days, over 10 days.

Both new columns are nullable: they are unknown for webcams added by hand.

Revision ID: 0003_webcam_media_activity
Revises: 0002_unique_indexes
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0003_webcam_media_activity"
down_revision = "0002_unique_indexes"
branch_labels = None
depends_on = None

media_type = postgresql.ENUM(
    "IMAGE", "VIDEO", "LIVE", name="MediaType", create_type=False
)
activity_status = postgresql.ENUM(
    "ACTIVE",
    "SUSPECTED_INACTIVE",
    "INACTIVE",
    name="ActivityStatus",
    create_type=False,
)


def upgrade() -> None:
    bind = op.get_bind()

    op.alter_column("Webcam", "refreshSeconds", new_column_name="refreshMinutes")
    op.execute(
        'UPDATE "Webcam" '
        'SET "refreshMinutes" = GREATEST(1, ROUND("refreshMinutes" / 60.0)) '
        'WHERE "refreshMinutes" IS NOT NULL'
    )

    media_type.create(bind, checkfirst=True)
    activity_status.create(bind, checkfirst=True)
    op.add_column("Webcam", sa.Column("mediaType", media_type, nullable=True))
    op.add_column(
        "Webcam", sa.Column("activityStatus", activity_status, nullable=True)
    )


def downgrade() -> None:
    bind = op.get_bind()

    op.drop_column("Webcam", "activityStatus")
    op.drop_column("Webcam", "mediaType")
    activity_status.drop(bind, checkfirst=True)
    media_type.drop(bind, checkfirst=True)

    op.execute(
        'UPDATE "Webcam" SET "refreshMinutes" = "refreshMinutes" * 60 '
        'WHERE "refreshMinutes" IS NOT NULL'
    )
    op.alter_column("Webcam", "refreshMinutes", new_column_name="refreshSeconds")

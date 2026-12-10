"""Use unique indexes, like Prisma, instead of unique constraints.

Databases created by Prisma enforce uniqueness with unique indexes, while
0001_initial created unique constraints. Both reject duplicates the same way,
but Alembic sees them as different objects, so autogenerate kept producing
spurious drop/create operations. This revision converts the constraints into
indexes with the same names. It does nothing on databases created by Prisma.

Revision ID: 0002_unique_indexes
Revises: 0001_initial
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_unique_indexes"
down_revision = "0001_initial"
branch_labels = None
depends_on = None

UNIQUE_KEYS = [
    ("IntegrationStatus", "IntegrationStatus_code_key", "code"),
    ("Webcam", "Webcam_name_key", "name"),
    ("Webcam", "Webcam_url_key", "url"),
]


def _has_unique_constraint(name: str) -> bool:
    return bool(
        op.get_bind().scalar(
            sa.text(
                "SELECT 1 FROM pg_constraint "
                "WHERE conname = :name AND contype = 'u'"
            ),
            {"name": name},
        )
    )


def upgrade() -> None:
    for table, name, column in UNIQUE_KEYS:
        if _has_unique_constraint(name):
            op.drop_constraint(name, table, type_="unique")
            op.create_index(name, table, [column], unique=True)


def downgrade() -> None:
    for table, name, _column in UNIQUE_KEYS:
        if not _has_unique_constraint(name):
            op.execute(
                f'ALTER TABLE "{table}" ADD CONSTRAINT "{name}" '
                f'UNIQUE USING INDEX "{name}"'
            )

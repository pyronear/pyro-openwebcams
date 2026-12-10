"""Create the existing webcam schema for new databases.

Revision ID: 0001_initial
Revises:
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


camera_type = postgresql.ENUM(
    "PYRONEAR",
    "COMMUNAUTAIRE",
    name="CameraType",
    create_type=False,
)


def upgrade() -> None:
    bind = op.get_bind()
    camera_type.create(bind, checkfirst=True)

    op.create_table(
        "IntegrationStatus",
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("code", sa.Text(), nullable=False),
        sa.Column("labelKey", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="IntegrationStatus_pkey"),
        sa.UniqueConstraint("code", name="IntegrationStatus_code_key"),
    )
    op.create_table(
        "Webcam",
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("url", sa.Text(), nullable=True),
        sa.Column(
            "cameraType",
            camera_type,
            server_default="PYRONEAR",
            nullable=False,
        ),
        sa.Column("angleOfView", sa.Double(), nullable=False),
        sa.Column("elevation", sa.Integer(), nullable=True),
        sa.Column("latitude", sa.Double(), nullable=False),
        sa.Column("longitude", sa.Double(), nullable=False),
        sa.Column("refreshSeconds", sa.Integer(), nullable=True),
        sa.Column("comments", sa.Text(), nullable=True),
        sa.Column("integrationStatusId", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["integrationStatusId"],
            ["IntegrationStatus.id"],
            name="Webcam_integrationStatusId_fkey",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="Webcam_pkey"),
        sa.UniqueConstraint("name", name="Webcam_name_key"),
        sa.UniqueConstraint("url", name="Webcam_url_key"),
    )


def downgrade() -> None:
    op.drop_table("Webcam")
    op.drop_table("IntegrationStatus")
    camera_type.drop(op.get_bind(), checkfirst=True)

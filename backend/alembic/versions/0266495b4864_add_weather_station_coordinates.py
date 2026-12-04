"""Add weather station coordinates

Revision ID: 0266495b4864
Revises: 4f346f7af2d5
Create Date: 2026-12-04 06:00:58.576250

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0266495b4864"
down_revision: str | Sequence[str] | None = "4f346f7af2d5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "weather_stations",
        sa.Column("latitude", sa.Float(), nullable=True),
    )
    op.add_column(
        "weather_stations",
        sa.Column("longitude", sa.Float(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("weather_stations", "longitude")
    op.drop_column("weather_stations", "latitude")

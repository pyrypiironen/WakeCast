"""Add forecast point coordinates

Revision ID: 937f185ce64d
Revises: 0266495b4864
Create Date: 2026-12-04 06:26:04.459329

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "937f185ce64d"
down_revision: str | Sequence[str] | None = "0266495b4864"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "weather_forecasts",
        sa.Column("forecast_latitude", sa.Float(), nullable=True),
    )
    op.add_column(
        "weather_forecasts",
        sa.Column("forecast_longitude", sa.Float(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("weather_forecasts", "forecast_longitude")
    op.drop_column("weather_forecasts", "forecast_latitude")

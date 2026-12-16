"""Save last known FMI forecast point

Revision ID: a7102c2730ab
Revises: 937f185ce64d
Create Date: 2026-12-16 14:28:18.616894

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a7102c2730ab'
down_revision: Union[str, Sequence[str], None] = '937f185ce64d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "parks", sa.Column("fmi_forecast_location", sa.String(100), nullable=True)
    )
    op.add_column(
        "parks", sa.Column("fmi_forecast_latitude", sa.Float(), nullable=True)
    )
    op.add_column(
        "parks", sa.Column("fmi_forecast_longitude", sa.Float(), nullable=True)
    )

    op.execute("""
        UPDATE parks AS park
        SET fmi_forecast_location = latest.forecast_location,
            fmi_forecast_latitude = latest.forecast_latitude,
            fmi_forecast_longitude = latest.forecast_longitude
        FROM (
            SELECT DISTINCT ON (park_id)
                park_id, trim(forecast_location) AS forecast_location,
                forecast_latitude, forecast_longitude
            FROM weather_forecasts
            WHERE source IN ('fmi_edited', 'harmonie')
              AND lower(trim(forecast_location)) NOT IN ('', 'unknown')
              AND forecast_latitude BETWEEN -90 AND 90
              AND forecast_longitude BETWEEN -180 AND 180
            ORDER BY park_id, fetched_at DESC, id DESC
        ) AS latest
        WHERE park.id = latest.park_id
    """)


def downgrade() -> None:
    op.drop_column("parks", "fmi_forecast_longitude")
    op.drop_column("parks", "fmi_forecast_latitude")
    op.drop_column("parks", "fmi_forecast_location")
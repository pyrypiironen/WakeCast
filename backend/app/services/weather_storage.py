from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.weather import WeatherObservationResponse, WeatherResponse
from app.models.weather_db import WeatherForecastDB, WeatherObservationDB

from app.models.park_db import ParkDB
from app.services.geo import distance_km


def save_forecast_snapshot(
    db: Session,
    park_id: int,
    provider_forecasts: tuple[WeatherResponse, ...],
) -> int:
    fetched_at = datetime.now(UTC)

    rows = [
        WeatherForecastDB(
            park_id=park_id,
            timestamp=forecast.timestamp,
            fetched_at=fetched_at,
            forecast_location=weather.forecast_location,
            forecast_latitude=forecast.forecast_latitude,
            forecast_longitude=forecast.forecast_longitude,
            temperature=forecast.temperature,
            wind_speed=forecast.wind_speed,
            wind_gust=forecast.wind_gust,
            wind_direction=forecast.wind_direction,
            precipitation=forecast.precipitation,
            precipitation_probability=forecast.precipitation_probability,
            cloudiness=forecast.cloudiness,
            source=forecast.source,
        )
        for weather in provider_forecasts
        for forecast in weather.forecasts
    ]

    db.add_all(rows)
    park = db.get(ParkDB, park_id)
    if park is not None:
        for row in rows:
            if row.source not in ("fmi_edited", "harmonie"):
                continue

            location = row.forecast_location.strip()
            if not location or location.casefold() == "unknown":
                continue

            if distance_km(
                park.latitude,
                park.longitude,
                row.forecast_latitude,
                row.forecast_longitude,
            ) is None:
                continue

            park.fmi_forecast_location = location
            park.fmi_forecast_latitude = row.forecast_latitude
            park.fmi_forecast_longitude = row.forecast_longitude
            break
    db.commit()

    return len(rows)


def save_observations(
    db: Session,
    weather: WeatherObservationResponse,
    weather_station_id: int,
    resolution_minutes: int | None = None,
    is_aggregated: bool = False,
    *,
    commit: bool = True,
) -> int:
    fetched_at = datetime.now(UTC)

    rows = [
        {
            "timestamp": observation.timestamp,
            "fetched_at": fetched_at,
            "observation_location": weather.observation_location,
            "weather_station_id": weather_station_id,
            "temperature": observation.temperature,
            "wind_speed": observation.wind_speed,
            "wind_gust": observation.wind_gust,
            "wind_direction": observation.wind_direction,
            "precipitation": observation.precipitation,
            "cloudiness": observation.cloudiness,
            "resolution_minutes": resolution_minutes,
            "is_aggregated": is_aggregated,
            "source": "fmi",
        }
        for observation in weather.observations
    ]

    if not rows:
        return 0

    insert_statement = insert(WeatherObservationDB).values(rows)

    statement = insert_statement.on_conflict_do_update(
        constraint="uq_weather_observations_station_timestamp",
        set_={
            "fetched_at": insert_statement.excluded.fetched_at,
            "observation_location": insert_statement.excluded.observation_location,
            "temperature": func.coalesce(
                insert_statement.excluded.temperature,
                WeatherObservationDB.temperature,
            ),
            "wind_speed": func.coalesce(
                insert_statement.excluded.wind_speed,
                WeatherObservationDB.wind_speed,
            ),
            "wind_gust": func.coalesce(
                insert_statement.excluded.wind_gust,
                WeatherObservationDB.wind_gust,
            ),
            "wind_direction": func.coalesce(
                insert_statement.excluded.wind_direction,
                WeatherObservationDB.wind_direction,
            ),
            "precipitation": func.coalesce(
                insert_statement.excluded.precipitation,
                WeatherObservationDB.precipitation,
            ),
            "cloudiness": func.coalesce(
                insert_statement.excluded.cloudiness,
                WeatherObservationDB.cloudiness,
            ),
            "resolution_minutes": insert_statement.excluded.resolution_minutes,
            "is_aggregated": insert_statement.excluded.is_aggregated,
            "source": insert_statement.excluded.source,
        },
    ).returning(WeatherObservationDB.id)

    result = db.execute(statement)
    saved_ids = result.scalars().all()

    if commit:
        db.commit()

    return len(saved_ids)


def get_latest_forecast_snapshot(
    db: Session,
    park_id: int,
) -> list[WeatherForecastDB]:
    latest_fetched_at = (
        db.query(func.max(WeatherForecastDB.fetched_at))
        .filter(WeatherForecastDB.park_id == park_id)
        .scalar()
    )

    if latest_fetched_at is None:
        return []

    return (
        db.query(WeatherForecastDB)
        .filter(
            WeatherForecastDB.park_id == park_id,
            WeatherForecastDB.fetched_at == latest_fetched_at,
        )
        .order_by(WeatherForecastDB.timestamp)
        .all()
    )


FMI_CURRENT_HOUR_FALLBACK_MAX_AGE = timedelta(minutes=40)


def get_recent_fmi_current_hour_fallback(
    db: Session,
    park_id: int,
    *,
    now: datetime,
    current_snapshot_rows: list[WeatherForecastDB],
) -> WeatherForecastDB | None:
    """Reuse a recent FMI forecast if the latest snapshot lacks this hour."""

    current_hour = now.replace(minute=0, second=0, microsecond=0)
    fmi_sources = ("fmi_edited", "harmonie")

    # Never replace FMI data from the latest snapshot.
    if any(
        row.timestamp == current_hour and row.source in fmi_sources
        for row in current_snapshot_rows
    ):
        return None

    return (
        db.query(WeatherForecastDB)
        .filter(
            WeatherForecastDB.park_id == park_id,
            WeatherForecastDB.timestamp == current_hour,
            WeatherForecastDB.source.in_(fmi_sources),
            WeatherForecastDB.fetched_at >= now - FMI_CURRENT_HOUR_FALLBACK_MAX_AGE,
            WeatherForecastDB.fetched_at <= now,
        )
        .order_by(
            WeatherForecastDB.fetched_at.desc(),
            WeatherForecastDB.id.desc(),
        )
        .first()
    )


def get_recent_ecmwf_fallback(
    db: Session,
    park_id: int,
    *,
    now: datetime,
) -> list[WeatherForecastDB]:
    """Return ECMWF points beyond 48h from a snapshot at most 2h old."""

    latest_ecmwf_fetched_at = (
        db.query(func.max(WeatherForecastDB.fetched_at))
        .filter(
            WeatherForecastDB.park_id == park_id,
            WeatherForecastDB.source == "ecmwf",
            WeatherForecastDB.fetched_at >= now - timedelta(hours=2),
            WeatherForecastDB.fetched_at <= now,
        )
        .scalar()
    )

    if latest_ecmwf_fetched_at is None:
        return []

    return (
        db.query(WeatherForecastDB)
        .filter(
            WeatherForecastDB.park_id == park_id,
            WeatherForecastDB.source == "ecmwf",
            WeatherForecastDB.fetched_at == latest_ecmwf_fetched_at,
            WeatherForecastDB.timestamp > now + timedelta(hours=48),
        )
        .order_by(WeatherForecastDB.timestamp)
        .all()
    )


def is_forecast_snapshot_fresh(
    rows: list[WeatherForecastDB],
    max_age_minutes: int = 30,
    *,
    now: datetime | None = None,
) -> bool:
    if not rows:
        return False

    if now is None:
        now = datetime.now(UTC)

    age = now - rows[0].fetched_at

    return timedelta(0) <= age <= timedelta(minutes=max_age_minutes)


def cleanup_old_forecast_snapshots(
    db: Session,
    park_id: int,
    full_history_days: int = 7,
) -> int:
    cutoff = datetime.now(UTC) - timedelta(days=full_history_days)

    hourly_snapshots = (
        db.query(func.min(WeatherForecastDB.fetched_at).label("keep_fetched_at"))
        .filter(
            WeatherForecastDB.park_id == park_id,
            WeatherForecastDB.fetched_at < cutoff,
        )
        .group_by(
            func.date_trunc(
                "hour",
                WeatherForecastDB.fetched_at,
            )
        )
        .subquery()
    )

    deleted_rows = (
        db.query(WeatherForecastDB)
        .filter(
            WeatherForecastDB.park_id == park_id,
            WeatherForecastDB.fetched_at < cutoff,
            ~WeatherForecastDB.fetched_at.in_(
                select(hourly_snapshots.c.keep_fetched_at)
            ),
        )
        .delete(
            synchronize_session=False,
        )
    )

    db.commit()

    return deleted_rows


def cleanup_old_observations(
    db: Session,
    weather_station_id: int,
    native_history_days: int = 183,
) -> int:
    cutoff = datetime.now(UTC) - timedelta(
        days=native_history_days,
    )

    deleted_rows = (
        db.query(WeatherObservationDB)
        .filter(
            WeatherObservationDB.weather_station_id == weather_station_id,
            WeatherObservationDB.timestamp < cutoff,
            WeatherObservationDB.resolution_minutes < 60,
            func.extract(
                "minute",
                WeatherObservationDB.timestamp,
            )
            != 0,
        )
        .delete(
            synchronize_session=False,
        )
    )

    (
        db.query(WeatherObservationDB)
        .filter(
            WeatherObservationDB.weather_station_id == weather_station_id,
            WeatherObservationDB.timestamp < cutoff,
            WeatherObservationDB.resolution_minutes < 60,
        )
        .update(
            {
                WeatherObservationDB.resolution_minutes: 60,
            },
            synchronize_session=False,
        )
    )

    db.commit()

    return deleted_rows

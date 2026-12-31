import type {
  CurrentReading,
  prepareCurrentConditions,
} from "@/lib/current-conditions";
import {
  formatLocalDate,
  localDateKey,
} from "@/lib/date";
import {
  formatCurrentConditionsTime as formatLocalTime,
  formatCurrentConditionsInterval,
} from "@/lib/current-conditions-time";
import { translations, type Locale } from "@/lib/i18n";
import { sourceNames } from "./DailyWeatherAvailability";
import styles from "./CurrentConditions.module.css";
import type { DailyWeatherData } from "@/lib/daily-weather";
import type { FmiForecastPoint } from "@/types/park";

interface CurrentConditionsSourcesProps {
  current: ReturnType<typeof prepareCurrentConditions>;
  nowMs: number;
  locale: Locale;
  timeZone: string;
  data: DailyWeatherData;
  fmiForecastPoint?: FmiForecastPoint | null;
}

interface ObservationGroup {
  keys: string[];
  labels: string[];
  reading: CurrentReading;
}


function formatDistance(
  distanceKm: number | null | undefined,
  locale: Locale,
): string {
  if (distanceKm == null || !Number.isFinite(distanceKm) || distanceKm < 0) {
    return "";
  }

  if (distanceKm < 0.001) {
    return locale === "fi" ? "0 metriä" : "0 meters";
  }

  const language = locale === "fi" ? "fi-FI" : "en-GB";
  if (distanceKm < 1) {
    const meters = new Intl.NumberFormat(language).format(
      Math.round(distanceKm * 1000),
    );
    return `${meters} m`;
  }

  const kilometers = new Intl.NumberFormat(language, {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(distanceKm);

  return `${kilometers} km`;
}


export default function CurrentConditionsSources({
  current,
  data,
  fmiForecastPoint,
  nowMs,
  locale,
  timeZone,
}: CurrentConditionsSourcesProps) {
  const t = translations[locale].currentConditions;

  const observationStation =
    data.observations.status === "ok" ? data.observations.data : null;
  const waterStation = data.water.status === "ok" ? data.water.data : null;

  function distanceSuffix(distanceKm: number | null | undefined) {
    const distance = formatDistance(distanceKm, locale);
    return distance ? ` — ${distance}` : "";
  }

  function isFmiForecast(source: string | null | undefined) {
    return source === "fmi_edited" || source === "harmonie";
  }

  function forecastSourceLine(
    source: string | null,
    location: string | null,
    distanceKm?: number | null,
  ) {
    if (!isFmiForecast(source)) return provider(source);

    const pointLocation = fmiForecastPoint?.location ?? location;
    const distance = distanceSuffix(fmiForecastPoint?.distance_km ?? distanceKm);

    return `${provider(source)} — ${t.forecastLocation}: ${
      pointLocation || t.unavailable
    }${distance}`;
  }

  const rainForecastPoint =
    data.forecasts.status === "ok"
      ? data.forecasts.data.forecasts.find(
          (point) =>
            point.timestamp === current.rainForecast.timestamp &&
            point.source === current.rainForecast.source,
        )
      : undefined;

  const groups = new Map<string, ObservationGroup>();

  for (const key of [
    "temperature",
    "wind",
    "gust",
    "cloud",
    "rain",
  ] as const) {
    const reading = current[key];

    if (reading.value === null || !reading.timestamp) continue;

    const groupKey = JSON.stringify([
      reading.source,
      reading.stationId,
      reading.location,
      reading.timestamp,
      reading.fetchedAt,
    ]);

    const existing = groups.get(groupKey);

    if (existing) {
      existing.keys.push(key);
      existing.labels.push(t[key]);
    } else {
      groups.set(groupKey, {
        keys: [key],
        labels: [t[key]],
        reading,
      });
    }
  }

  function displayTimestamp(timestamp: string): string {
    const instant = new Date(timestamp);
    const time = formatLocalTime(instant, timeZone, locale);

    const isSameLocalDay =
      localDateKey(instant, timeZone) ===
      localDateKey(new Date(nowMs), timeZone);

    return isSameLocalDay
      ? time
      : `${formatLocalDate(instant, timeZone, locale)} · ${time}`;
  }

  function provider(source: string | null): string {
    if (!source) return t.unavailable;

    return sourceNames[locale][source.toLowerCase()] ?? source;
  }

  function timestamps(reading: CurrentReading) {
    return (
      <p className={styles.sourceMeta}>
        {t.measured}:{" "}
        {reading.timestamp ? (
          <time data-measured="" dateTime={reading.timestamp}>
            {displayTimestamp(reading.timestamp)}
          </time>
        ) : (
          t.unavailable
        )}
        {" · "}
        {t.retrieved}:{" "}
        {reading.fetchedAt ? (
          <time dateTime={reading.fetchedAt}>
            {displayTimestamp(reading.fetchedAt)}
          </time>
        ) : (
          t.unavailable
        )}
      </p>
    );
  }

  const waterAvailable =
    current.water.value !== null && current.water.timestamp !== null;

  return (
    <details className={styles.sourceDetails} data-current-sources="">
        <summary>{t.dataSources}</summary>

      <div className={styles.sourceSection}>
        <strong>{t.observations}</strong>

        {groups.size === 0 ? (
          <p>{t.unavailable}</p>
        ) : (
          [...groups.entries()].map(([key, group]) => (
            <div key={key} data-source-fields={group.keys.join(" ")}>
                <p>
                  {provider(group.reading.source)}
                  {" — "}
                  {observationStation?.station_name || t.unavailable}
                  {distanceSuffix(observationStation?.distance_km)}
                </p>
              <p className={styles.sourceMeta}>
                {group.labels.join(", ")}
              </p>
              {timestamps(group.reading)}
            </div>
          ))
        )}
        {current.rain.value !== null && current.rain.interval && (
          <p className={styles.sourceMeta} data-rain-interval="">
            {t.rain}:{" "}
            {formatCurrentConditionsInterval(
              current.rain.interval,
              timeZone,
              locale,
            )}
          </p>
        )}
      </div>

      <div className={styles.sourceSection} data-source-fields="water">
        <strong>{t.water}</strong>

        {waterAvailable ? (
          <>
            <p>
              {provider(current.water.source)}
              {" — "}
              {current.water.location || t.unavailable}
              {distanceSuffix(waterStation?.distance_km)}
            </p>
            {timestamps(current.water)}
          </>
        ) : (
          <p>{t.unavailable}</p>
        )}
      </div>

          <div className={styles.sourceSection} data-source-fields="forecast">
        <strong>{t.forecastForNow}</strong>

        {current.forecast ? (
          <>
              <p>
                {forecastSourceLine(
                  current.forecast.source,
                  current.probability.location,
                  current.forecast.distance_km,
                )}
              </p>

            <p className={styles.sourceMeta}>
              {t.retrieved}:{" "}
              {current.probability.fetchedAt ? (
                <time
                  data-forecast-retrieved=""
                  dateTime={current.probability.fetchedAt}
                >
                  {displayTimestamp(current.probability.fetchedAt)}
                </time>
              ) : (
                t.unavailable
              )}
            </p>
          </>
        ) : (
          <p>{t.unavailable}</p>
        )}
        {fmiForecastPoint && !isFmiForecast(current.forecast?.source) && (
          <p>{forecastSourceLine("fmi_edited", fmiForecastPoint.location)}</p>
        )}
      </div>

      <div
        className={styles.sourceSection}
        data-source-fields="rain-forecast"
      >
        <strong>{t.rain} — {t.forecast}</strong>

        {current.rainForecast.timestamp &&
        current.rainForecast.interval ? (
          <>
              <p>
                {forecastSourceLine(
                  current.rainForecast.source,
                  current.rainForecast.location,
                  rainForecastPoint?.distance_km,
                )}
              </p>

            <p
              className={styles.sourceMeta}
              data-rain-forecast-interval=""
            >
              {formatCurrentConditionsInterval(
                current.rainForecast.interval,
                timeZone,
                locale,
              )}
            </p>

            <p className={styles.sourceMeta}>
              {t.retrieved}:{" "}
              {current.rainForecast.fetchedAt ? (
                <time dateTime={current.rainForecast.fetchedAt}>
                  {displayTimestamp(current.rainForecast.fetchedAt)}
                </time>
              ) : (
                t.unavailable
              )}
            </p>

            {current.rainForecast.value === null && (
              <p>{t.unavailable}</p>
            )}
          </>
        ) : (
          <p>{t.unavailable}</p>
        )}
      </div>
    </details>
  );
}
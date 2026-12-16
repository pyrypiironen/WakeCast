import { loadDailyWeather } from "@/lib/daily-weather";
import type { Locale } from "@/lib/i18n";
import type { FmiForecastPoint } from "@/types/park";
import DailyForecastView from "./DailyForecastView";

interface DailyForecastProps {
  slug: string;
  locale: Locale;
  timeZone: string;
  includeCurrentConditions?: boolean;
  fmiForecastPoint?: FmiForecastPoint | null;
}

export default async function DailyForecast({
  slug,
  locale,
  timeZone,
  includeCurrentConditions = false,
  fmiForecastPoint,
}: DailyForecastProps) {
  const data = await loadDailyWeather(slug, timeZone);

  return (
    <DailyForecastView
      slug={slug}
      locale={locale}
      timeZone={timeZone}
      data={data}
      includeCurrentConditions={includeCurrentConditions}
      fmiForecastPoint={fmiForecastPoint}
    />
  );
}
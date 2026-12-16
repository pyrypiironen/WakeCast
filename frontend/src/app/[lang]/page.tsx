import Link from "next/link";
import { notFound } from "next/navigation";

import { getParks } from "@/lib/api";
import { isLocale, translations } from "@/lib/i18n";
import type { Park } from "@/types/park";

import styles from "./Home.module.css";

// Edit this list to change which parks appear and in what order.
const HOME_PARK_ORDER = [
  "laguuni-keilis",
  "laguuni-hietsu",
  "ridenjoy",
  "halla-wake-park",
] as const;

export default async function Home({
  params,
}: {
  params: Promise<{ lang: string }>;
}) {
  const { lang } = await params;

  if (!isLocale(lang)) {
    notFound();
  }

  const t = translations[lang];
  let parks: Park[] | null = null;

  try {
    parks = await getParks();
  } catch {
    // Keep the shared navigation usable when the backend is unavailable.
  }

  const parksBySlug = new Map((parks ?? []).map((park) => [park.slug, park]));
  const orderedParks = HOME_PARK_ORDER.flatMap((slug) => {
    const park = parksBySlug.get(slug);
    return park ? [park] : [];
  });

  return (
    <section className={styles.home} aria-labelledby="home-intro">
      <p id="home-intro" className={styles.intro}>{t.homeIntro}</p>

      {parks === null ? (
        <p role="status" className="status-message">
          {t.parksUnavailable}
        </p>
      ) : orderedParks.length === 0 ? (
        <p className="status-message">{t.noParks}</p>
      ) : (
        <ul className={styles.parkList} aria-label={t.availableParks}>
          {orderedParks.map((park) => (
            <li key={park.slug}>
              <Link className={styles.parkLink} href={`/${lang}/parks/${park.slug}`}>
                <span>
                  <strong>{park.name}</strong>
                  {park.city && <span className={styles.city}>, {park.city}</span>}
                </span>
                <span className={styles.chevron} aria-hidden="true">
                  ›
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
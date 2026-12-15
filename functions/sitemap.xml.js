/**
 * Cloudflare Pages Function: /sitemap.xml
 * Uses true dataset-driven <lastmod> dates from spots.json, cities.json,
 * states.json, state_laws.json, guides.json, and mailback_partners.json
 * (never artificially bumping static pages to "today" when data hasn't changed).
 */

import {
  SITE_ORIGIN,
  normalizeSpotsList,
  matchCitySpots,
  evaluateCityQuality,
  getLatestCheckDate,
} from "./_seo_shared.js";

const BASELINE_DATE = "2026-12-15";

function maxIsoDate(dates, fallback = BASELINE_DATE) {
  const valid = dates
    .map((d) => String(d || "").trim().slice(0, 10))
    .filter((d) => /^\d{4}-\d{2}-\d{2}$/.test(d));
  if (valid.length === 0) return fallback;
  valid.sort();
  return valid[valid.length - 1];
}

export async function onRequestGet({ request, env }) {
  const url = new URL(request.url);
  const [citiesRes, spotsRes, guidesRes, statesRes, lawsRes, mailbackRes] = await Promise.all([
    env.ASSETS.fetch(new Request(`${url.origin}/data/cities.json`)),
    env.ASSETS.fetch(new Request(`${url.origin}/spots.json`)),
    env.ASSETS.fetch(new Request(`${url.origin}/data/guides.json`)).catch(() => null),
    env.ASSETS.fetch(new Request(`${url.origin}/data/states.json`)).catch(() => null),
    env.ASSETS.fetch(new Request(`${url.origin}/data/state_laws.json`)).catch(() => null),
    env.ASSETS.fetch(new Request(`${url.origin}/data/mailback_partners.json`)).catch(() => null),
  ]);

  const allCities = citiesRes.ok ? await citiesRes.json() : {};
  const rawSpots = spotsRes.ok ? await spotsRes.json() : [];
  const allGuides = guidesRes && guidesRes.ok ? await guidesRes.json() : [];
  const allStates = statesRes && statesRes.ok ? await statesRes.json() : [];
  const allLaws = lawsRes && lawsRes.ok ? await lawsRes.json() : {};
  const mailbackData = mailbackRes && mailbackRes.ok ? await mailbackRes.json() : {};
  const allSpots = normalizeSpotsList(rawSpots);

  const latestSpotDate = maxIsoDate(allSpots.map((s) => s.updatedAt));
  const latestCityDate = maxIsoDate(Object.values(allCities).map((c) => c.last_verified), latestSpotDate);
  const latestStateDate = maxIsoDate(
    Array.isArray(allStates) ? allStates.map((st) => st.updated_at) : []
  );
  const latestLawDate = maxIsoDate(
    Object.values(allLaws || {}).map((l) => l && l.last_verified),
    latestStateDate
  );
  const latestGuideDate = maxIsoDate(
    Array.isArray(allGuides) ? allGuides.map((g) => g.updated_at) : []
  );
  const latestMailbackDate = maxIsoDate([mailbackData && mailbackData.last_checked]);

  const homeLastmod = maxIsoDate([
    latestSpotDate,
    latestCityDate,
    latestStateDate,
    latestGuideDate,
    latestMailbackDate,
  ]);
  const statesHubLastmod = maxIsoDate([latestStateDate, latestLawDate]);
  const freeContainersLastmod = maxIsoDate([latestSpotDate, latestMailbackDate]);

  const urls = [
    { loc: `${SITE_ORIGIN}/`, lastmod: homeLastmod, priority: "1.0" },
    { loc: `${SITE_ORIGIN}/states/`, lastmod: statesHubLastmod, priority: "0.9" },
    { loc: `${SITE_ORIGIN}/free-sharps-containers/`, lastmod: freeContainersLastmod, priority: "0.9" },
    { loc: `${SITE_ORIGIN}/guides/`, lastmod: latestGuideDate, priority: "0.8" },
    { loc: `${SITE_ORIGIN}/business/`, lastmod: "2026-12-13", priority: "0.7" },
    { loc: `${SITE_ORIGIN}/about/`, lastmod: "2026-12-15", priority: "0.6" },
  ];

  if (Array.isArray(allStates)) {
    for (const st of allStates) {
      if (st && st.slug && st.seo_title && st.statute_citation) {
        const code = String(st.code || "").toUpperCase();
        const stSpotDates = allSpots
          .filter((sp) => sp.state === code)
          .map((sp) => sp.updatedAt);
        const stLastmod = maxIsoDate([st.updated_at, ...stSpotDates]);
        urls.push({
          loc: `${SITE_ORIGIN}/states/${st.slug}/`,
          lastmod: stLastmod,
          priority: "0.9",
        });
      }
    }
  }

  if (Array.isArray(allGuides)) {
    for (const g of allGuides) {
      if (g && g.slug && g.seo_title && Array.isArray(g.steps) && g.steps.length > 0) {
        urls.push({
          loc: `${SITE_ORIGIN}/guides/${g.slug}/`,
          lastmod: maxIsoDate([g.updated_at]),
          priority: "0.8",
        });
      }
    }
  }

  for (const cityMeta of Object.values(allCities)) {
    const citySpots = matchCitySpots(cityMeta, allSpots);
    const quality = evaluateCityQuality(cityMeta, citySpots);
    if (quality.isIndexable) {
      urls.push({
        loc: `${SITE_ORIGIN}/${cityMeta.slug}/`,
        lastmod: getLatestCheckDate(cityMeta, citySpots),
        priority: "0.9",
      });
    }
  }

  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${urls
  .map(
    (u) => `  <url>
    <loc>${u.loc}</loc>
    <lastmod>${u.lastmod}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>${u.priority}</priority>
  </url>`
  )
  .join("\n")}
</urlset>
`;

  return new Response(xml, {
    headers: {
      "Content-Type": "application/xml; charset=utf-8",
      "Cache-Control": "public, max-age=3600",
    },
  });
}

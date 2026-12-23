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
  const [citiesRes, spotsRes, guidesRes, statesRes, lawsRes, mailbackRes, ukCouncilsRes, ukPostsRes, datesRes] = await Promise.all([
    env.ASSETS.fetch(new Request(`${url.origin}/data/cities.json`)),
    env.ASSETS.fetch(new Request(`${url.origin}/spots.json`)),
    env.ASSETS.fetch(new Request(`${url.origin}/data/guides.json`)).catch(() => null),
    env.ASSETS.fetch(new Request(`${url.origin}/data/states.json`)).catch(() => null),
    env.ASSETS.fetch(new Request(`${url.origin}/data/state_laws.json`)).catch(() => null),
    env.ASSETS.fetch(new Request(`${url.origin}/data/mailback_partners.json`)).catch(() => null),
    env.ASSETS.fetch(new Request(`${url.origin}/data/uk_councils.json`)).catch(() => null),
    env.ASSETS.fetch(new Request(`${url.origin}/data/uk_posts.json`)).catch(() => null),
    env.ASSETS.fetch(new Request(`${url.origin}/data/site_dates.json`)).catch(() => null),
  ]);

  const allCities = citiesRes.ok ? await citiesRes.json() : {};
  const rawSpots = spotsRes.ok ? await spotsRes.json() : [];
  const allGuides = guidesRes && guidesRes.ok ? await guidesRes.json() : [];
  const allStates = statesRes && statesRes.ok ? await statesRes.json() : [];
  const allLaws = lawsRes && lawsRes.ok ? await lawsRes.json() : {};
  const mailbackData = mailbackRes && mailbackRes.ok ? await mailbackRes.json() : {};
  const ukCouncils = ukCouncilsRes && ukCouncilsRes.ok ? await ukCouncilsRes.json() : [];
  const ukPosts = ukPostsRes && ukPostsRes.ok ? await ukPostsRes.json() : [];
  const siteDates = datesRes && datesRes.ok ? await datesRes.json() : {};
  const sd = (path, fb) => (siteDates.static_lastmod && siteDates.static_lastmod[path]) || fb;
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
    { loc: `${SITE_ORIGIN}/free-sharps-containers/`, lastmod: sd("/free-sharps-containers/", "2026-12-17"), priority: "0.9" },
    { loc: `${SITE_ORIGIN}/sharps-disposal-kiosk/`, lastmod: sd("/sharps-disposal-kiosk/", "2026-12-17"), priority: "0.9" },
    { loc: `${SITE_ORIGIN}/mailback-kits-compare/`, lastmod: sd("/mailback-kits-compare/", "2026-12-21"), priority: "0.9" },
    { loc: `${SITE_ORIGIN}/guides/`, lastmod: latestGuideDate, priority: "0.8" },
    { loc: `${SITE_ORIGIN}/business/`, lastmod: sd("/business/", "2026-12-21"), priority: "0.7" },
    { loc: `${SITE_ORIGIN}/research/`, lastmod: sd("/research/", "2026-12-18"), priority: "0.8" },
    { loc: `${SITE_ORIGIN}/research/us-no-vehicle-households-sharps-access-2026/`, lastmod: sd("/research/us-no-vehicle-households-sharps-access-2026/", "2026-12-18"), priority: "0.8" },
    { loc: `${SITE_ORIGIN}/research/uk-nhsbsa-sharps-bins-2019-2025/`, lastmod: sd("/research/uk-nhsbsa-sharps-bins-2019-2025/", "2026-12-18"), priority: "0.8" },
    { loc: `${SITE_ORIGIN}/research/us-neiss-needlestick-injuries-2009-2025/`, lastmod: sd("/research/us-neiss-needlestick-injuries-2009-2025/", "2026-12-17"), priority: "0.8" },
    { loc: `${SITE_ORIGIN}/research/cms-partd-glp1-sharps-laws-2026/`, lastmod: sd("/research/cms-partd-glp1-sharps-laws-2026/", "2026-12-17"), priority: "0.8" },
    { loc: `${SITE_ORIGIN}/research/us-uk-sharps-disposal-data-2026/`, lastmod: sd("/research/us-uk-sharps-disposal-data-2026/", "2026-12-19"), priority: "0.8" },
    { loc: `${SITE_ORIGIN}/about/`, lastmod: sd("/about/", "2026-12-23"), priority: "0.6" },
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
      if (g && g.slug && g.seo_title && !g.index_hold && Array.isArray(g.steps) && g.steps.length > 0) {
        urls.push({
          loc: `${SITE_ORIGIN}/guides/${g.slug}/`,
          lastmod: maxIsoDate([g.updated_at]),
          priority: "0.8",
        });
      }
    }
  }

  const latestUkDate = maxIsoDate([
    ...(Array.isArray(ukCouncils) ? ukCouncils.map((c) => c.updated_at) : []),
    ...(Array.isArray(ukPosts) ? ukPosts.map((p) => p.updated_at) : []),
  ]);

  if ((Array.isArray(ukCouncils) && ukCouncils.length > 0) || (Array.isArray(ukPosts) && ukPosts.length > 0)) {
    urls.push(
      { loc: `${SITE_ORIGIN}/uk/`, lastmod: latestUkDate, priority: "0.9" },
      { loc: `${SITE_ORIGIN}/uk/councils/`, lastmod: latestUkDate, priority: "0.8" },
      { loc: `${SITE_ORIGIN}/uk/posts/`, lastmod: latestUkDate, priority: "0.8" },
      { loc: `${SITE_ORIGIN}/uk/business/`, lastmod: sd("/uk/business/", "2026-12-21"), priority: "0.7" }
    );
  }
  if (Array.isArray(ukCouncils)) {
    for (const c of ukCouncils) {
      if (c && c.slug && c.seo_title && !c.index_hold) {
        urls.push({
          loc: `${SITE_ORIGIN}/uk/councils/${c.slug}/`,
          lastmod: maxIsoDate([c.updated_at]),
          priority: "0.8",
        });
      }
    }
  }
  if (Array.isArray(ukPosts)) {
    for (const p of ukPosts) {
      if (p && p.slug && p.seo_title) {
        urls.push({
          loc: `${SITE_ORIGIN}/uk/posts/${p.slug}/`,
          lastmod: maxIsoDate([p.updated_at]),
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

/**
 * Cloudflare Pages Function: /sitemap.xml
 * Includes /, /states/, 15 state hubs from /data/states.json, /guides/,
 * every guide in /data/guides.json, /business/, /about/, and every Quality-Gate-passing city.
 */

import {
  SITE_ORIGIN,
  normalizeSpotsList,
  matchCitySpots,
  evaluateCityQuality,
  getLatestCheckDate,
} from "./_seo_shared.js";

export async function onRequestGet({ request, env }) {
  const url = new URL(request.url);
  const [citiesRes, spotsRes, guidesRes, statesRes] = await Promise.all([
    env.ASSETS.fetch(new Request(`${url.origin}/data/cities.json`)),
    env.ASSETS.fetch(new Request(`${url.origin}/spots.json`)),
    env.ASSETS.fetch(new Request(`${url.origin}/data/guides.json`)).catch(() => null),
    env.ASSETS.fetch(new Request(`${url.origin}/data/states.json`)).catch(() => null),
  ]);

  const allCities = citiesRes.ok ? await citiesRes.json() : {};
  const rawSpots = spotsRes.ok ? await spotsRes.json() : [];
  const allGuides = guidesRes && guidesRes.ok ? await guidesRes.json() : [];
  const allStates = statesRes && statesRes.ok ? await statesRes.json() : [];
  const allSpots = normalizeSpotsList(rawSpots);

  const today = new Date().toISOString().slice(0, 10);
  const urls = [
    { loc: `${SITE_ORIGIN}/`, lastmod: today, priority: "1.0" },
    { loc: `${SITE_ORIGIN}/states/`, lastmod: today, priority: "0.9" },
    { loc: `${SITE_ORIGIN}/free-sharps-containers/`, lastmod: today, priority: "0.9" },
    { loc: `${SITE_ORIGIN}/guides/`, lastmod: today, priority: "0.8" },
    { loc: `${SITE_ORIGIN}/business/`, lastmod: today, priority: "0.7" },
    { loc: `${SITE_ORIGIN}/about/`, lastmod: today, priority: "0.6" },
  ];

  if (Array.isArray(allStates)) {
    for (const st of allStates) {
      if (st && st.slug && st.seo_title && st.statute_citation) {
        urls.push({
          loc: `${SITE_ORIGIN}/states/${st.slug}/`,
          lastmod: String(st.updated_at || today).slice(0, 10),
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
          lastmod: String(g.updated_at || today).slice(0, 10),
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

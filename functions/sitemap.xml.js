/**
 * Cloudflare Pages Function: /sitemap.xml
 * Includes /, /business/, /about/, and every city in /data/cities.json that passes the Quality Gate.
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
  const [citiesRes, spotsRes] = await Promise.all([
    env.ASSETS.fetch(new Request(`${url.origin}/data/cities.json`)),
    env.ASSETS.fetch(new Request(`${url.origin}/spots.json`)),
  ]);

  const allCities = citiesRes.ok ? await citiesRes.json() : {};
  const rawSpots = spotsRes.ok ? await spotsRes.json() : [];
  const allSpots = normalizeSpotsList(rawSpots);

  const today = new Date().toISOString().slice(0, 10);
  const urls = [
    { loc: `${SITE_ORIGIN}/`, lastmod: today, priority: "1.0" },
    { loc: `${SITE_ORIGIN}/business/`, lastmod: today, priority: "0.7" },
    { loc: `${SITE_ORIGIN}/about/`, lastmod: today, priority: "0.6" },
  ];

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

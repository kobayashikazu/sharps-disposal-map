/**
 * Cloudflare Pages Function: /:city (and /:city/)
 * Edge SSR via HTMLRewriter using /spots.json + /data/cities.json + /data/mailback_partners.json.
 */

import {
  SITE_ORIGIN,
  normalizeSpotsList,
  matchCitySpots,
  evaluateCityQuality,
  formatCityLocation,
  buildSeoTitle,
  buildMetaDescription,
  renderLocalContentHtml,
  renderJsonLdScripts,
} from "./_seo_shared.js";

const RESERVED_PATHS = new Set([
  "about",
  "business",
  "free-sharps-containers",
  "guides",
  "states",
  "uk",
  "research",
  "sharps-disposal-kiosk",
  "mailback-kits-compare",
  "assets",
  "data",
  "api",
  "spots.json",
  "index.html",
  "robots.txt",
  "sitemap.xml",
  "feed.xml",
  "favicon.ico",
]);

export async function onRequestGet(context) {
  const { request, params, env, next } = context;
  const rawSlug = String(params.city || "").trim().toLowerCase();

  if (!rawSlug || RESERVED_PATHS.has(rawSlug) || rawSlug.includes(".")) {
    return next();
  }

  const url = new URL(request.url);
  if (!url.pathname.endsWith("/")) {
    return Response.redirect(`${SITE_ORIGIN}/${rawSlug}/`, 301);
  }

  const [citiesRes, spotsRes, baseHtmlRes, mailbackRes] = await Promise.all([
    env.ASSETS.fetch(new Request(`${url.origin}/data/cities.json`)),
    env.ASSETS.fetch(new Request(`${url.origin}/spots.json`)),
    env.ASSETS.fetch(new Request(`${url.origin}/index.html`)),
    env.ASSETS.fetch(new Request(`${url.origin}/data/mailback_partners.json`)).catch(() => null),
  ]);

  if (!citiesRes.ok || !baseHtmlRes.ok) {
    return next();
  }

  const allCities = await citiesRes.json();
  const cityMeta = allCities[rawSlug];

  if (!cityMeta) {
    return new Response("City sharps disposal page not found.", {
      status: 404,
      headers: { "Content-Type": "text/plain; charset=utf-8", "X-Robots-Tag": "noindex" },
    });
  }

  const rawSpots = spotsRes.ok ? await spotsRes.json() : [];
  const allSpots = normalizeSpotsList(rawSpots);
  const citySpots = matchCitySpots(cityMeta, allSpots);

  const quality = evaluateCityQuality(cityMeta, citySpots);
  if (quality.validSpotCount === 0) {
    return new Response("No verified drop-off locations available for this city yet.", {
      status: 404,
      headers: { "Content-Type": "text/plain; charset=utf-8", "X-Robots-Tag": "noindex" },
    });
  }

  let mailbackData = {};
  if (mailbackRes && mailbackRes.ok) {
    try { mailbackData = await mailbackRes.json(); } catch (_) {}
  }

  const seoTitle = buildSeoTitle(cityMeta);
  const seoDesc = buildMetaDescription(cityMeta, citySpots);
  const canonicalUrl = `${SITE_ORIGIN}/${cityMeta.slug}/`;
  const titleLoc = formatCityLocation(cityMeta);
  const h1Text = cityMeta.h1_override
    ? `${cityMeta.h1_override} (${citySpots.length} Mapped Site${citySpots.length > 1 ? "s" : ""})`
    : `Sharps, Needle & Syringe Drop-Off in ${titleLoc} (${citySpots.length} Mapped Site${citySpots.length > 1 ? "s" : ""})`;
  const leadText = `${cityMeta.trash_label}. ${cityMeta.fee_summary}`;
  const robotsMeta = quality.isIndexable ? "index, follow, max-image-preview:large, max-snippet:-1" : "noindex, follow";
  const jsonLdHtml = renderJsonLdScripts(cityMeta, citySpots);
  const localContentHtml = renderLocalContentHtml(cityMeta, citySpots, allCities, Date.now(), mailbackData);

  const cityContextScript = `<script>window.__CITY_CONTEXT__=${JSON.stringify({
    slug: cityMeta.slug,
    city: cityMeta.city,
    state: cityMeta.state,
    match_states: cityMeta.match_states || [cityMeta.state],
    match_cities: cityMeta.match_cities || [cityMeta.city],
    match_metros: cityMeta.match_metros || [],
    lat: cityMeta.lat,
    lng: cityMeta.lng,
    zoom: cityMeta.zoom || 10,
  })};</script>`;

  const rewriter = new HTMLRewriter()
    .on("title", { element(el) { el.setInnerContent(seoTitle); } })
    .on('meta[name="description"]', { element(el) { el.setAttribute("content", seoDesc); } })
    .on('meta[name="robots"]', { element(el) { el.setAttribute("content", robotsMeta); } })
    .on('link[rel="canonical"]', { element(el) { el.setAttribute("href", canonicalUrl); } })
    .on('meta[property="og:title"]', { element(el) { el.setAttribute("content", seoTitle); } })
    .on('meta[property="og:description"]', { element(el) { el.setAttribute("content", seoDesc); } })
    .on('meta[property="og:url"]', { element(el) { el.setAttribute("content", canonicalUrl); } })
    .on('meta[name="twitter:title"]', { element(el) { el.setAttribute("content", seoTitle); } })
    .on('meta[name="twitter:description"]', { element(el) { el.setAttribute("content", seoDesc); } })
    .on("head", {
      element(el) {
        el.onEndTag((endTag) => {
          endTag.before(`${jsonLdHtml}\n${cityContextScript}\n`, { html: true });
        });
      },
    })
    .on("#dynamicH1", { element(el) { el.setInnerContent(h1Text); } })
    .on("#resultCount", { element(el) { el.setInnerContent(String(citySpots.length)); } })
    .on("#dynamicLead", { element(el) { el.setInnerContent(leadText); } })
    // v6.0 Doorway Recovery: strip homepage hreflang, duplicate base JSON-LD & 2,800w homepage boilerplate
    .on('link[rel="alternate"][hreflang]', { element(el) { el.remove(); } })
    .on("#base-webapp-jsonld, #base-howto-jsonld, #base-faq-jsonld", { element(el) { el.remove(); } })
    .on("#decisionRoutePanel, #home-tools-strip, #container-calc, #mailback-compare, #myth-hub, #qa-guides, #us-faq, #home-travel-privacy, #report-site", { element(el) { el.remove(); } })
    .on("#ssr-city-content", { element(el) { el.setInnerContent(localContentHtml, { html: true }); } });

  const rewritten = rewriter.transform(baseHtmlRes);
  const headers = new Headers(rewritten.headers);
  headers.set("Content-Type", "text/html; charset=utf-8");
  headers.set("Cache-Control", "public, max-age=300, s-maxage=3600");
  headers.set("X-City-Quality-Gate", quality.isIndexable ? "PASS" : `NOINDEX:${quality.reasons.join(",")}`);
  if (!quality.isIndexable) headers.set("X-Robots-Tag", "noindex, follow");

  return new Response(rewritten.body, { status: 200, headers });
}

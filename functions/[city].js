/**
 * Cloudflare Pages Function: /:city (and /:city/)
 * v6.1 First-Principles Fix:
 *  - Fetches `/` (200 OK) instead of `/index.html` (which returns 308 on Cloudflare Pages and bypassed SSR!)
 *  - Validates `cityMeta` and `validSpotCount > 0` BEFORE any 301 redirect (eliminates 301 -> 404 chains)
 *  - Normalizes both case and trailing slash in 1 hop (`url.pathname !== /${cityMeta.slug}/` -> 301)
 *  - Returns styled 404.html with `X-Robots-Tag: noindex, follow` for unknown single-segment paths
 *  - Passes `allSpots` into `renderLocalContentHtml` so `otherCities` never links to noindex cities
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
  "404.html",
  "robots.txt",
  "sitemap.xml",
  "feed.xml",
  "favicon.ico",
]);

async function buildNotFoundResponse(env, origin) {
  try {
    const res404 = await env.ASSETS.fetch(new Request(`${origin}/404.html`));
    if (res404.ok) {
      return new Response(res404.body, {
        status: 404,
        headers: {
          "Content-Type": "text/html; charset=utf-8",
          "X-Robots-Tag": "noindex, follow",
          "Cache-Control": "public, max-age=300",
        },
      });
    }
  } catch (_) {}
  return new Response(
    '<!DOCTYPE html><html lang="en-US"><head><meta charset="UTF-8"><meta name="robots" content="noindex, follow"><title>404 Not Found</title></head><body><h1>404 — Page Not Found</h1><p><a href="/">Return to US Sharps Disposal Map</a></p></body></html>',
    {
      status: 404,
      headers: {
        "Content-Type": "text/html; charset=utf-8",
        "X-Robots-Tag": "noindex, follow",
      },
    }
  );
}

export async function onRequestGet(context) {
  const { request, params, env, next } = context;
  const rawSlug = String(params.city || "").trim().toLowerCase();

  if (!rawSlug || RESERVED_PATHS.has(rawSlug) || rawSlug.includes(".")) {
    return next();
  }

  const url = new URL(request.url);

  const [citiesRes, spotsRes, baseHtmlRes, mailbackRes] = await Promise.all([
    env.ASSETS.fetch(new Request(`${url.origin}/data/cities.json`)),
    env.ASSETS.fetch(new Request(`${url.origin}/spots.json`)),
    env.ASSETS.fetch(new Request(`${url.origin}/`)),
    env.ASSETS.fetch(new Request(`${url.origin}/data/mailback_partners.json`)).catch(() => null),
  ]);

  if (!citiesRes.ok || !baseHtmlRes.ok) {
    return buildNotFoundResponse(env, url.origin);
  }

  const allCities = await citiesRes.json();
  const cityMeta = allCities[rawSlug];
  if (!cityMeta) {
    return buildNotFoundResponse(env, url.origin);
  }

  const rawSpots = spotsRes.ok ? await spotsRes.json() : [];
  const allSpots = normalizeSpotsList(rawSpots);
  const citySpots = matchCitySpots(cityMeta, allSpots);

  const quality = evaluateCityQuality(cityMeta, citySpots);
  if (quality.validSpotCount === 0) {
    return buildNotFoundResponse(env, url.origin);
  }

  const expectedPath = `/${cityMeta.slug}/`;
  if (url.pathname !== expectedPath) {
    const isLocal = url.hostname === "localhost" || url.hostname === "127.0.0.1";
    const destOrigin = isLocal ? url.origin : SITE_ORIGIN;
    return Response.redirect(`${destOrigin}${expectedPath}`, 301);
  }

  let mailbackData = {};
  if (mailbackRes && mailbackRes.ok) {
    try { mailbackData = await mailbackRes.json(); } catch (_) {}
  }

  const seoTitle = buildSeoTitle(cityMeta);
  const seoDesc = buildMetaDescription(cityMeta, citySpots);
  const canonicalUrl = `${SITE_ORIGIN}${expectedPath}`;
  const titleLoc = formatCityLocation(cityMeta);
  const h1Text = cityMeta.h1_override
    ? `${cityMeta.h1_override} (${citySpots.length} Mapped Site${citySpots.length > 1 ? "s" : ""})`
    : `Sharps, Needle & Syringe Drop-Off in ${titleLoc} (${citySpots.length} Mapped Site${citySpots.length > 1 ? "s" : ""})`;
  const leadText = `${cityMeta.trash_label}. ${cityMeta.fee_summary}`;
  const robotsMeta = quality.isIndexable ? "index, follow, max-image-preview:large, max-snippet:-1" : "noindex, follow";
  const jsonLdHtml = renderJsonLdScripts(cityMeta, citySpots);
  const localContentHtml = renderLocalContentHtml(cityMeta, citySpots, allCities, Date.now(), mailbackData, allSpots);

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

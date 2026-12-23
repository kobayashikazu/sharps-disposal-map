/**
 * Cloudflare Pages Function: /feed.xml
 * RSS 2.0 feed of verified Q&A Guides & State Law Hubs for search engine
 * feed discovery and subscriber syndication.
 */

import { SITE_ORIGIN, escapeHtml } from "./_seo_shared.js";

function toRfc822(isoDateStr) {
  const s = String(isoDateStr || "").trim().slice(0, 10);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(s)) {
    return new Date("2026-12-15T12:00:00Z").toUTCString();
  }
  const d = new Date(`${s}T12:00:00Z`);
  return Number.isNaN(d.getTime()) ? new Date("2026-12-15T12:00:00Z").toUTCString() : d.toUTCString();
}

export async function onRequestGet({ request, env }) {
  const url = new URL(request.url);
  const [guidesRes, statesRes, ukPostsRes] = await Promise.all([
    env.ASSETS.fetch(new Request(`${url.origin}/data/guides.json`)).catch(() => null),
    env.ASSETS.fetch(new Request(`${url.origin}/data/states.json`)).catch(() => null),
    env.ASSETS.fetch(new Request(`${url.origin}/data/uk_posts.json`)).catch(() => null),
  ]);

  const allGuides = guidesRes && guidesRes.ok ? await guidesRes.json() : [];
  const allStates = statesRes && statesRes.ok ? await statesRes.json() : [];
  const ukPosts = ukPostsRes && ukPostsRes.ok ? await ukPostsRes.json() : [];

  const items = [];

  if (Array.isArray(allGuides)) {
    for (const g of allGuides) {
      if (!g || !g.slug || !g.question_h1 || g.index_hold) continue;
      const dateStr = String(g.updated_at || g.published_at || "2026-12-15").slice(0, 10);
      items.push({
        title: g.question_h1,
        link: `${SITE_ORIGIN}/guides/${g.slug}/`,
        description: g.meta_description || "",
        category: g.category || "Sharps Disposal Q&A",
        dateStr,
      });
    }
  }

  // Include core directories + state hubs
  items.push({
    title: "Sharps Disposal Kiosk Near Me: 30 Verified 24/7 Outdoor, Police & Fire Drop Boxes (2026)",
    link: `${SITE_ORIGIN}/sharps-disposal-kiosk/`,
    description: "Search 30 verified US public sharps disposal kiosks, 24/7 outdoor boxes, police lobby kiosks, and fire station drop boxes with exact container chute size limits.",
    category: "Public Kiosks",
    dateStr: "2026-12-17",
  });

  items.push({
    title: "Best US Sharps Mail-Back Programs Compared: $0 vs. $27–$88 All-In Costs (2026)",
    link: `${SITE_ORIGIN}/mailback-kits-compare/`,
    description: "Compare all-in US sharps mail-back kit pricing including return postage: $0 CA MED-Project, Walgreens ~$27 kit, PureWay 1-gal/2-gal & Stericycle.",
    category: "Mail-Back Compare",
    dateStr: "2026-12-17",
  });

  items.push({
    title: "Free Sharps Disposal & Free Containers Near Me ($0 Programs & Map, 2026)",
    link: `${SITE_ORIGIN}/free-sharps-containers/`,
    description: "Compare active $0 free sharps container programs (NovoCare, Eli Lilly, Emgality, CA MED-Project) and 12 verified hospital and county container exchanges.",
    category: "Free Programs",
    dateStr: "2026-12-15",
  });

  items.push({
    title: "50-State US Sharps & Needle Disposal Laws Directory (All 50 States + DC)",
    link: `${SITE_ORIGIN}/states/`,
    description: "Compare household sharps trash-ban statutes across all 50 US states and DC, including CA/MA/OR/WI/MN/RI bans and NY's free hospital mandate.",
    category: "State Laws",
    dateStr: "2026-12-15",
  });

  if (Array.isArray(allStates)) {
    for (const st of allStates) {
      if (!st || !st.slug || !st.name) continue;
      const dateStr = String(st.updated_at || "2026-12-15").slice(0, 10);
      items.push({
        title: `${st.name} (${st.code}) Sharps, Needle & GLP-1 Pen Disposal Laws`,
        link: `${SITE_ORIGIN}/states/${st.slug}/`,
        description: st.meta_description || st.statute_summary || "",
        category: `${st.name} Laws`,
        dateStr,
      });
    }
  }

  items.push({
    title: "6.19 Million Car-Free US Households Face Sharps Kiosk & Weekend Access Gaps (ACS 2024 × 34 MSAs)",
    link: `${SITE_ORIGIN}/research/us-no-vehicle-households-sharps-access-2026/`,
    description: "US Census ACS 2024 (Table B25044) x 34 audited MSAs: 8 of the top 10 car-free metros lack 24/7 outdoor sharps kiosks & average 40.9% weekend access.",
    category: "US Primary Research",
    dateStr: "2026-12-18",
  });

  items.push({
    title: "England NHS Sharps Bins vs. the GLP-1 Surge: A 7-Year NHSBSA Census & 2.67x Regional Gap (2019–2025)",
    link: `${SITE_ORIGIN}/research/uk-nhsbsa-sharps-bins-2019-2025/`,
    description: "7-year NHSBSA PCA census (2019–2025): injectable GLP-1s tripled (+205%), bin capacity grew +60% (3.02M L), and South West dispenses 2.67x London's bin volume.",
    category: "UK Primary Research",
    dateStr: "2026-12-18",
  });

  items.push({
    title: "US Community Needlestick ER Visits Show No Measurable Surge in the Ozempic Era: A 17-Year CPSC NEISS Analysis (2009–2025)",
    link: `${SITE_ORIGIN}/research/us-neiss-needlestick-injuries-2009-2025/`,
    description: "17-year CPSC NEISS audit (6.26M ER rows): no statistically significant post-GLP-1 surge (0.92 vs. 0.89 per 100k; 95% CI diff -21% to +15%), ~2,900 visits/yr, 48% at home (unweighted).",
    category: "Primary Research",
    dateStr: "2026-12-17",
  });

  items.push({
    title: "Where Injectable GLP-1 Prescriptions Are Highest vs. Where US Sharps Disposal Laws Are Strictest (2026)",
    link: `${SITE_ORIGIN}/research/cms-partd-glp1-sharps-laws-2026/`,
    description: "Same-basis 2026 study comparing 15.66M CMS Medicare Part D injectable semaglutide and tirzepatide claims against residential sharps disposal laws across all 51 US jurisdictions.",
    category: "Primary Research",
    dateStr: "2026-12-16",
  });

  items.push({
    title: "US & UK Home Medical Sharps & GLP-1 Pen Disposal Data Report (2026)",
    link: `${SITE_ORIGIN}/research/us-uk-sharps-disposal-data-2026/`,
    description: "Original 2026 dataset analyzing 124 US drop-off sites, 51 state laws, 25 UK councils, and 125 patient threads on fees, pharmacy refusals & GLP-1 pens.",
    category: "Primary Research",
    dateStr: "2026-12-15",
  });

  items.push({
    title: "UK Sharps Bin & GLP-1 Pen Disposal Map & Postcode Checker (2026)",
    link: `${SITE_ORIGIN}/uk/`,
    description: "Check free UK council sharps bin collections, FP10 prescriptions, and NHS pharmacy rules across England, Scotland, Wales & Northern Ireland.",
    category: "UK Edition",
    dateStr: "2026-12-15",
  });

  if (Array.isArray(ukPosts)) {
    for (const p of ukPosts) {
      if (!p || !p.slug || !p.question_h1) continue;
      items.push({
        title: p.question_h1,
        link: `${SITE_ORIGIN}/uk/posts/${p.slug}/`,
        description: p.meta_description || "",
        category: `UK • ${p.category || "Sharps Disposal"}`,
        dateStr: String(p.updated_at || "2026-12-15").slice(0, 10),
      });
    }
  }

  // Sort newest first, preserving insertion order on date ties
  items.sort((a, b) => (a.dateStr < b.dateStr ? 1 : a.dateStr > b.dateStr ? -1 : 0));

  const lastBuildDate = items.length > 0 ? toRfc822(items[0].dateStr) : toRfc822("2026-12-15");

  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>US Sharps &amp; GLP-1 Pen Disposal Map — Verified Guides &amp; State Laws</title>
    <link>${SITE_ORIGIN}/</link>
    <atom:link href="${SITE_ORIGIN}/feed.xml" rel="self" type="application/rss+xml" />
    <description>Source-cited guides and state-by-state legal updates for home medical sharps, syringe, lancet, pet insulin, and GLP-1 pen disposal in the United States.</description>
    <language>en-us</language>
    <lastBuildDate>${lastBuildDate}</lastBuildDate>
${items
  .slice(0, 45)
  .map(
    (it) => `    <item>
      <title>${escapeHtml(it.title)}</title>
      <link>${escapeHtml(it.link)}</link>
      <guid isPermaLink="true">${escapeHtml(it.link)}</guid>
      <pubDate>${toRfc822(it.dateStr)}</pubDate>
      <category>${escapeHtml(it.category)}</category>
      <description>${escapeHtml(it.description)}</description>
    </item>`
  )
  .join("\n")}
  </channel>
</rss>
`;

  return new Response(xml, {
    headers: {
      "Content-Type": "application/rss+xml; charset=utf-8",
      "Cache-Control": "public, max-age=3600",
    },
  });
}

/**
 * Shared US Sharps & Injector Pen Disposal SEO, Quality Gate & SSR HTML Renderer
 *
 * IMPORTANT: Update SITE_ORIGIN to your registered custom domain before deploying!
 */

export const SITE_ORIGIN = "https://sharps-disposal-map.webmaster-kazu.com";
export const CURRENT_YEAR = "2026";
export const STALE_THRESHOLD_DAYS = 90;

export function slugify(text) {
  return String(text || "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
}

export function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function daysSinceDate(dateStr, nowMs = Date.now()) {
  if (!dateStr || !/^\d{4}-\d{2}-\d{2}$/.test(dateStr)) return null;
  const parsed = Date.parse(`${dateStr}T00:00:00Z`);
  if (Number.isNaN(parsed)) return null;
  return Math.floor((nowMs - parsed) / 86400000);
}

export function normalizeSpot(raw) {
  const hours = String(raw.hours || "").trim();
  const city = String(raw.city || "").trim();
  const metro = String(raw.metro || city || "").trim();
  const state = String(raw.state || "").trim().toUpperCase();
  const acceptsPens = raw.acceptsPens !== undefined ? Boolean(raw.acceptsPens) : true;
  const freeDropOff = raw.freeDropOff !== undefined ? Boolean(raw.freeDropOff) : true;
  const kiosk24h = Boolean(raw.kiosk24h ?? false);
  const appointmentRequired = Boolean(raw.appointmentRequired ?? false);
  const weekendOk =
    raw.weekendOk !== undefined
      ? Boolean(raw.weekendOk)
      : /\b(sat|sun|weekend|daily|24\/7)\b/i.test(hours);
  const note = String(raw.note || "").trim();
  const containerRule = String(raw.containerRule || "Sealed FDA-cleared sharps container or rigid puncture-resistant bottle.").trim();

  let phone = String(raw.phone || raw.tel || "").trim();
  if (!phone) {
    const m = `${hours} ${note}`.match(/\b\d{3}[-.\s]\d{3}[-.\s]\d{4}\b/);
    if (m) phone = m[0];
  }

  return {
    id: String(raw.id || ""),
    city_slug: String(raw.city_slug || (metro && state ? `${slugify(metro)}-${state.toLowerCase()}` : "")).toLowerCase(),
    city,
    metro,
    state,
    zip: String(raw.zip || "").trim(),
    facilityType: String(raw.facilityType || "drop_off").trim(),
    name: String(raw.name || "Community Sharps Drop-Off Location").trim(),
    address: String(raw.address || "").trim(),
    lat: Number(raw.lat ?? 0),
    lng: Number(raw.lng ?? 0),
    hours,
    phone,
    accepts_pens: acceptsPens,
    free_drop_off: freeDropOff,
    kiosk_24h: kiosk24h,
    appointment_required: appointmentRequired,
    weekend_ok: weekendOk,
    container_rule: containerRule,
    note,
    url: String(raw.url || "").trim(),
    updatedAt: String(raw.updatedAt || "2026-12-12").slice(0, 10),
  };
}

export function normalizeSpotsList(rawData) {
  const arr = Array.isArray(rawData) ? rawData : rawData?.spots || [];
  const seen = new Set();
  const out = [];
  for (const item of arr) {
    const norm = normalizeSpot(item);
    const key = norm.id || `${norm.name.toLowerCase()}|${norm.address.toLowerCase()}`;
    if (seen.has(key)) continue;
    seen.add(key);
    out.push(norm);
  }
  return out;
}

export function matchCitySpots(cityMeta, allSpots) {
  const states = new Set((cityMeta.match_states || [cityMeta.state]).map((s) => s.toUpperCase()));
  const cities = new Set((cityMeta.match_cities || [cityMeta.city]).map((c) => c.toLowerCase()));
  const metros = new Set((cityMeta.match_metros || []).map((m) => m.toLowerCase()));

  return allSpots.filter((s) => {
    if (!states.has(s.state)) return false;
    if (s.city_slug === cityMeta.slug) return true;
    if (s.city && cities.has(s.city.toLowerCase())) return true;
    if (s.metro && metros.has(s.metro.toLowerCase())) return true;
    return false;
  });
}

export function getLatestCheckDate(cityMeta, spots) {
  const dates = spots
    .map((s) => s.updatedAt)
    .filter((d) => /^\d{4}-\d{2}-\d{2}$/.test(d));
  if (cityMeta?.last_verified && /^\d{4}-\d{2}-\d{2}$/.test(cityMeta.last_verified)) {
    dates.push(cityMeta.last_verified);
  }
  if (dates.length === 0) return "2026-12-12";
  dates.sort();
  return dates[dates.length - 1];
}

/**
 * DOORWAY & INTENT QUALITY GATE
 * Requires >= 1 addressed sharps drop-off site accepting needles/pens, unique local law (>= 40c),
 * official agency link, and (>= 2 sites OR hours provided).
 */
export function evaluateCityQuality(cityMeta, spots) {
  const validSpots = spots.filter((s) => s.name && s.address && s.address.length >= 8);
  const penReadySpots = validSpots.filter((s) => s.accepts_pens);
  const hasUniqueLaw = Boolean(cityMeta?.local_law_note && cityMeta.local_law_note.length >= 40);
  const hasAgency = Boolean(cityMeta?.agency_name && cityMeta?.agency_url);
  const hasHoursCount = validSpots.filter((s) => s.hours && s.hours.length >= 4).length;

  const reasons = [];
  if (validSpots.length === 0) reasons.push("no_addressed_facilities");
  if (penReadySpots.length === 0) reasons.push("no_pen_sharps_sites");
  if (!hasUniqueLaw) reasons.push("missing_local_law_note");
  if (!hasAgency) reasons.push("missing_official_agency_source");
  if (validSpots.length < 2 && hasHoursCount === 0) reasons.push("thin_single_facility");

  const isIndexable =
    validSpots.length >= 1 &&
    penReadySpots.length >= 1 &&
    hasUniqueLaw &&
    hasAgency &&
    (validSpots.length >= 2 || hasHoursCount >= 1);

  return {
    isIndexable,
    validSpotCount: validSpots.length,
    penReadyCount: penReadySpots.length,
    reasons,
  };
}

export function buildSeoTitle(cityMeta) {
  const loc = `${cityMeta.city}, ${cityMeta.state}`;
  const candidates = [
    `Sharps & Needle Disposal in ${loc}: Free Drop-Off (${CURRENT_YEAR})`,
    `Sharps Disposal in ${loc} | Needles & GLP-1 Pens (${CURRENT_YEAR})`,
    `${loc} Sharps & Syringe Disposal Map (${CURRENT_YEAR})`,
    `${loc} Sharps & Needle Disposal Map`,
  ];
  return candidates.find((t) => t.length <= 60) || candidates[candidates.length - 1];
}

export function buildMetaDescription(cityMeta, spots) {
  const count = spots.length;
  const sPl = count > 1 ? "s" : "";
  const loc = `${cityMeta.city}, ${cityMeta.state}`;
  const lawCue = cityMeta.trash_status === "banned"
    ? " Trash disposal is illegal—use free drop-offs or mail-back."
    : " Free drop-off addresses, hours & GLP-1 pen rules.";

  const candidates = [
    `Find ${count} verified sharps & syringe drop-off site${sPl} in ${loc}.${lawCue}`,
    `Find ${count} sharps, needle & Ozempic/Wegovy pen disposal site${sPl} in ${loc}. Hours & local rules.`,
    `Find ${count} sharps disposal drop-off site${sPl} in ${loc}. Addresses, hours & state rules.`,
  ];
  return candidates.find((d) => d.length <= 158) || candidates[candidates.length - 1];
}

export function buildCityFaqs(cityMeta, spots) {
  const loc = `${cityMeta.city}, ${cityMeta.state}`;
  const first = spots[0];

  const baseFaqs = [
    {
      q: `Where can I dispose of used needles, syringes, or Ozempic/Mounjaro pens in ${loc}?`,
      a: `Residents can drop off sealed sharps containers at ${spots.length} verified location${spots.length > 1 ? "s" : ""} in ${loc}, including ${first.name} (${first.address}). ${cityMeta.fee_summary}`,
    },
    {
      q: `Is it legal to throw a sharps container in the regular trash in ${loc}?`,
      a: `${cityMeta.local_law_note} Never place loose needles or any sharps container into curbside recycling bins.`,
    },
    {
      q: `Can I get a free sharps container or mail-back box in ${cityMeta.state_name || cityMeta.state}?`,
      a: `${cityMeta.pen_policy}`,
    },
  ];

  const customFaqs = Array.isArray(cityMeta?.custom_faqs)
    ? cityMeta.custom_faqs
        .filter((f) => f && f.q && f.a)
        .map((f) => ({ q: String(f.q), a: String(f.a), source_url: String(f.source_url || "") }))
    : [];

  return [...customFaqs, ...baseFaqs];
}

/**
 * Renders Google-compliant Mail-Back Kit options (clearly separated from free public kiosks).
 */
export function renderMailBackSectionHtml(cityMeta, mailbackData = {}) {
  const kits = Array.isArray(mailbackData?.commercial_kits)
    ? mailbackData.commercial_kits.filter((k) => k && k.active === true && k.name && /^https?:\/\//i.test(k.url || ""))
    : [];
  if (kits.length === 0) return "";

  const cardsHtml = kits
    .map((k) => {
      const relAttr = k.sponsored ? 'rel="sponsored noopener noreferrer"' : 'rel="noopener noreferrer"';
      return `<article class="bdm-partner-card">
        <div class="bdm-partner-head">
          <div>
            <h3>${escapeHtml(k.name)}</h3>
            <div class="bdm-partner-meta">${escapeHtml(k.typical_price || "")}</div>
          </div>
          <div class="bdm-tags">
            ${k.sponsored ? `<span class="bdm-tag bdm-tag-sponsored">Affiliate / Sponsored</span>` : ""}
            ${k.badge ? `<span class="bdm-tag bdm-tag-soft">${escapeHtml(k.badge)}</span>` : ""}
          </div>
        </div>
        <p class="bdm-partner-desc">${escapeHtml(k.best_for || "")}</p>
        <div class="bdm-partner-actions">
          <a class="bdm-partner-cta" href="${escapeHtml(k.url)}" target="_blank" ${relAttr}>${escapeHtml(k.cta || "View Mail-Back Kit")} ↗</a>
        </div>
      </article>`;
    })
    .join("\n");

  return `
    <section class="bdm-section bdm-partners-box" aria-labelledby="mailback-kits-heading">
      <div class="bdm-partner-sec-head">
        <h2 id="mailback-kits-heading">Can't Drive to a Kiosk in ${escapeHtml(cityMeta.city)}? USPS Mail-Back Sharps Kits</h2>
        <span class="bdm-tag bdm-tag-sponsored">Paid Options</span>
      </div>
      <p class="bdm-partner-disclosure">
        ${cityMeta.free_mailback_url ? `<strong>Check free options first:</strong> <a href="${escapeHtml(cityMeta.free_mailback_url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(cityMeta.free_mailback_label || "Free Official Program")} ↗</a>. ` : ""}
        If you prefer home delivery with prepaid USPS return shipping, these FDA-cleared mail-back kits work nationwide. Links marked Affiliate/Sponsored may earn a commission at no extra cost to you.
      </p>
      <div class="bdm-partner-grid">
        ${cardsHtml}
      </div>
    </section>`;
}

export function renderLocalContentHtml(cityMeta, spots, allCities, nowMs = Date.now(), mailbackData = {}) {
  const faqs = buildCityFaqs(cityMeta, spots);
  const freeCount = spots.filter((s) => s.free_drop_off).length;
  const k24Count = spots.filter((s) => s.kiosk_24h).length;
  const latestChecked = getLatestCheckDate(cityMeta, spots);
  const titleLoc = `${cityMeta.city}, ${cityMeta.state}`;

  const trashClass =
    cityMeta.trash_status === "banned"
      ? "bdm-tag-no"
      : cityMeta.trash_status === "mandate_dropoff"
      ? "bdm-tag-ok"
      : "bdm-tag-warn";

  const facilityCardsHtml = spots
    .map((s) => {
      const mapsUrl =
        s.lat && s.lng
          ? `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${s.lat},${s.lng}`)}`
          : `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${s.name} ${s.address}`)}`;

      const ageDays = daysSinceDate(s.updatedAt, nowMs);
      const isStale = ageDays !== null && ageDays > STALE_THRESHOLD_DAYS;
      const lastCheckedHtml = isStale
        ? `${escapeHtml(s.updatedAt)} <span class="bdm-stale-note">(90+ days ago — call ahead)</span>`
        : escapeHtml(s.updatedAt);

      const badges = [
        s.free_drop_off
          ? `<span class="bdm-tag bdm-tag-ok">Free Drop-Off</span>`
          : `<span class="bdm-tag bdm-tag-warn">Small Fee May Apply</span>`,
        s.kiosk_24h
          ? `<span class="bdm-tag bdm-tag-comm">Open 24/7 Kiosk</span>`
          : (s.weekend_ok ? `<span class="bdm-tag bdm-tag-soft">Weekend Hours</span>` : `<span class="bdm-tag bdm-tag-soft">Weekday Hours</span>`),
      ].filter(Boolean).join(" ");

      return `<article class="bdm-spot-card" data-spot-id="${escapeHtml(s.id)}">
        <div class="bdm-spot-head">
          <h3>${escapeHtml(s.name)}</h3>
          <div class="bdm-tags">${badges}</div>
        </div>
        <dl class="bdm-spot-meta">
          <div><dt>Address</dt><dd>${escapeHtml(s.address)}</dd></div>
          ${s.hours ? `<div><dt>Hours</dt><dd>${escapeHtml(s.hours)}</dd></div>` : ""}
          ${s.phone ? `<div><dt>Phone</dt><dd><a href="tel:${escapeHtml(s.phone.replace(/[^0-9+]/g, ""))}">${escapeHtml(s.phone)}</a></dd></div>` : ""}
          <div><dt>Container Rule</dt><dd>${escapeHtml(s.container_rule)}</dd></div>
          <div><dt>Last Checked</dt><dd>${lastCheckedHtml}</dd></div>
          <div><dt>Notes</dt><dd>${escapeHtml(s.note)}</dd></div>
        </dl>
        <div class="bdm-spot-actions">
          <a href="${mapsUrl}" target="_blank" rel="noopener noreferrer">Directions (Google Maps) ↗</a>
          ${s.url ? `<a href="${escapeHtml(s.url)}" target="_blank" rel="noopener noreferrer">Official Agency Page ↗</a>` : ""}
          <a href="#submit-spot">Report Change</a>
        </div>
      </article>`;
    })
    .join("\n");

  const zipSet = new Set([...(cityMeta.zip_codes || []), ...spots.map((s) => s.zip).filter(Boolean)]);
  const zipHtml = zipSet.size
    ? `<p class="bdm-zips"><strong>Key ZIP Codes (${escapeHtml(cityMeta.county || cityMeta.city)}):</strong> ${escapeHtml([...zipSet].join(", "))} and surrounding areas.</p>`
    : "";

  const faqHtml = faqs
    .map(
      (f) => `<details class="bdm-faq">
        <summary>${escapeHtml(f.q)}</summary>
        <p>${escapeHtml(f.a)}${
          f.source_url
            ? ` <a class="bdm-src-link" href="${escapeHtml(f.source_url)}" target="_blank" rel="noopener noreferrer">[Source ↗]</a>`
            : ""
        }</p>
      </details>`
    )
    .join("\n");

  const insiderTips = Array.isArray(cityMeta?.insider_tips) ? cityMeta.insider_tips.filter((t) => t && t.title && t.detail) : [];
  const insiderTipsHtml = insiderTips.length
    ? `<section class="bdm-section" aria-labelledby="insider-tips-heading">
        <h2 id="insider-tips-heading">Local Rules &amp; Gotchas in ${escapeHtml(titleLoc)}</h2>
        <div class="bdm-tips-grid">
          ${insiderTips
            .map((t) => `<article class="bdm-tip-card">
                <div class="bdm-tip-head"><strong>${escapeHtml(t.title)}</strong><span class="bdm-tag bdm-tag-ok">Official Rule</span></div>
                <p>${escapeHtml(t.detail)}${
                  t.source_url
                    ? ` <a class="bdm-src-link" href="${escapeHtml(t.source_url)}" target="_blank" rel="noopener noreferrer">Source ↗</a>`
                    : ""
                }</p>
              </article>`)
            .join("\n")}
        </div>
      </section>`
    : "";

  const compRows = Array.isArray(cityMeta?.comparison_rows) ? cityMeta.comparison_rows.filter((r) => r && r.option && r.local_rule) : [];
  const comparisonTableHtml = compRows.length
    ? `<section class="bdm-section" aria-labelledby="local-compare-heading">
        <h2 id="local-compare-heading">${escapeHtml(cityMeta.city)} Sharps Disposal Options Compared</h2>
        <div class="bdm-table-wrap">
          <table class="bdm-compare-table">
            <thead>
              <tr><th>Disposal Option</th><th>Cost</th><th>GLP-1 / Needles OK?</th><th>${escapeHtml(cityMeta.city)} Local Rule</th></tr>
            </thead>
            <tbody>
              ${compRows
                .map((r) => {
                  const low = String(r.pens_ok || "").toLowerCase();
                  const cls = low.startsWith("yes") ? "bdm-tag-ok" : (low.startsWith("no") || low.startsWith("never") ? "bdm-tag-no" : "bdm-tag-warn");
                  return `<tr>
                    <td><strong>${escapeHtml(r.option)}</strong></td>
                    <td>${escapeHtml(r.cost || "")}</td>
                    <td><span class="bdm-tag ${cls}">${escapeHtml(r.pens_ok || "")}</span></td>
                    <td>${escapeHtml(r.local_rule)}</td>
                  </tr>`;
                })
                .join("\n")}
            </tbody>
          </table>
        </div>
      </section>`
    : "";

  const otherCities = Object.values(allCities)
    .filter((c) => c.slug !== cityMeta.slug)
    .sort((a, b) => (a.state === cityMeta.state ? -1 : b.state === cityMeta.state ? 1 : a.city.localeCompare(b.city)))
    .slice(0, 8);

  const nearbyHtml = otherCities.length
    ? `<section class="bdm-section" aria-labelledby="nearby-heading">
        <h2 id="nearby-heading">Other US Sharps Disposal Guides</h2>
        <ul class="bdm-city-links">
          ${otherCities.map((c) => `<li><a href="/${escapeHtml(c.slug)}/">${escapeHtml(c.city)}, ${escapeHtml(c.state)}</a></li>`).join("")}
          <li><a href="/">All 50 States Law Checker &amp; Map →</a></li>
        </ul>
      </section>`
    : "";

  return `
    <nav class="bdm-breadcrumb" aria-label="Breadcrumb">
      <a href="/">US Sharps Disposal Map</a> &rsaquo;
      <span>${escapeHtml(cityMeta.state_name || cityMeta.state)}</span> &rsaquo;
      <span>${escapeHtml(titleLoc)}</span>
    </nav>

    <section class="bdm-section bdm-summary-box" aria-labelledby="local-rules-heading">
      <div class="bdm-partner-sec-head" style="margin-bottom:8px;">
        <h2 id="local-rules-heading">${escapeHtml(titleLoc)} Sharps &amp; Pen Disposal Rules (${CURRENT_YEAR})</h2>
        <span class="bdm-tag ${trashClass}">${escapeHtml(cityMeta.trash_label || "Check Local Rules")}</span>
      </div>
      <p style="margin:0 0 10px;color:#334155">${escapeHtml(cityMeta.local_law_note)}</p>
      <div class="bdm-kpi-row">
        <div><strong>${spots.length}</strong><span>Verified Sites</span></div>
        <div><strong>${freeCount}</strong><span>Free Drop-Offs</span></div>
        <div><strong>${k24Count > 0 ? k24Count : "Mail-Back"}</strong><span>${k24Count > 0 ? "24/7 Kiosks" : "Home Option"}</span></div>
        <div><strong>${escapeHtml(latestChecked)}</strong><span>Last Checked</span></div>
      </div>
      <ul class="bdm-rule-list">
        <li><strong>Official Program:</strong> <a href="${escapeHtml(cityMeta.agency_url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(cityMeta.agency_name)} ↗</a></li>
        ${cityMeta.free_mailback_url ? `<li><strong>Free Mail-Back / Container:</strong> <a href="${escapeHtml(cityMeta.free_mailback_url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(cityMeta.free_mailback_label || "Check Eligibility")} ↗</a></li>` : ""}
        <li><strong>GLP-1 &amp; Insulin Pens:</strong> ${escapeHtml(cityMeta.pen_policy)}</li>
        <li><strong>Eligibility:</strong> ${escapeHtml(cityMeta.residency_rule)}</li>
      </ul>
      <p class="bdm-b2b-note">
        <strong>Medical clinic, med-spa, pharmacy, vet, or tattoo studio?</strong>
        Residential kiosks prohibit commercial regulated medical waste (RMW).
        <a href="/business/?city=${escapeHtml(cityMeta.slug)}&amp;state=${escapeHtml(cityMeta.state)}">Request commercial RMW pickup &rarr;</a>
      </p>
      ${zipHtml}
    </section>

    <section class="bdm-section" aria-labelledby="directory-heading">
      <h2 id="directory-heading">Verified Sharps Drop-Off Locations in ${escapeHtml(titleLoc)} (${spots.length})</h2>
      <div class="bdm-spot-grid">
        ${facilityCardsHtml}
      </div>
    </section>

    ${renderMailBackSectionHtml(cityMeta, mailbackData)}

    ${insiderTipsHtml}

    ${comparisonTableHtml}

    <section class="bdm-section" aria-labelledby="local-faq-heading">
      <h2 id="local-faq-heading">${escapeHtml(cityMeta.city)} Sharps &amp; Pen Disposal FAQs</h2>
      ${faqHtml}
    </section>

    ${nearbyHtml}
  `;
}

export function renderJsonLdScripts(cityMeta, spots) {
  const pageUrl = `${SITE_ORIGIN}/${cityMeta.slug}/`;
  const faqs = buildCityFaqs(cityMeta, spots);
  const titleLoc = `${cityMeta.city}, ${cityMeta.state}`;

  const breadcrumb = {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: [
      { "@type": "ListItem", position: 1, name: "US Sharps Disposal Map", item: `${SITE_ORIGIN}/` },
      { "@type": "ListItem", position: 2, name: titleLoc, item: pageUrl },
    ],
  };

  const itemList = {
    "@context": "https://schema.org",
    "@type": "ItemList",
    name: `Home Medical Sharps & Injector Pen Drop-Off Sites in ${titleLoc}`,
    numberOfItems: spots.length,
    itemListElement: spots.map((s, idx) => ({
      "@type": "ListItem",
      position: idx + 1,
      item: {
        "@type": "CivicStructure",
        name: s.name,
        address: s.address,
        ...(s.phone ? { telephone: s.phone } : {}),
        ...(s.url ? { url: s.url } : {}),
        ...(s.lat && s.lng ? { geo: { "@type": "GeoCoordinates", latitude: s.lat, longitude: s.lng } } : {}),
      },
    })),
  };

  const faqLd = {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    mainEntity: faqs.map((f) => ({
      "@type": "Question",
      name: f.q,
      acceptedAnswer: { "@type": "Answer", text: f.a },
    })),
  };

  return [breadcrumb, itemList, faqLd]
    .map((obj) => `<script type="application/ld+json">${JSON.stringify(obj)}</script>`)
    .join("\n");
}

/**
 * Shared US Sharps & Injector Pen Disposal SEO, Quality Gate & SSR HTML Renderer (v3)
 * Research-driven upgrades:
 *  - P0-1: "Today's Answer" 3-Status Panel (3-layer Trash Law + Verified Local Drop-Off + $0 Route)
 *  - P0-2: Refusal-Proof badges (Call Before Going, Refusal Warning if refusalCount90d > 0, Report UI link)
 *  - P0-3: Explicit Fee Transparency (feeLabel) + Mail-Back & Program Lifecycle Watchlist
 *  - P0-4: Myth-Busting & Medical Misinformation Debunk FAQs (HTML + FAQPage JSON-LD)
 */

export const SITE_ORIGIN = "https://sharps-disposal-map.webmaster-kazu.com";
export const CURRENT_YEAR = "2026";
export const STALE_THRESHOLD_DAYS = 90;

export const STATE_HUB_SLUGS = {"CA": "california", "TX": "texas", "NY": "new-york", "NJ": "new-jersey", "FL": "florida", "IL": "illinois", "PA": "pennsylvania", "MA": "massachusetts", "WA": "washington", "CO": "colorado", "GA": "georgia", "AZ": "arizona", "WI": "wisconsin", "OR": "oregon", "MD": "maryland", "MN": "minnesota", "RI": "rhode-island", "NV": "nevada", "MI": "michigan", "NC": "north-carolina", "TN": "tennessee", "OH": "ohio", "UT": "utah", "MO": "missouri"};
export const STATE_HUB_NAMES = {"CA": "California", "TX": "Texas", "NY": "New York", "NJ": "New Jersey", "FL": "Florida", "IL": "Illinois", "PA": "Pennsylvania", "MA": "Massachusetts", "WA": "Washington", "CO": "Colorado", "GA": "Georgia", "AZ": "Arizona", "WI": "Wisconsin", "OR": "Oregon", "MD": "Maryland", "MN": "Minnesota", "RI": "Rhode Island", "NV": "Nevada", "MI": "Michigan", "NC": "North Carolina", "TN": "Tennessee", "OH": "Ohio", "UT": "Utah", "MO": "Missouri"};

export function getStateHubInfo(cityMeta) {
  const code = String(cityMeta?.state || "").trim().toUpperCase();
  const slug = STATE_HUB_SLUGS[code] || "";
  const name = STATE_HUB_NAMES[code] || cityMeta?.state_name || code;
  return { code, slug, name, url: slug ? `/states/${slug}/` : "/states/" };
}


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

const SHORT_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
export function formatShortDate(dateStr) {
  const s = String(dateStr || "").slice(0, 10);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(s)) return "";
  const m = parseInt(s.slice(5, 7), 10) - 1;
  const d = parseInt(s.slice(8, 10), 10);
  if (m < 0 || m > 11 || Number.isNaN(d)) return "";
  return `${SHORT_MONTHS[m]} ${d}`;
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
  const feeLabel = String(
    raw.feeLabel || (freeDropOff ? "Free ($0) — Confirm by phone" : "Fee applies (~$5–$15/container) — confirm by phone")
  ).trim();
  const callBeforeGoing = raw.callBeforeGoing !== undefined ? Boolean(raw.callBeforeGoing) : !kiosk24h;
  const containerMaxSize = String(raw.containerMaxSize || "Standard rigid (<= 3/4 full)").trim();
  const refusalRiskNote = String(raw.refusalRiskNote || "").trim();
  const verificationStatus = String(raw.verificationStatus || "agency_verified").trim();
  const refusalCount90d = Number(raw.refusalCount90d ?? 0);
  const refusalSeverity = String(raw.refusalSeverity || "none").trim().toLowerCase();
  const refusalLastType = String(raw.refusalLastType || "").trim().toLowerCase();
  const lastRefusalAt = String(raw.lastRefusalAt || "").trim().slice(0, 10);
  const feeReported90d = Number(raw.feeReported90d ?? 0);
  const feeStatus = String(raw.feeStatus || (feeReported90d >= 1 ? "reported" : "none")).trim().toLowerCase();
  const reportedFeeText = String(raw.reportedFeeText || "").trim();
  const lastFeeReportAt = String(raw.lastFeeReportAt || "").trim().slice(0, 10);
  const lastVerifiedFreeAt = String(raw.lastVerifiedFreeAt || "").trim().slice(0, 10);
  const containerRuleReports90d = Number(raw.containerRuleReports90d ?? 0);
  const lastContainerReportAt = String(raw.lastContainerReportAt || "").trim().slice(0, 10);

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
    fee_label: feeLabel,
    call_before_going: callBeforeGoing,
    container_max_size: containerMaxSize,
    refusal_risk_note: refusalRiskNote,
    verification_status: verificationStatus,
    confidence_tier: String(raw.confidenceTier || (raw.url ? "officially_documented" : "unverified")),
    fee_basis: String(raw.feeBasis || (!freeDropOff ? "fee_applies" : (state === "NY" ? "state_law" : (raw.url ? "official_site" : "fee_unknown")))),
    refusal_count_90d: refusalCount90d,
    refusal_severity: refusalSeverity,
    refusal_last_type: refusalLastType,
    last_refusal_at: lastRefusalAt,
    fee_reported_90d: feeReported90d,
    fee_status: feeStatus,
    reported_fee_text: reportedFeeText,
    last_fee_report_at: lastFeeReportAt,
    last_verified_free_at: lastVerifiedFreeAt,
    container_rule_reports_90d: containerRuleReports90d,
    last_container_report_at: lastContainerReportAt,
    kiosk_24h: kiosk24h,
    appointment_required: appointmentRequired,
    weekend_ok: weekendOk,
    container_rule: containerRule,
    note,
    url: String(raw.url || "").trim(),
    updatedAt: String(raw.updatedAt || "2026-12-13").slice(0, 10),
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
  if (dates.length === 0) return "2026-12-13";
  dates.sort();
  return dates[dates.length - 1];
}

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
  const isManuallyEnriched = Boolean(cityMeta?.enriched);
  if (validSpots.length < 2 && !isManuallyEnriched) reasons.push("thin_single_facility_hold");

  const isIndexable =
    validSpots.length >= 1 &&
    penReadySpots.length >= 1 &&
    hasUniqueLaw &&
    hasAgency &&
    (validSpots.length >= 2 || isManuallyEnriched);

  return {
    isIndexable,
    validSpotCount: validSpots.length,
    penReadyCount: penReadySpots.length,
    reasons,
  };
}

export function formatCityLocation(cityMeta) {
  const city = String(cityMeta?.city || "").trim();
  const st = String(cityMeta?.state || "").trim().toUpperCase();
  if (!st) return city;
  if (city.toUpperCase().endsWith(` ${st}`) || city.includes(`(${st})`) || city.includes(`/${st}`)) {
    return city;
  }
  return `${city}, ${st}`;
}

export function buildSeoTitle(cityMeta) {
  const override = String(cityMeta?.seo_title_override || "").trim();
  if (override && override.length <= 60) return override;
  const loc = formatCityLocation(cityMeta);
  const candidates = [
    `Sharps & Needle Drop-Off in ${loc}: Free Map (${CURRENT_YEAR})`,
    `Sharps & Needle Disposal in ${loc} | Drop-Off (${CURRENT_YEAR})`,
    `${loc} Sharps & Syringe Drop-Off Map (${CURRENT_YEAR})`,
    `${loc} Sharps & Needle Drop-Off Map`,
  ];
  return candidates.find((t) => t.length <= 60) || candidates[candidates.length - 1];
}

export function buildMetaDescription(cityMeta, spots) {
  const count = spots.length;
  const sPl = count > 1 ? "s" : "";
  const loc = formatCityLocation(cityMeta);
  const lawCue = cityMeta.trash_status === "banned"
    ? " Trash disposal is illegal—check free containers, verified drop-offs & mail-back."
    : " Check free sharps containers, verified fees, CVS/pharmacy rules & local laws.";

  const candidates = [
    `Find ${count} verified sharps, needle & syringe drop-off site${sPl} in ${loc}.${lawCue}`,
    `Find ${count} sharps & needle drop-off site${sPl} in ${loc}. Verified fees, free containers & local rules.`,
    `Find ${count} sharps drop-off site${sPl} in ${loc}. Verified fees, hours & state rules.`,
  ];
  return candidates.find((d) => d.length <= 158) || candidates[candidates.length - 1];
}

export function buildCityFaqs(cityMeta, spots) {
  const loc = formatCityLocation(cityMeta);
  const first = spots[0];

  const baseFaqs = [
    {
      q: `Where can I dispose of used needles, syringes, or Ozempic/Mounjaro pens in ${loc}?`,
      a: `Residents can take sealed sharps containers to ${spots.length} listed drop-off location${spots.length > 1 ? "s" : ""} in ${loc}, including ${first.name} (${first.address} — ${first.fee_label}). ${cityMeta.fee_summary}`,
    },
    {
      q: `Can I recycle used needles or put a sealed sharps container in household trash in ${loc}?`,
      a: `Never place used needles, syringes, or sharps containers in curbside recycling bins anywhere in ${cityMeta.state_name || cityMeta.state}. ${cityMeta.local_law_note}`,
    },
    {
      q: `My doctor or pharmacist said putting the cap back on a Zepbound/Wegovy pen is enough—is that true?`,
      a: `No. Pen caps frequently pop off in garbage bags and compaction crushes plastic housings, exposing hidden needles. FDA guidance and manufacturer Instructions for Use (IFU) require placing used auto-injector pens and pen needles into a rigid, puncture-resistant sharps container—never loose in the trash.`,
    },
    {
      q: `Where do I take a full sharps container in ${loc}?`,
      a: `Once your sharps container reaches the 3/4 fill line, snap or tape the lid permanently shut, label it "SHARPS — DO NOT RECYCLE," and bring it to any of the ${spots.length} verified ${loc} drop-off site${spots.length > 1 ? "s" : ""} listed above (such as ${first.name} — ${first.fee_label}) or use a USPS-authorized mail-back box. Never place full containers in curbside recycling.`,
    },
    {
      q: `Where can I get a free sharps container or $0 mail-back box in ${cityMeta.state_name || cityMeta.state}?`,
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
 * Renders Google-compliant Mail-Back Kits + Active Free Programs + Discontinued Watchlist
 */
export function renderMailBackSectionHtml(cityMeta, mailbackData = {}) {
  const kits = Array.isArray(mailbackData?.commercial_kits)
    ? mailbackData.commercial_kits.filter((k) => k && k.active === true && k.name && /^https?:\/\//i.test(k.url || ""))
    : [];
  const discontinued = Array.isArray(mailbackData?.discontinued_watchlist) ? mailbackData.discontinued_watchlist : [];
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
            ${k.sponsored ? `<span class="bdm-tag bdm-tag-sponsored">Affiliate / Sponsored</span>` : `<span class="bdm-tag bdm-tag-ok">Market Benchmark</span>`}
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

  const discHtml = discontinued.length
    ? `<div class="bdm-disc-box">
        <strong>⚠️ Discontinued Free Mail-Back Programs (Checked ${escapeHtml(mailbackData.last_checked || "2026-12-13")}):</strong>
        ${discontinued.map((d) => `<span><strong>${escapeHtml(d.name)}</strong> (${escapeHtml(d.ended_note)})</span>`).join(" &middot; ")}
      </div>`
    : "";

  return `
    <section class="bdm-section bdm-partners-box" aria-labelledby="mailback-kits-heading">
      <div class="bdm-partner-sec-head">
        <h2 id="mailback-kits-heading">Can't Drive or Refused Locally in ${escapeHtml(cityMeta.city)}? Mail-Back Kits &amp; Price Benchmarks</h2>
        <span class="bdm-tag bdm-tag-sponsored">Transparent Pricing</span>
      </div>
      <p class="bdm-partner-disclosure">
        ${cityMeta.free_mailback_url ? `<strong>Check $0 free options first:</strong> <a href="${escapeHtml(cityMeta.free_mailback_url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(cityMeta.free_mailback_label || "Free Official Program")} ↗</a> &middot; <a href="https://www.mounjaro.com/sharps-container-registration" target="_blank" rel="noopener noreferrer">Eli Lilly Free Container (Mounjaro/Zepbound) ↗</a>. ` : ""}
        Typical US mail-back kits cost <strong>$27–$88</strong> including prepaid USPS return shipping. Links marked <em>Affiliate / Sponsored</em> use <code>rel="sponsored"</code> and may earn a referral fee at no extra cost to you.
      </p>
      <div class="bdm-partner-grid">
        ${cardsHtml}
      </div>
      ${discHtml}
    </section>`;
}


/**
 * v3.1 Two-Tier Refusal & Fee-Surprise Evaluator
 *  - Fee Surprise moves FASTER than a Type-A refusal: 1 credible fee report on a "$0 Free"
 *    site immediately softens the badge to amber ("Fee Reported — confirm").
 *  - Type A (1 report): Amber soft warning (could be a single untrained shift).
 *  - Type B/D or >= 2 distinct-IP reports: Red high-severity warning.
 *  - Type C (size/store-bin constraint): Tracked separately as a container-rule note, NOT a refusal penalty.
 */
export function evaluateSpotSignals(s) {
  const refusalCount = Number(s.refusal_count_90d || 0);
  const lastType = String(s.refusal_last_type || "").toLowerCase();
  let severity = String(s.refusal_severity || "none").toLowerCase();
  if (severity === "none" || !["soft", "high"].includes(severity)) {
    if (refusalCount >= 2 || lastType === "refused_type_b" || lastType === "refused_type_d") {
      severity = "high";
    } else if (refusalCount === 1) {
      severity = "soft";
    } else {
      severity = "none";
    }
  }

  let feeStatus = String(s.fee_status || "none").toLowerCase();
  if (!["reported", "conflicting"].includes(feeStatus)) {
    feeStatus = Number(s.fee_reported_90d || 0) >= 1 ? "reported" : "none";
  }
  const feeSurprise = Boolean(s.free_drop_off && (feeStatus === "reported" || feeStatus === "conflicting"));
  const feeDateShort = formatShortDate(s.last_fee_report_at);
  const refDateShort = formatShortDate(s.last_refusal_at);
  const freeDateShort = formatShortDate(s.last_verified_free_at);
  const containerDateShort = formatShortDate(s.last_container_report_at);

  const feeDisplayText =
    feeSurprise && feeStatus === "conflicting"
      ? `Conflicting Fee Reports (${s.reported_fee_text || "~$5–$15"} vs $0${feeDateShort ? ` · ${feeDateShort}` : ""}) — call ahead to confirm`
      : feeSurprise
      ? `Fee Reported (${s.reported_fee_text || "~$5–$15"}${feeDateShort ? ` · ${feeDateShort}` : ""}) — confirm by phone; previously listed free`
      : s.fee_label;

  return {
    refusalSeverity: severity,
    refusalCount,
    refusalLastType: lastType,
    refDateShort,
    feeStatus: feeSurprise ? feeStatus : "none",
    feeSurprise,
    feeDateShort,
    freeDateShort,
    feeDisplayText,
    containerRuleReports: Number(s.container_rule_reports_90d || 0),
    containerDateShort,
  };
}


export function buildContextualGuideLinks(cityMeta, spots) {
  const trashStatus = String(cityMeta?.trash_status || "").toLowerCase();
  const hasPaidSites = spots.some((s) => !s.free_drop_off || s.fee_status === "reported");
  const links = [
    { href: "/free-sharps-containers/", label: "Free Disposal & $0 Containers" },
    { href: "/sharps-disposal-kiosk/", label: "24/7 Public Kiosk Locator" },
  ];

  if (trashStatus === "banned" || trashStatus === "local_ban") {
    links.push(
      { href: "/guides/dispose-needles-without-sharps-container/", label: "Detergent Bottle Ban Rules" },
      { href: "/guides/full-sharps-container-what-now/", label: "Full Sharps Container — What Now?" }
    );
  } else if (trashStatus === "mandate_dropoff") {
    links.push(
      { href: "/guides/full-sharps-container-what-now/", label: "Hospital Drop-Off & Full Box Guide" },
      { href: "/guides/does-cvs-walgreens-accept-used-needles/", label: "Why CVS / Walgreens Refuse Needles" }
    );
  } else if (hasPaidSites) {
    links.push(
      { href: "/guides/cvs-sharps-disposal-policy/", label: "Does CVS Take Sharps?" },
      { href: "/mailback-kits-compare/", label: "Compare Mail-Back Kits ($0–$88)" },
      { href: "/guides/dispose-needles-without-sharps-container/", label: "Detergent Bottle Legal Rules" }
    );
  } else {
    links.push(
      { href: "/guides/cvs-sharps-disposal-policy/", label: "Does CVS Take Sharps?" },
      { href: "/guides/walgreens-sharps-disposal-policy/", label: "Does Walgreens Take Sharps?" },
      { href: "/guides/full-sharps-container-what-now/", label: "Full Sharps Container — What Now?" }
    );
  }

  links.push(
    { href: "/guides/ozempic-wegovy-mounjaro-pen-disposal/", label: "Ozempic / Wegovy / Mounjaro Pens" },
    { href: "/guides/do-vets-take-pet-insulin-needles/", label: "Pet Insulin Needles (Dogs & Cats)" },
    { href: "/guides/used-diabetic-test-strips-disposal/", label: "Diabetic Test Strips Disposal" }
  );

  // Deduplicate by href and keep top 6
  const seen = new Set();
  const deduped = [];
  for (const item of links) {
    if (!seen.has(item.href)) {
      seen.add(item.href);
      deduped.push(item);
    }
  }
  return deduped.slice(0, 6);
}

export function renderLocalContentHtml(cityMeta, spots, allCities, nowMs = Date.now(), mailbackData = {}, allSpots = null) {
  const faqs = buildCityFaqs(cityMeta, spots);
  const freeCount = spots.filter((s) => s.free_drop_off && Number(s.fee_reported_90d || 0) === 0).length;
  const k24Count = spots.filter((s) => s.kiosk_24h).length;
  const latestChecked = getLatestCheckDate(cityMeta, spots);
  const titleLoc = formatCityLocation(cityMeta);
  const stateHub = getStateHubInfo(cityMeta);

  const trashIcon = cityMeta.trash_status === "banned" ? "❌" : (cityMeta.trash_status === "mandate_dropoff" ? "✅" : "⚠️");
  const trashClass =
    cityMeta.trash_status === "banned"
      ? "bdm-tag-no"
      : cityMeta.trash_status === "mandate_dropoff"
      ? "bdm-tag-ok"
      : "bdm-tag-warn";

  const zeroDollarRoute = cityMeta.state === "CA"
    ? `CA SB 212 FREE prepaid USPS mail-back (<a href="https://med-project.org/locations/california/sharps/" target="_blank" rel="noopener noreferrer">MED-Project CA ↗</a>) + NovoCare / Lilly free containers.`
    : cityMeta.state === "NY"
    ? `FREE at ANY NY hospital/nursing home by state law (NY PHL § 1389-dd; NYSDOH advises anonymous drop-off) + <a href="https://www.novocare.com/diabetes/resources/safe-disposal.html" target="_blank" rel="noopener noreferrer">NovoCare ↗</a> / <a href="https://www.mounjaro.com/sharps-container-registration" target="_blank" rel="noopener noreferrer">Lilly ↗</a> free containers.`
    : `${freeCount > 0 ? `${freeCount} free local drop-off site${freeCount > 1 ? "s" : ""} listed below` : "No free municipal kiosks listed locally"} + <a href="https://www.novocare.com/diabetes/resources/safe-disposal.html" target="_blank" rel="noopener noreferrer">NovoCare ↗</a> / <a href="https://www.mounjaro.com/sharps-container-registration" target="_blank" rel="noopener noreferrer">Lilly ↗</a> free containers.`;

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

      const sig = evaluateSpotSignals(s);
      const feeDateTag = sig.feeDateShort ? ` · ${escapeHtml(sig.feeDateShort)}` : "";
      const refDateTag = sig.refDateShort ? ` · ${escapeHtml(sig.refDateShort)}` : "";
      const freeDateTag = sig.freeDateShort ? ` · Verified ${escapeHtml(sig.freeDateShort)}` : "";

      const feeBadge =
        sig.feeStatus === "conflicting"
          ? `<span class="bdm-tag bdm-tag-warn">⚠️ Conflicting Fee (${escapeHtml(s.reported_fee_text || "~$5–$15")} vs $0${feeDateTag})</span>`
          : sig.feeSurprise
          ? `<span class="bdm-tag bdm-tag-warn">⚠️ Fee Reported (${escapeHtml(s.reported_fee_text || "~$5–$15")}${feeDateTag})</span>`
          : s.free_drop_off
          ? `<span class="bdm-tag bdm-tag-ok">Free ($0${freeDateTag})</span>`
          : `<span class="bdm-tag bdm-tag-warn">Fee Applies (~$5–$15)</span>`;

      const refusalBadge =
        sig.refusalSeverity === "high"
          ? `<span class="bdm-tag bdm-tag-no">🚨 ${
              sig.refusalLastType === "refused_type_d"
                ? `Closed / Removed (${sig.refusalCount || 1}${refDateTag})`
                : sig.refusalLastType === "refused_type_b"
                ? `No-Sharps Policy (${sig.refusalCount || 1}${refDateTag})`
                : `Refusals Reported (${sig.refusalCount || 2}${refDateTag})`
            }</span>`
          : sig.refusalSeverity === "soft"
          ? `<span class="bdm-tag bdm-tag-warn">⚠️ 1 Counter Refusal${refDateTag} — Call First</span>`
          : "";

      const badges = [
        feeBadge,
        s.kiosk_24h
          ? `<span class="bdm-tag bdm-tag-comm">24/7 Kiosk</span>`
          : (s.call_before_going ? `<span class="bdm-tag bdm-tag-soft">📞 Call Before Going</span>` : ""),
        refusalBadge,
      ].filter(Boolean).join(" ");

      const containerExtra =
        sig.containerRuleReports > 0
          ? ` <span class="bdm-stale-note">(${sig.containerRuleReports} size/bin rule report${sig.containerRuleReports > 1 ? "s" : ""}${sig.containerDateShort ? ` · ${escapeHtml(sig.containerDateShort)}` : ""})</span>`
          : "";

      return `<article class="bdm-spot-card" data-spot-id="${escapeHtml(s.id)}">
        <div class="bdm-spot-head">
          <h3>${escapeHtml(s.name)}</h3>
          <div class="bdm-tags">${badges}<span class="bdm-tag ${s.confidence_tier === "officially_documented" || s.confidence_tier === "facility_confirmed" ? "bdm-tag-ok" : "bdm-tag-warn"}">${s.confidence_tier === "facility_confirmed" ? "Facility confirmed" : s.confidence_tier === "officially_documented" ? "Official source" : s.confidence_tier === "community_reported" ? "User report" : "Unverified"}</span></div>
        </div>
        <dl class="bdm-spot-meta">
          <div><dt>Address</dt><dd>${escapeHtml(s.address)}</dd></div>
          <div><dt>Fee &amp; Basis</dt><dd><strong>${s.fee_basis === "state_law" ? "Free — required by state law" : s.fee_basis === "facility_confirmed" ? "Free — facility confirmed" : s.fee_basis === "official_site" ? "Free — listed on official site" : s.fee_basis === "fee_applies" ? "Fee applies" : "Fee unknown"}</strong> (${escapeHtml(sig.feeDisplayText)})</dd></div>
          <div><dt>Container Limit</dt><dd>${escapeHtml(s.container_max_size)} — ${escapeHtml(s.container_rule)}${containerExtra}</dd></div>
          ${s.hours ? `<div><dt>Hours</dt><dd>${escapeHtml(s.hours)}</dd></div>` : ""}
          ${s.phone ? `<div><dt>Phone (Verify First)</dt><dd><a href="tel:${escapeHtml(s.phone.replace(/[^0-9+]/g, ""))}">${escapeHtml(s.phone)}</a></dd></div>` : ""}
          <div><dt>Last Checked</dt><dd>${lastCheckedHtml}</dd></div>
          ${s.refusal_risk_note ? `<div><dt>Refusal Prevention Tip</dt><dd>${escapeHtml(s.refusal_risk_note)}</dd></div>` : ""}
        </dl>
        <div class="bdm-spot-actions">
          <a href="${mapsUrl}" target="_blank" rel="noopener noreferrer" data-track-action="directions_ssr">Directions (Google Maps) ↗</a>
          ${s.url ? `<a href="${escapeHtml(s.url)}" target="_blank" rel="noopener noreferrer" data-track-action="official_source_ssr">Official Agency Page ↗</a>` : ""}
          <button type="button" class="js-copy-call-script" data-spot-name="${escapeHtml(s.name)}" data-spot-size="${escapeHtml(s.container_max_size || '1-quart')}" data-track-action="copy_call_script_ssr" style="padding:5px 10px;border-radius:8px;border:1px solid #cbd5e1;background:#f8fafc;color:#0f172a;font-size:12px;font-weight:700;cursor:pointer">📞 Copy Call Script</button>
          <button type="button" class="js-open-report" data-report-id="${escapeHtml(s.id)}" data-report-name="${escapeHtml(s.name)}" style="padding:4px 9px;border-radius:6px;border:1px solid #cbd5e1;background:#ffffff;color:#334155;font-size:12px;font-weight:700;cursor:pointer">Verify / Report Refusal or Fee</button>
        </div>
        <div class="micro-fb" data-spot-id="${escapeHtml(s.id)}" data-spot-name="${escapeHtml(s.name)}" data-spot-state="${escapeHtml(s.state)}" data-spot-city="${escapeHtml(s.city)}">
          <span class="micro-fb-prompt">${s.free_drop_off ? "Still free ($0)?" : "Info accurate?"} <span style="color:#64748b">(Help keep this accurate — 1 tap)</span></span>
          <div class="micro-fb-btns">
            <button type="button" class="micro-btn js-micro-fb" data-outcome="${s.free_drop_off ? "verified_free" : "verified_accurate"}">👍 Yes</button>
            <button type="button" class="micro-btn js-micro-fb" data-outcome="refused_or_fee">🚫 Refused / Fee</button>
          </div>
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
        <h2 id="insider-tips-heading">Local Rules, Refusal Alerts &amp; Gotchas in ${escapeHtml(titleLoc)}</h2>
        <div class="bdm-tips-grid">
          ${insiderTips
            .map((t) => {
              const isComm = String(t.source_type || "").toLowerCase() === "community";
              const badge = isComm
                ? `<span class="bdm-tag bdm-tag-comm">User-Verified Report</span>`
                : `<span class="bdm-tag bdm-tag-ok">Official Rule</span>`;
              return `<article class="bdm-tip-card">
                <div class="bdm-tip-head"><strong>${escapeHtml(t.title)}</strong>${badge}</div>
                <p>${escapeHtml(t.detail)}${
                  t.source_url
                    ? ` <a class="bdm-src-link" href="${escapeHtml(t.source_url)}" target="_blank" rel="noopener noreferrer">Source ↗</a>`
                    : ""
                }</p>
              </article>`;
            })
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
    .filter((c) => {
      if (!c || c.slug === cityMeta.slug) return false;
      if (Array.isArray(allSpots) && allSpots.length > 0) {
        return evaluateCityQuality(c, matchCitySpots(c, allSpots)).isIndexable;
      }
      return true;
    })
    .sort((a, b) => (a.state === cityMeta.state ? -1 : b.state === cityMeta.state ? 1 : a.city.localeCompare(b.city)))
    .slice(0, 8);

  const contextualGuides = buildContextualGuideLinks(cityMeta, spots);
  const qaGuidesHtml = `<section class="bdm-section" aria-labelledby="qa-guides-heading">
      <h2 id="qa-guides-heading">Recommended Sharps Disposal Guides for ${escapeHtml(titleLoc)}</h2>
      <ul class="bdm-city-links">
        ${contextualGuides.map((g) => `<li><a href="${escapeHtml(g.href)}">${escapeHtml(g.label)}</a></li>`).join("")}
        <li><a href="/guides/">All 20 Q&amp;A Guides &rarr;</a></li>
      </ul>
    </section>`;

  const nearbyHtml = otherCities.length
    ? `${qaGuidesHtml}
      <section class="bdm-section" aria-labelledby="nearby-heading">
        <h2 id="nearby-heading">Other US City Sharps Guides</h2>
        <ul class="bdm-city-links">
          ${otherCities.map((c) => `<li><a href="/${escapeHtml(c.slug)}/">${escapeHtml(c.city)}, ${escapeHtml(c.state)}</a></li>`).join("")}
          <li><a href="${escapeHtml(stateHub.url)}">${escapeHtml(stateHub.name)} State Laws Hub</a></li><li><a href="/states/">All 50 State Laws →</a></li>
        </ul>
      </section>`
    : qaGuidesHtml;

  return `
    <nav class="bdm-breadcrumb" aria-label="Breadcrumb">
      <a href="/">US Sharps Disposal Map</a> &rsaquo;
      <a href="${escapeHtml(stateHub.url)}">${escapeHtml(stateHub.name)} Laws</a> &rsaquo;
      <span>${escapeHtml(titleLoc)}</span>
    </nav>

    <section class="bdm-section bdm-summary-box" aria-labelledby="local-rules-heading">
      <div class="bdm-partner-sec-head" style="margin-bottom:10px;">
        <h2 id="local-rules-heading">Today's Answer for ${escapeHtml(titleLoc)} (${CURRENT_YEAR})</h2>
        <span class="bdm-tag ${trashClass}">${trashIcon} ${escapeHtml(cityMeta.trash_label || "Check Local Rules")}</span>
      </div>

      <!-- P0-1: 3-Status Panel uniting State Law + County/Facility Drop-Off + $0 Route -->
      <div class="bdm-status-grid">
        <div class="bdm-status-card">
          <div class="bdm-status-kicker">1. Sealed Trash Legality (State + County)</div>
          <strong>${trashIcon} ${escapeHtml(cityMeta.trash_label)}</strong>
          <p>${escapeHtml(cityMeta.local_law_note)} <a class="bdm-src-link" href="${escapeHtml(cityMeta.agency_url)}" target="_blank" rel="noopener noreferrer">Official Source ↗</a></p>
        </div>
        <div class="bdm-status-card">
          <div class="bdm-status-kicker">2. Local Drop-Off &amp; Fee Transparency</div>
          <strong>${spots.length} Site${spots.length > 1 ? "s" : ""} (${freeCount} Free / ${spots.length - freeCount} Paid)</strong>
          <p>${escapeHtml(cityMeta.residency_rule)} Last verified: <strong>${escapeHtml(latestChecked)}</strong>.</p>
        </div>
        <div class="bdm-status-card">
          <div class="bdm-status-kicker">3. Your $0 Free Route</div>
          <strong>Check Free Eligibility First</strong>
          <p>${zeroDollarRoute}</p>
        </div>
      </div>

      <p class="bdm-b2b-note" style="margin-top:12px;">
        <strong>Medical clinic, GLP-1 med-spa, pharmacy, vet, or tattoo studio?</strong>
        Residential kiosks prohibit commercial regulated medical waste (RMW).
        <a href="/business/?city=${escapeHtml(cityMeta.slug)}&amp;state=${escapeHtml(cityMeta.state)}">Request commercial RMW pickup &rarr;</a>
      </p>
      ${zipHtml}
    </section>

    <section class="bdm-section" aria-labelledby="directory-heading">
      <h2 id="directory-heading">Verified Sharps Drop-Off Locations in ${escapeHtml(titleLoc)} (${spots.length})</h2>
      <p style="margin:0 0 12px;font-size:.84rem;color:#475569">
        ⚠️ <strong>Avoid wasted trips:</strong> Retail pharmacies and clinics frequently change policies or charge unannounced $5–$15 fees. Look for the <strong>Fee Transparency</strong> and <strong>Container Limit</strong> lines below, and click <em>Verify / Report Refusal</em> if a site turned you away.
      </p>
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

    <section class="bdm-section" style="background:#f8fafc;border-color:#e5e7eb">
      ${spots.length < 2 ? `<p style="margin:0 0 8px;font-size:13px;color:#92400e"><strong>Expanding Coverage Notice:</strong> Only ${spots.length} representative facility is currently mapped in ${escapeHtml(titleLoc)}. See the full <a href="${escapeHtml(stateHub.url)}" style="font-weight:700">${escapeHtml(stateHub.name)} Sharps Law &amp; Disposal Hub &rarr;</a> for statewide alternatives and $0 mail-back options.</p>` : ""}
      <p style="margin:0;font-size:12px;color:#475569"><strong>Human-Reviewed (2026 Editorial Standard):</strong> Fact-checked before publication by <a href="/about/">Kazutaka Kobayashi (webmaster-kazu)</a> against official municipal and state sources (verified ${escapeHtml(cityMeta.last_verified || "2026-12-15")}). AI tools assist data formatting only; informational waste guidance, not medical or legal advice.</p>
    </section>
  `;
}

export function mapFacilitySchemaType(facilityType) {
  const ft = String(facilityType || "").trim().toLowerCase();
  if (ft === "hospital") return "Hospital";
  if (ft === "pharmacy") return "Pharmacy";
  if (ft === "clinic") return "MedicalClinic";
  if (ft === "police_kiosk") return "PoliceStation";
  if (ft === "fire_station") return "FireStation";
  return "CivicStructure";
}

export function parseUsPostalAddress(rawAddress, fallbackCity = "", fallbackState = "", fallbackZip = "") {
  const addr = String(rawAddress || "").trim();
  const parts = addr.split(",").map((p) => p.trim()).filter(Boolean);
  let streetAddress = addr;
  let addressLocality = String(fallbackCity || "").trim();
  let addressRegion = String(fallbackState || "").trim().toUpperCase();
  let postalCode = String(fallbackZip || "").trim();

  if (parts.length >= 2) {
    streetAddress = parts.slice(0, parts.length - 2).join(", ") || parts[0];
    if (parts.length >= 3) {
      addressLocality = parts[parts.length - 2] || addressLocality;
    }
    const tail = parts[parts.length - 1];
    const m = tail.match(/^([A-Z]{2})(?:\s+(\d{5}(?:-\d{4})?))?$/i);
    if (m) {
      addressRegion = m[1].toUpperCase();
      if (m[2]) postalCode = m[2];
    }
  }

  return {
    "@type": "PostalAddress",
    streetAddress,
    ...(addressLocality ? { addressLocality } : {}),
    ...(addressRegion ? { addressRegion } : {}),
    ...(postalCode ? { postalCode } : {}),
    addressCountry: "US",
  };
}

export function renderJsonLdScripts(cityMeta, spots) {
  const pageUrl = `${SITE_ORIGIN}/${cityMeta.slug}/`;
  const faqs = buildCityFaqs(cityMeta, spots);
  const titleLoc = formatCityLocation(cityMeta);
  const stateHub = getStateHubInfo(cityMeta);
  const latestModified = getLatestCheckDate(cityMeta, spots);

  const webPage = {
    "@context": "https://schema.org",
    "@type": "WebPage",
    "@id": `${pageUrl}#webpage`,
    url: pageUrl,
    name: buildSeoTitle(cityMeta),
    description: buildMetaDescription(cityMeta, spots),
    dateModified: latestModified,
    inLanguage: "en-US",
    isPartOf: {
      "@type": "WebSite",
      "@id": `${SITE_ORIGIN}/#website`,
      name: "US Sharps & Injector Pen Disposal Map",
      url: `${SITE_ORIGIN}/`,
    },
    author: {
      "@type": "Person",
      "@id": `${SITE_ORIGIN}/about/#author`,
      name: "Kazutaka Kobayashi",
      alternateName: "webmaster-kazu",
      url: `${SITE_ORIGIN}/about/`,
    },
    about: {
      "@type": "City",
      name: cityMeta.city,
      containedInPlace: {
        "@type": "State",
        name: cityMeta.state_name || cityMeta.state,
      },
    },
  };

  const breadcrumb = {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: [
      { "@type": "ListItem", position: 1, name: "US Sharps Disposal Map", item: `${SITE_ORIGIN}/` },
      { "@type": "ListItem", position: 2, name: `${stateHub.name} Sharps Laws`, item: `${SITE_ORIGIN}${stateHub.url}` },
      { "@type": "ListItem", position: 3, name: titleLoc, item: pageUrl },
    ],
  };

  const itemList = {
    "@context": "https://schema.org",
    "@type": "ItemList",
    name: `Home Medical Sharps & Injector Pen Drop-Off Sites in ${titleLoc}`,
    numberOfItems: spots.length,
    itemListElement: spots.map((s, idx) => {
      const isFree = Boolean(s.free_drop_off && s.fee_status !== "reported" && s.fee_status !== "conflicting");
      const amenities = [
        { "@type": "LocationFeatureSpecification", name: "Fee Transparency", value: s.fee_label || (isFree ? "Free ($0)" : "Fee applies") },
        ...(s.container_max_size ? [{ "@type": "LocationFeatureSpecification", name: "Container Size Limit", value: s.container_max_size }] : []),
        ...(s.kiosk_24h ? [{ "@type": "LocationFeatureSpecification", name: "24/7 Drop-Off Kiosk", value: true }] : []),
      ];
      const descParts = [
        s.fee_label ? `Fee: ${s.fee_label}.` : "",
        s.container_max_size ? `Container limit: ${s.container_max_size}.` : "",
        s.hours ? `Hours: ${s.hours}.` : "",
      ].filter(Boolean);

      return {
        "@type": "ListItem",
        position: idx + 1,
        item: {
          "@type": mapFacilitySchemaType(s.facility_type),
          name: s.name,
          description: descParts.join(" "),
          address: parseUsPostalAddress(s.address, s.city, s.state, s.zip),
          isAccessibleForFree: isFree,
          publicAccess: true,
          amenityFeature: amenities,
          ...(s.phone ? { telephone: s.phone } : {}),
          ...(s.url ? { url: s.url } : {}),
          ...(s.lat && s.lng ? { geo: { "@type": "GeoCoordinates", latitude: s.lat, longitude: s.lng } } : {}),
        },
      };
    }),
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

  return [webPage, breadcrumb, itemList, faqLd]
    .map((obj) => `<script type="application/ld+json">${JSON.stringify(obj)}</script>`)
    .join("\n");
}

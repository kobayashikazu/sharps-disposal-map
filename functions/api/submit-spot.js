/**
 * Cloudflare Pages Function: POST /api/submit-spot
 * Lightweight, zero-dependency receiver for:
 *  1) Community "Verify / Refusal / Fee" reports from index.html & /:city/ pages
 *  2) Commercial RMW & Partner inquiries from /business/
 *
 * Bindings / Environment Variables (Cloudflare Pages > Settings):
 *  - D1 Binding:        DB                    (Recommended: stores all reports & rate-limit history)
 *  - Secret (Email):    RESEND_API_KEY        (Optional: sends email via Resend API)
 *  - Env Var (Email):   NOTIFY_TO_EMAIL       (e.g., your-email@example.com)
 *  - Env Var (Email):   NOTIFY_FROM_EMAIL     (e.g., Sharps Map <noreply@webmaster-kazu.com>)
 *  - Secret (Webhook):  NOTIFY_WEBHOOK_URL    (Optional: Discord or Slack incoming webhook URL)
 *  - Secret (Captcha):  TURNSTILE_SECRET_KEY  (Optional: enforces Cloudflare Turnstile if set)
 */

const ALLOWED_ORIGINS = new Set([
  "https://sharps-disposal-map.webmaster-kazu.com",
  "https://www.battery-disposal-map.com",
]);

const RATE_LIMIT_MAX = 10;
const RATE_LIMIT_WINDOW_MINUTES = 15;

function clean(val, maxLen = 500) {
  return String(val ?? "").replace(/\r\n/g, "\n").trim().slice(0, maxLen);
}

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function jsonResponse(payload, status = 200, corsOrigin = "") {
  const headers = {
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
  };
  if (corsOrigin) {
    headers["Access-Control-Allow-Origin"] = corsOrigin;
    headers["Vary"] = "Origin";
  }
  return new Response(JSON.stringify(payload), { status, headers });
}

async function sha256Hex(input) {
  const data = new TextEncoder().encode(input);
  const buf = await crypto.subtle.digest("SHA-256", data);
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function verifyTurnstile(secretKey, token, ip) {
  if (!secretKey) return { ok: true, skipped: true };
  if (!token) return { ok: false, error: "Please complete the human verification check." };
  const body = new URLSearchParams();
  body.set("secret", secretKey);
  body.set("response", token);
  if (ip) body.set("remoteip", ip);

  const res = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", {
    method: "POST",
    body,
  });
  if (!res.ok) return { ok: false, error: "Verification service temporarily unavailable." };
  const data = await res.json();
  return data.success
    ? { ok: true }
    : { ok: false, error: "Human verification failed. Please retry." };
}

async function sendResendEmail(env, record) {
  if (!env.RESEND_API_KEY || !env.NOTIFY_TO_EMAIL) {
    return "email:skipped";
  }
  const fromAddr = env.NOTIFY_FROM_EMAIL || "Sharps Disposal Map <onboarding@resend.dev>";
  const isB2B = record.category === "b2b";
  const oc = String(record.outcome || "").toLowerCase();
  const prefix = isB2B
    ? "[B2B Lead]"
    : oc === "accepted_fee"
    ? "[FEE SURPRISE]"
    : (oc === "refused_type_b" || oc === "refused_type_d")
    ? "[REFUSAL HIGH]"
    : oc === "refused_type_a"
    ? "[REFUSAL SOFT]"
    : oc === "refused_type_c"
    ? "[CONTAINER RULE]"
    : "[Site Verified]";
  const subject = `${prefix} ${record.name} (${record.state || record.outcome || "US"})`;

  const rows = [
    ["Submission ID", record.id],
    ["Category", record.category],
    ["Report Type", record.report_type],
    ["Site / Company", record.name],
    ["Spot ID", record.spot_id],
    ["Outcome / Mode", record.outcome],
    ["Location", [record.city, record.state].filter(Boolean).join(", ")],
    ["Fee Paid", record.fee_paid],
    ["Container Size", record.container_size],
    ["Contact Email", record.contact_email],
    ["Contact Phone", record.contact_phone],
    ["Source Page", record.source_url],
    ["Details / Note", record.note],
    ["Timestamp (UTC)", record.created_at],
  ].filter(([, v]) => Boolean(v));

  const textBody = rows.map(([k, v]) => `${k}: ${v}`).join("\n");
  const htmlRows = rows
    .map(
      ([k, v]) =>
        `<tr><th style="text-align:left;padding:6px 10px;border:1px solid #e2e8f0;background:#f8fafc;width:150px;">${escapeHtml(k)}</th><td style="padding:6px 10px;border:1px solid #e2e8f0;white-space:pre-wrap;">${escapeHtml(v)}</td></tr>`
    )
    .join("");

  const htmlBody = `
    <div style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;max-width:640px;color:#0f172a;">
      <h2 style="margin:0 0 12px;font-size:17px;">${escapeHtml(subject)}</h2>
      <table style="border-collapse:collapse;width:100%;font-size:13px;">${htmlRows}</table>
    </div>
  `;

  const payload = {
    from: fromAddr,
    to: [env.NOTIFY_TO_EMAIL],
    subject,
    text: textBody,
    html: htmlBody,
  };
  if (record.contact_email && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(record.contact_email)) {
    payload.reply_to = record.contact_email;
  }

  const res = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${env.RESEND_API_KEY}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!res.ok) {
    const errTxt = await res.text().catch(() => "");
    return `email:err_${res.status}_${errTxt.slice(0, 60)}`;
  }
  return "email:ok";
}

async function sendWebhook(env, record) {
  if (!env.NOTIFY_WEBHOOK_URL) return "webhook:skipped";
  const isB2B = record.category === "b2b";
  const oc = String(record.outcome || "").toLowerCase();
  const icon = isB2B
    ? "🏥"
    : oc === "accepted_fee"
    ? "💵"
    : (oc === "refused_type_b" || oc === "refused_type_d")
    ? "🚨"
    : oc === "refused_type_a"
    ? "⚠️"
    : oc === "refused_type_c"
    ? "📦"
    : "✅";
  const lines = [
    `${icon} **${record.report_type}**`,
    `**Target:** ${record.name}${record.spot_id ? ` (\`${record.spot_id}\`)` : ""}`,
    record.outcome ? `**Outcome/Mode:** ${record.outcome}` : "",
    record.fee_paid || record.container_size ? `**Fee / Size:** ${record.fee_paid || "N/A"} / ${record.container_size || "N/A"}` : "",
    record.city || record.state ? `**Area:** ${[record.city, record.state].filter(Boolean).join(", ")}` : "",
    record.contact_email ? `**Contact:** ${record.contact_email}${record.contact_phone ? ` | ${record.contact_phone}` : ""}` : "",
    record.note ? `**Details:** ${record.note.slice(0, 400)}` : "",
    `ID: \`${record.id}\``,
  ].filter(Boolean);

  // Compatible with both Discord (content) and Slack (text)
  const msg = lines.join("\n");
  const res = await fetch(env.NOTIFY_WEBHOOK_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ content: msg, text: msg }),
  });
  return res.ok ? "webhook:ok" : `webhook:err_${res.status}`;
}

export async function onRequestOptions({ request }) {
  const origin = request.headers.get("Origin") || "";
  const allow = ALLOWED_ORIGINS.has(origin) ? origin : "";
  return new Response(null, {
    status: 204,
    headers: {
      ...(allow ? { "Access-Control-Allow-Origin": allow } : {}),
      "Access-Control-Allow-Methods": "POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type",
      "Access-Control-Max-Age": "86400",
    },
  });
}

export async function onRequestPost({ request, env }) {
  const origin = request.headers.get("Origin") || "";
  const corsOrigin = ALLOWED_ORIGINS.has(origin) ? origin : "";

  let body;
  try {
    body = await request.json();
  } catch {
    return jsonResponse({ ok: false, error: "Invalid JSON payload." }, 400, corsOrigin);
  }

  // 1) Honeypot check (silently accept bots without writing to DB or sending email)
  if (clean(body.website_hp, 50)) {
    return jsonResponse({ ok: true, message: "Thank you—submission received." }, 200, corsOrigin);
  }

  // 2) Normalize both Verify/Refusal and B2B payload shapes
  const reportType = clean(body.reportType || "SHARPS REPORT", 120);
  const rawCategory = clean(body.category, 30).toLowerCase();
  const isB2B =
    rawCategory === "b2b" ||
    /b2b|partner|sponsor|commercial|rmw/i.test(reportType) ||
    Boolean(body.company);
  const category = isB2B ? "b2b" : (rawCategory || "verification");

  const spotId = clean(body.spotId, 80);
  const name = clean(
    body.name ||
      (body.company ? `[SHARPS B2B] ${clean(body.company, 100)} (${clean(body.contactName, 60)})` : body.spotName),
    180
  );
  const outcome = clean(body.outcome || body.inquiryMode || "", 60);
  const state = clean(body.state, 40);
  const city = clean(body.city, 100);
  const feePaid = clean(body.feePaid, 60);
  const containerSize = clean(body.containerSize, 60);

  let contactEmail = clean(body.email, 120);
  let contactPhone = clean(body.phone, 50);
  const addrStr = clean(body.address, 220);
  if (!contactEmail && addrStr) {
    const m = addrStr.match(/[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/i);
    if (m) contactEmail = m[0];
  }

  const noteParts = [
    clean(body.note || body.details || body.notes, 1200),
    !feePaid && !containerSize && body.hours ? `Meta: ${clean(body.hours, 180)}` : "",
    addrStr && !contactEmail ? `Address/Contact: ${addrStr}` : "",
  ].filter(Boolean);
  const note = noteParts.join("\n").slice(0, 1500);
  const sourceUrl = clean(body.sourceUrl || request.headers.get("Referer") || "", 300);

  if (!name || name.length < 2) {
    return jsonResponse({ ok: false, error: "Location or company name is required." }, 400, corsOrigin);
  }
  if (isB2B && (!contactEmail || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(contactEmail))) {
    return jsonResponse({ ok: false, error: "A valid work email address is required." }, 400, corsOrigin);
  }

  // 3) Optional Turnstile verification (active automatically when TURNSTILE_SECRET_KEY is set)
  const clientIp = request.headers.get("CF-Connecting-IP") || "";
  if (env.TURNSTILE_SECRET_KEY) {
    const ts = await verifyTurnstile(env.TURNSTILE_SECRET_KEY, clean(body.turnstileToken, 2048), clientIp);
    if (!ts.ok) {
      return jsonResponse({ ok: false, error: ts.error }, 400, corsOrigin);
    }
  }

  // 4) Privacy-preserving IP hash + D1 rate limit check
  const salt = env.IP_HASH_SALT || "sharps-map-default-salt-v1";
  const ipHash = clientIp ? (await sha256Hex(`${salt}:${clientIp}`)).slice(0, 24) : "unknown";

  if (env.DB && ipHash !== "unknown") {
    try {
      const rl = await env.DB.prepare(
        `SELECT COUNT(*) AS cnt FROM submissions
         WHERE ip_hash = ? AND created_at >= strftime('%Y-%m-%dT%H:%M:%SZ', 'now', ?)`
      )
        .bind(ipHash, `-${RATE_LIMIT_WINDOW_MINUTES} minutes`)
        .first();
      if (rl && Number(rl.cnt) >= RATE_LIMIT_MAX) {
        return jsonResponse(
          { ok: false, error: "Too many submissions in a short period. Please try again in 15 minutes." },
          429,
          corsOrigin
        );
      }
    } catch (e) {
      console.error("Rate limit check error:", e);
    }
  }

  // 5) Build record
  const record = {
    id: crypto.randomUUID(),
    category,
    report_type: reportType,
    spot_id: spotId,
    outcome,
    name,
    state,
    city,
    contact_email: contactEmail,
    contact_phone: contactPhone,
    fee_paid: feePaid,
    container_size: containerSize,
    note,
    source_url: sourceUrl,
    ip_hash: ipHash,
    created_at: new Date().toISOString().replace(/\.\d{3}Z$/, "Z"),
  };

  // 6) Persist to Cloudflare D1 (if bound)
  let dbSaved = false;
  if (env.DB) {
    try {
      await env.DB.prepare(
        `INSERT INTO submissions (
          id, category, report_type, spot_id, outcome, name, state, city,
          contact_email, contact_phone, fee_paid, container_size, note,
          source_url, ip_hash, status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'new', ?)`
      )
        .bind(
          record.id,
          record.category,
          record.report_type,
          record.spot_id,
          record.outcome,
          record.name,
          record.state,
          record.city,
          record.contact_email,
          record.contact_phone,
          record.fee_paid,
          record.container_size,
          record.note,
          record.source_url,
          record.ip_hash,
          record.created_at
        )
        .run();
      dbSaved = true;
    } catch (e) {
      console.error("D1 insert failed:", e);
      return jsonResponse(
        { ok: false, error: "Database write error. Please verify that db/schema.sql has been applied to D1." },
        500,
        corsOrigin
      );
    }
  }

  // 7) Send Email (Resend) and/or Webhook notification
  const notifyResults = [];
  try {
    notifyResults.push(await sendResendEmail(env, record));
  } catch (e) {
    notifyResults.push(`email:exception_${String(e).slice(0, 40)}`);
  }
  try {
    notifyResults.push(await sendWebhook(env, record));
  } catch (e) {
    notifyResults.push(`webhook:exception_${String(e).slice(0, 40)}`);
  }
  const notifyStatus = notifyResults.join(";");

  if (dbSaved && env.DB) {
    try {
      await env.DB.prepare("UPDATE submissions SET notify_status = ? WHERE id = ?")
        .bind(notifyStatus, record.id)
        .run();
    } catch (_) {}
  }

  const anyNotifyOk = notifyResults.some((r) => r.endsWith(":ok"));
  if (!dbSaved && !anyNotifyOk) {
    return jsonResponse(
      {
        ok: false,
        error: "Submission backend is not configured yet (bind D1 'DB' or set RESEND_API_KEY / NOTIFY_WEBHOOK_URL).",
      },
      503,
      corsOrigin
    );
  }

  return jsonResponse(
    {
      ok: true,
      id: record.id,
      message: isB2B
        ? "Thank you—your commercial inquiry has been received. We will follow up by email."
        : "Thank you! Your community verification report has been logged for review.",
    },
    200,
    corsOrigin
  );
}

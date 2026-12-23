/**
 * Cloudflare Pages Function: POST /api/track
 * Privacy-first, cookie-free outbound click & Route Success tracker stored in D1.
 * No PII or raw IP addresses are stored.
 */

const ALLOWED_ORIGINS = new Set([
  "https://sharps-disposal-map.webmaster-kazu.com",
  "https://www.battery-disposal-map.com",
]);

function clean(val, maxLen = 160) {
  return String(val ?? "").replace(/[\r\n\t]+/g, " ").trim().slice(0, maxLen);
}

function jsonRes(payload, status = 200, corsOrigin = "") {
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

export async function onRequestOptions({ request }) {
  const origin = request.headers.get("Origin") || "";
  const corsOrigin = ALLOWED_ORIGINS.has(origin) ? origin : "";
  const headers = {
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    "Access-Control-Max-Age": "86400",
  };
  if (corsOrigin) headers["Access-Control-Allow-Origin"] = corsOrigin;
  return new Response(null, { status: 204, headers });
}

export async function onRequestPost({ request, env }) {
  const origin = request.headers.get("Origin") || "";
  const corsOrigin = ALLOWED_ORIGINS.has(origin) ? origin : "";

  let body;
  try {
    body = await request.json();
  } catch {
    return jsonRes({ ok: false, error: "Invalid JSON" }, 400, corsOrigin);
  }

  const eventName = clean(body.event || body.action, 60);
  if (!eventName || !/^[a-z0-9_:-]{2,60}$/i.test(eventName)) {
    return jsonRes({ ok: false, error: "Invalid event" }, 400, corsOrigin);
  }

  const target = clean(body.target || body.detail, 220);
  const pagePath = clean(body.page || "", 160);
  const country = clean(request.headers.get("CF-IPCountry") || "", 8);

  if (env.DB) {
    try {
      await env.DB.prepare(
        `CREATE TABLE IF NOT EXISTS outbound_events (
           id INTEGER PRIMARY KEY AUTOINCREMENT,
           event_name TEXT NOT NULL,
           target TEXT DEFAULT '',
           page_path TEXT DEFAULT '',
           country TEXT DEFAULT '',
           created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
         )`
      ).run();
      await env.DB.prepare(
        "INSERT INTO outbound_events (event_name, target, page_path, country) VALUES (?, ?, ?, ?)"
      )
        .bind(eventName, target, pagePath, country)
        .run();
    } catch {
      // Never block client UX on analytics write failure
    }
  }

  return jsonRes({ ok: true }, 200, corsOrigin);
}

-- Cloudflare D1 Schema for sharps-disposal-map.webmaster-kazu.com (v3.1)
-- Apply remotely with:
--   npx wrangler d1 execute sharps-map-db --remote --file=db/schema.sql

CREATE TABLE IF NOT EXISTS submissions (
  id TEXT PRIMARY KEY,
  category TEXT NOT NULL,           -- 'verification' | 'b2b' | 'general'
  report_type TEXT NOT NULL,        -- e.g., 'SHARPS VERIFICATION: refused_type_b' or 'SHARPS - Commercial RMW Inquiry'
  spot_id TEXT DEFAULT '',          -- e.g., 'sh_ca_la_1' (for community site reports)
  outcome TEXT DEFAULT '',          -- accepted_free | accepted_fee | refused_type_a..d | clinic | partner
  name TEXT NOT NULL,               -- Facility name or Company/Contact name
  state TEXT DEFAULT '',
  city TEXT DEFAULT '',
  contact_email TEXT DEFAULT '',
  contact_phone TEXT DEFAULT '',
  fee_paid TEXT DEFAULT '',
  container_size TEXT DEFAULT '',
  note TEXT DEFAULT '',
  source_url TEXT DEFAULT '',
  ip_hash TEXT DEFAULT '',          -- SHA-256 hash of client IP (no raw IP stored)
  status TEXT NOT NULL DEFAULT 'new', -- 'new' | 'reviewed' | 'applied' | 'spam'
  notify_status TEXT DEFAULT '',    -- 'email:ok' | 'webhook:ok' | 'skipped' | 'error:...'
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_submissions_cat_status ON submissions(category, status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_submissions_spot_created ON submissions(spot_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_submissions_ip_created ON submissions(ip_hash, created_at DESC);

-- =============================================================================
-- v3.1 Maintenance Queries (Run in Cloudflare D1 Console or via wrangler)
-- =============================================================================
-- 1) Latest 20 unreviewed submissions (B2B leads + Fee Surprises + Refusals):
--    SELECT id, created_at, category, outcome, spot_id, name, fee_paid, container_size, contact_email, note
--    FROM submissions WHERE status = 'new' ORDER BY created_at DESC LIMIT 20;
--
-- 2) Distinct-IP 90-day Signal Aggregation (see db/export_signals_90d.sql for full export):
--    npx wrangler d1 execute sharps-map-db --remote --file=db/export_signals_90d.sql --json > work/d1_signals.json
--
-- 3) Type C Container-Rule Update Queue (sites where users reported chute/size/brand-bin limits):
--    SELECT created_at, spot_id, name, container_size, note
--    FROM submissions WHERE outcome = 'refused_type_c' AND status = 'new' ORDER BY created_at DESC;

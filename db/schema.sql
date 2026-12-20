-- Cloudflare D1 Schema for sharps-disposal-map.webmaster-kazu.com (v3.2)
-- Compatible with existing v3.0 / v3.1 tables (no ALTER TABLE required!).
-- Status lifecycle: 'new' -> 'reviewed' -> 'applied' -> 'resolved' (or 'spam')
--   * 'applied':  synced into spots.json; stays active for sticky Type B/D & Fee warnings
--   * 'resolved': issue confirmed fixed (e.g., kiosk reopened or confirmed $0 again); excluded from active alerts
--   * 'spam':     excluded from all aggregations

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
  status TEXT NOT NULL DEFAULT 'new', -- 'new' | 'reviewed' | 'applied' | 'resolved' | 'spam'
  notify_status TEXT DEFAULT '',    -- 'email:ok' | 'webhook:ok' | 'skipped' | 'error:...'
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_submissions_cat_status ON submissions(category, status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_submissions_spot_created ON submissions(spot_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_submissions_ip_created ON submissions(ip_hash, created_at DESC);

-- =============================================================================
-- v3.2 Maintenance Queries (Cloudflare D1 Console or wrangler)
-- =============================================================================
-- 1) Latest 20 unreviewed submissions:
--    SELECT id, created_at, category, outcome, spot_id, name, fee_paid, container_size, contact_email, note
--    FROM submissions WHERE status = 'new' ORDER BY created_at DESC LIMIT 20;
--
-- 2) Export per-type sticky & decay signals for sync_d1_signals.py:
--    npx wrangler d1 execute sharps-map-db --remote --file=db/export_signals.sql --json > work/d1_signals.json
--
-- 3) Resolve a fixed sticky issue (e.g., after re-verifying a kiosk reopened or fee changed back to $0):
--    UPDATE submissions SET status = 'resolved' WHERE spot_id = 'SPOT_ID_HERE' AND outcome IN ('refused_type_b','refused_type_d','accepted_fee');

-- =============================================================================
-- v5.4 Privacy-First Outbound Click & Route Success Analytics (No PII / No IP)
-- =============================================================================
CREATE TABLE IF NOT EXISTS outbound_events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  event_name TEXT NOT NULL,
  target TEXT DEFAULT '',
  page_path TEXT DEFAULT '',
  country TEXT DEFAULT '',
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_outbound_event_created ON outbound_events(event_name, created_at DESC);

-- Sample 30-day partner & conversion pitch metrics query:
--   SELECT event_name, target, COUNT(*) AS clicks
--   FROM outbound_events
--   WHERE created_at >= datetime('now', '-30 days')
--   GROUP BY event_name, target
--   ORDER BY clicks DESC LIMIT 30;

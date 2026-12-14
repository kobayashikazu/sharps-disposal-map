-- v3.2 Per-Type Persistence & Asymmetric Reset Signal Query (Cloudflare D1 / SQLite)
-- Eliminates the flat 90-day cliff so removed kiosks (Type D), blanket bans (Type B),
-- and POS fees (accepted_fee) never silently resurrect on day 91.
--
-- Export JSON for scripts/sync_d1_signals.py:
--   npx wrangler d1 execute sharps-map-db --remote --file=db/export_signals.sql --json > work/d1_signals.json

WITH valid_subs AS (
  SELECT
    spot_id,
    outcome,
    ip_hash,
    TRIM(COALESCE(fee_paid, '')) AS fee_paid,
    created_at
  FROM submissions
  WHERE category = 'verification'
    AND TRIM(spot_id) != ''
    AND status NOT IN ('spam', 'resolved')
),
latest_markers AS (
  SELECT
    spot_id,
    MAX(CASE WHEN outcome = 'refused_type_a'
             AND created_at >= strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '-30 days')
             THEN created_at END) AS last_type_a_at,
    MAX(CASE WHEN outcome IN ('refused_type_b', 'refused_type_d')
             THEN created_at END) AS last_type_bd_at,
    MAX(CASE WHEN outcome = 'accepted_fee'
             THEN created_at END) AS last_fee_at,
    MAX(CASE WHEN outcome = 'refused_type_c'
             AND created_at >= strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '-90 days')
             THEN created_at END) AS last_type_c_at,
    MAX(CASE WHEN outcome = 'accepted_free'
             THEN created_at END) AS last_accepted_free_at
  FROM valid_subs
  GROUP BY spot_id
)
SELECT
  v.spot_id,
  -- Type A (staffing fact): fast 30-day expiry
  COUNT(DISTINCT CASE WHEN v.outcome = 'refused_type_a'
                      AND v.created_at >= strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '-30 days')
                      THEN v.ip_hash END) AS type_a_30d,
  -- Type B / D (policy / physical fact): STICKY until status = 'resolved'
  COUNT(DISTINCT CASE WHEN v.outcome = 'refused_type_b' THEN v.ip_hash END) AS type_b_sticky,
  COUNT(DISTINCT CASE WHEN v.outcome = 'refused_type_d' THEN v.ip_hash END) AS type_d_sticky,
  -- Combined unique active refusal reporters (Type A 30d + Type B/D sticky)
  COUNT(DISTINCT CASE
    WHEN v.outcome IN ('refused_type_b', 'refused_type_d')
      OR (v.outcome = 'refused_type_a' AND v.created_at >= strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '-30 days'))
    THEN v.ip_hash END) AS refusal_active_unique,
  -- Fee surprise (POS fact): STICKY until status = 'resolved' or superseded by 2 distinct newer $0 reports
  COUNT(DISTINCT CASE WHEN v.outcome = 'accepted_fee' THEN v.ip_hash END) AS fee_surprise_sticky,
  (
    SELECT v2.fee_paid
    FROM valid_subs v2
    WHERE v2.spot_id = v.spot_id
      AND v2.outcome = 'accepted_fee'
      AND v2.fee_paid != ''
    ORDER BY v2.created_at DESC
    LIMIT 1
  ) AS latest_fee_paid,
  -- Type C (container size / store-brand bin rule): tracked separately (90-day queue)
  COUNT(DISTINCT CASE WHEN v.outcome = 'refused_type_c'
                      AND v.created_at >= strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '-90 days')
                      THEN v.ip_hash END) AS type_c_90d,
  -- Asymmetric reset signals: newer accepted_free reports after each adverse event
  COUNT(DISTINCT CASE
    WHEN v.outcome = 'accepted_free'
     AND m.last_type_a_at IS NOT NULL
     AND v.created_at > m.last_type_a_at
     AND NOT EXISTS (
       SELECT 1 FROM valid_subs va
       WHERE va.spot_id = v.spot_id
         AND va.outcome = 'refused_type_a'
         AND va.ip_hash = v.ip_hash
         AND va.created_at >= strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '-30 days')
     )
    THEN v.ip_hash END) AS free_after_type_a_distinct,
  COUNT(DISTINCT CASE
    WHEN v.outcome = 'accepted_free'
     AND m.last_fee_at IS NOT NULL
     AND v.created_at > m.last_fee_at
    THEN v.ip_hash END) AS free_after_fee_distinct,
  COUNT(DISTINCT CASE
    WHEN v.outcome = 'accepted_free'
     AND m.last_type_bd_at IS NOT NULL
     AND v.created_at > m.last_type_bd_at
    THEN v.ip_hash END) AS free_after_bd_distinct,
  -- Explainability dates (YYYY-MM-DD derived in sync script)
  m.last_type_a_at,
  m.last_type_bd_at,
  m.last_fee_at,
  m.last_type_c_at,
  m.last_accepted_free_at,
  MAX(v.created_at) AS last_report_at
FROM valid_subs v
JOIN latest_markers m ON m.spot_id = v.spot_id
GROUP BY v.spot_id
ORDER BY type_d_sticky DESC, type_b_sticky DESC, fee_surprise_sticky DESC, type_a_30d DESC;

-- v3.1 Community Signal Aggregation Query (Cloudflare D1 / SQLite)
-- Deduplicates by distinct ip_hash, separates Type A/B/D refusals from Type C container rules,
-- tracks Fee Surprises (accepted_fee) separately, and highlights 14-day recency for faster triage.
--
-- Export JSON for scripts/sync_d1_signals.py:
--   npx wrangler d1 execute sharps-map-db --remote --file=db/export_signals_90d.sql --json > work/d1_signals.json

SELECT
  spot_id,
  -- Refusal unique reporters (excluding Type C container-size rules)
  COUNT(DISTINCT CASE WHEN outcome IN ('refused_type_a','refused_type_b','refused_type_d') THEN ip_hash END) AS refusal_unique_90d,
  COUNT(DISTINCT CASE WHEN outcome IN ('refused_type_a','refused_type_b','refused_type_d')
                      AND created_at >= strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '-14 days') THEN ip_hash END) AS refusal_unique_14d,
  COUNT(DISTINCT CASE WHEN outcome = 'refused_type_a' THEN ip_hash END) AS type_a_90d,
  COUNT(DISTINCT CASE WHEN outcome = 'refused_type_b' THEN ip_hash END) AS type_b_90d,
  COUNT(DISTINCT CASE WHEN outcome = 'refused_type_d' THEN ip_hash END) AS type_d_90d,
  -- Type C (container size / store-brand bin only) tracked separately so it updates rules rather than penalizing the site
  COUNT(DISTINCT CASE WHEN outcome = 'refused_type_c' THEN ip_hash END) AS type_c_90d,
  -- Fee surprises (moves faster than Type A refusal: 1 distinct report softens $0 Free badge)
  COUNT(DISTINCT CASE WHEN outcome = 'accepted_fee' THEN ip_hash END) AS fee_surprise_unique_90d,
  MAX(CASE WHEN outcome = 'accepted_fee' AND TRIM(fee_paid) != '' THEN fee_paid END) AS latest_fee_paid,
  -- Positive free confirmations (can help clear stale soft warnings during human review)
  COUNT(DISTINCT CASE WHEN outcome = 'accepted_free' THEN ip_hash END) AS accepted_free_90d,
  MAX(CASE WHEN outcome IN ('refused_type_a','refused_type_b','refused_type_d') THEN outcome END) AS latest_refusal_type,
  MAX(created_at) AS last_report_at
FROM submissions
WHERE category = 'verification'
  AND TRIM(spot_id) != ''
  AND status != 'spam'
  AND created_at >= strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '-90 days')
GROUP BY spot_id
ORDER BY type_b_90d DESC, type_d_90d DESC, fee_surprise_unique_90d DESC, refusal_unique_14d DESC, refusal_unique_90d DESC;

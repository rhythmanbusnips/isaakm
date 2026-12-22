-- Synthetic showcase on 2026-12-16. Change selectors for a different fixture.
BEGIN READ ONLY;
EXPLAIN (ANALYZE,BUFFERS)
SELECT t.id, t.status, e.account_id, e.direction, e.amount FROM transactions t
LEFT JOIN ledger_entries e ON t.id=e.transaction_id
WHERE t.created_by=2 AND t.idempotency_key='demo-v1-send-0' ORDER BY e.id;
EXPLAIN (ANALYZE,BUFFERS)
SELECT e.id,e.transaction_id,t.type,e.direction,e.amount,a.currency,e.account_id,c.account_id,e.created_at
FROM ledger_entries e JOIN accounts a ON a.id=e.account_id
JOIN transactions t ON t.id=e.transaction_id
LEFT JOIN ledger_entries c ON c.transaction_id=e.transaction_id AND c.id<>e.id
WHERE a.user_id=2 AND e.account_id=4 ORDER BY e.created_at DESC,e.id DESC LIMIT 20 OFFSET 0;
-- Check index access only. The real publisher also locks rows with SKIP LOCKED.
EXPLAIN (ANALYZE,BUFFERS)
SELECT id,event_id,message_key FROM outbox_events WHERE published_at IS NULL ORDER BY id LIMIT 100;
COMMIT;

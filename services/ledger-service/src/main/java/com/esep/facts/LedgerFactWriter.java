package com.esep.facts;

import com.esep.outbox.OutboxRepository;
import jakarta.persistence.EntityManager;
import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.*;
import tools.jackson.databind.json.JsonMapper;
import java.nio.charset.StandardCharsets;
import java.util.*;

@Component
@RequiredArgsConstructor
public class LedgerFactWriter {
    public static final String POSTINGS_TOPIC="esep.ledger.postings.v1";
    public static final String ACCOUNTS_TOPIC="esep.ledger.accounts.v1";
    private final EntityManager entities;
    private final JdbcTemplate jdbc;
    private final OutboxRepository outbox;
    private final JsonMapper mapper;
    @Transactional(propagation=Propagation.MANDATORY)
    public void posted(long id){
        entities.flush(); // Read authoritative PostgreSQL decimal/timestamp precision, not unflushed JVM values.
        var event=transactionSnapshot(id,UUID.randomUUID());
        outbox.append(event.eventId(),"transaction",id,PostingEvent.TYPE,String.valueOf(id),mapper.writeValueAsString(event),POSTINGS_TOPIC);
    }
    @Transactional(propagation=Propagation.MANDATORY)
    public void accountChanged(long id){
        entities.flush();var event=accountSnapshot(id,UUID.randomUUID());
        outbox.append(event.eventId(),"account",id,AccountEvent.TYPE,String.valueOf(id),mapper.writeValueAsString(event),ACCOUNTS_TOPIC);
    }
    public PostingEvent transactionSnapshot(long id, UUID eventId) {
        return postings("WHERE id = ?", ignored -> eventId, id).getFirst();
    }

    public List<PostingEvent> transactionPage(long after, int limit) {
        return postings("WHERE id > ? AND status = 'COMPLETED' ORDER BY id LIMIT ?",
                id -> backfillId("transaction", id, 1), after, limit);
    }

    // Page transaction IDs before the join, so the last entry cannot be cut off by LIMIT.
    private List<PostingEvent> postings(String selection, java.util.function.LongFunction<UUID> eventId,
                                        Object... args) {
        String sql = """
                SELECT t.id AS tx, t.type AS tx_type, t.created_at AS occurred,
                       e.id, e.account_id, a.user_id, a.type, a.currency, e.direction, e.amount, e.created_at
                FROM (SELECT id, type, created_at FROM transactions %s) t
                LEFT JOIN ledger_entries e ON e.transaction_id = t.id
                LEFT JOIN accounts a ON a.id = e.account_id
                ORDER BY t.id, e.id
                """.formatted(selection);
        return jdbc.query(sql, rs -> {
            Map<Long, PostingEvent> events = new LinkedHashMap<>();
            while (rs.next()) {
                long id = rs.getLong("tx");
                if (rs.getObject("id") == null) throw new IllegalStateException("Transaction without entries");
                var event = events.get(id);
                if (event == null) {
                    event = new PostingEvent(1, PostingEvent.TYPE, "ledger-service", eventId.apply(id), id,
                            rs.getString("tx_type"), rs.getTimestamp("occurred").toInstant(), new ArrayList<>());
                    events.put(id, event);
                }
                event.postings().add(new PostingEvent.Posting(rs.getLong("id"), rs.getLong("account_id"),
                        rs.getLong("user_id"), rs.getString("type"), rs.getString("currency"),
                        rs.getString("direction"), rs.getBigDecimal("amount").toPlainString(),
                        rs.getTimestamp("created_at").toInstant()));
            }
            return List.copyOf(events.values());
        }, args);
    }

    public AccountEvent accountSnapshot(long id, UUID eventId) {
        return jdbc.queryForObject("SELECT * FROM accounts WHERE id = ?", (rs, n) -> account(rs, eventId), id);
    }

    public List<AccountEvent> accountPage(long after, int limit) {
        return jdbc.query("SELECT * FROM accounts WHERE id > ? ORDER BY id LIMIT ?", (rs, n) ->
                account(rs, backfillId("account", rs.getLong("id"), rs.getLong("version"))), after, limit);
    }

    private static AccountEvent account(java.sql.ResultSet rs, UUID eventId) throws java.sql.SQLException {
        var closed = rs.getTimestamp("closed_at");
        return new AccountEvent(1, AccountEvent.TYPE, "ledger-service", eventId, rs.getLong("id"),
                rs.getLong("user_id"), rs.getString("type"), rs.getString("currency"),
                rs.getString("status"), rs.getLong("version"), rs.getTimestamp("created_at").toInstant(),
                closed == null ? null : closed.toInstant());
    }
    public static UUID backfillId(String kind,long id,long version){
        return UUID.nameUUIDFromBytes(("ledger:backfill:v1:"+kind+":"+id+":"+version).getBytes(StandardCharsets.UTF_8));
    }
}

package com.esep.transaction;

import com.esep.common.exception.PostgresConstraint;
import com.esep.security.CurrentUser;
import com.esep.transaction.dto.DepositRequest;
import com.esep.transaction.dto.TransactionResponse;
import com.esep.transaction.dto.TransactionResult;
import com.esep.transaction.dto.TransferRequest;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.stereotype.Service;

/**
 * Entry point for controllers. Intentionally NOT @Transactional:
 * it handles the case when two requests with the same Idempotency-Key ran in parallel
 * on different accounts (so they did not wait on each other's locks).
 * The UNIQUE index lets only one INSERT win; the loser's transaction is rolled back,
 * and here, outside of it, we read and return the winner's result.
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class TransactionService {

    private final TransactionProcessor processor;

    public TransactionResult transfer(CurrentUser currentUser, String idempotencyKey, TransferRequest request) {
        try {
            return processor.transfer(currentUser, idempotencyKey, request);
        } catch (DataIntegrityViolationException e) {
            return replayOrRethrow(currentUser, idempotencyKey, request.fingerprint(), e);
        }
    }

    public TransactionResult deposit(CurrentUser currentUser, String idempotencyKey, DepositRequest request) {
        try {
            return processor.deposit(currentUser, idempotencyKey, request);
        } catch (DataIntegrityViolationException e) {
            return replayOrRethrow(currentUser, idempotencyKey, request.fingerprint(), e);
        }
    }

    public java.util.Optional<TransactionResponse> lookup(CurrentUser user, String key) {
        return processor.lookup(user, key);
    }

    public TransactionResponse getById(CurrentUser currentUser, Long id) {
        return processor.getById(currentUser, id);
    }

    private TransactionResult replayOrRethrow(CurrentUser currentUser, String idempotencyKey, String requestHash,
                                              DataIntegrityViolationException e) {
        if (!PostgresConstraint.unique(e, "uq_transactions_created_by_idempotency_key")) {
            throw e;
        }
        TransactionResult result = processor.findReplay(currentUser, idempotencyKey, requestHash)
                .orElseThrow(() -> e);
        log.info("Idempotency race resolved by replay");
        return result;
    }
}

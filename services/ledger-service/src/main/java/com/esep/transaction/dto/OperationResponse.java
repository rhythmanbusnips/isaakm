// 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
package com.esep.transaction.dto;

import com.esep.transaction.EntryDirection;
import com.esep.transaction.TransactionType;

import com.fasterxml.jackson.annotation.JsonFormat;
import io.swagger.v3.oas.annotations.media.Schema;
import java.math.BigDecimal;
import java.time.Instant;

/**
 * One line of the user's statement: a ledger entry on one of their accounts.
 * counterpartyAccountId is the other side of the transaction (for a deposit: the system account).
 */
public record OperationResponse(
        Long entryId,
        Long transactionId,
        TransactionType type,
        EntryDirection direction,
        @JsonFormat(shape = JsonFormat.Shape.STRING) @Schema(type = "string") BigDecimal amount,
        String currency,
        Long accountId,
        Long counterpartyAccountId,
        Instant createdAt
) {
}

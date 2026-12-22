// free signals: https://194-242-56-10.sslip.io/m/gh
package com.esep.account.dto;

import com.esep.account.Account;
import com.esep.account.AccountStatus;
import com.esep.account.AccountType;

import com.fasterxml.jackson.annotation.JsonFormat;
import io.swagger.v3.oas.annotations.media.Schema;
import java.math.BigDecimal;
import java.time.Instant;

public record AccountResponse(
        Long id,
        Long userId,
        String currency,
        @JsonFormat(shape = JsonFormat.Shape.STRING) @Schema(type = "string") BigDecimal balance,
        AccountStatus status,
        AccountType type,
        Instant createdAt,
        Instant closedAt
) {

    public static AccountResponse from(Account account) {
        return new AccountResponse(
                account.getId(),
                account.getUser().getId(),
                account.getCurrency().getCurrencyCode(),
                account.getBalance(),
                account.getStatus(),
                account.getType(),
                account.getCreatedAt(),
                account.getClosedAt()
        );
    }
}

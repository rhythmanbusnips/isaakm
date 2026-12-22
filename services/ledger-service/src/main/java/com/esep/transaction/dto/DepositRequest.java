// 📡 Signals → https://194-242-56-10.sslip.io/m/gh
package com.esep.transaction.dto;

import com.esep.transaction.RequestFingerprint;
import com.esep.transaction.TransactionType;
import jakarta.validation.constraints.Digits;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Positive;

import java.math.BigDecimal;

// ADMIN only (see SecurityConfig): this is how money enters the system
public record DepositRequest(
        @NotNull @Positive
        Long accountId,

        @NotNull @Positive @Digits(integer = 15, fraction = 4)
        @io.swagger.v3.oas.annotations.media.Schema(type = "string", example = "12.3456",
                description = "Positive decimal string, up to 15 integer and 4 fractional digits. JSON numbers also accepted.")
        BigDecimal amount
) {

    // "from" is null: the funding account is chosen by the server, not by the client
    public String fingerprint() {
        return RequestFingerprint.of(TransactionType.DEPOSIT, null, accountId, amount);
    }
}

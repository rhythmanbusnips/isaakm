// free signals: https://194-242-56-10.sslip.io/m/gh
package com.esep.transaction.dto;

import com.esep.transaction.RequestFingerprint;
import com.esep.transaction.TransactionType;
import jakarta.validation.constraints.Digits;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Positive;

import java.math.BigDecimal;

public record TransferRequest(
        @NotNull @Positive
        Long fromAccountId,

        @NotNull @Positive
        Long toAccountId,

        // NUMERIC(19,4): at most 15 digits before the point and 4 after
        @NotNull @Positive @Digits(integer = 15, fraction = 4)
        @io.swagger.v3.oas.annotations.media.Schema(type = "string", example = "12.3456",
                description = "Positive decimal string, up to 15 integer and 4 fractional digits. JSON numbers also accepted.")
        BigDecimal amount
) {

    public String fingerprint() {
        return RequestFingerprint.of(TransactionType.TRANSFER, fromAccountId, toAccountId, amount);
    }
}

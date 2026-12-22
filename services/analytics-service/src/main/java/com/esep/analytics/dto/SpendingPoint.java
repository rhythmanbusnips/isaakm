// 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
package com.esep.analytics.dto;

import com.fasterxml.jackson.annotation.JsonFormat;
import io.swagger.v3.oas.annotations.media.Schema;
import java.math.BigDecimal;
import java.time.LocalDate;

public record SpendingPoint(LocalDate periodStart,
        @JsonFormat(shape = JsonFormat.Shape.STRING) @Schema(type = "string") BigDecimal total, long operations) {
}

// 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
package com.esep.analytics.dto;

import java.math.BigDecimal;
import java.time.LocalDate;

public record MovingAveragePoint(LocalDate day, BigDecimal total, BigDecimal movingAverage) {
}

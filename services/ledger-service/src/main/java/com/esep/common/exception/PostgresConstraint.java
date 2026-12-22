// 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
package com.esep.common.exception;

import org.postgresql.util.PSQLException;
import org.springframework.dao.DataIntegrityViolationException;

/** Match structured server diagnostics only. Localized SQL messages are not a contract. */
public final class PostgresConstraint {
    private PostgresConstraint() {}

    public static boolean unique(DataIntegrityViolationException failure, String name) {
        if (!(failure.getMostSpecificCause() instanceof PSQLException pg)) return false;
        var details = pg.getServerErrorMessage();
        return "23505".equals(pg.getSQLState()) && details != null && name.equals(details.getConstraint());
    }
}

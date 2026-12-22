// 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
package com.esep.support;

import org.postgresql.util.PSQLException;
import org.postgresql.util.ServerErrorMessage;
import org.springframework.dao.DataIntegrityViolationException;

public final class DatabaseFailure {
    private DatabaseFailure() {}

    public static DataIntegrityViolationException violation(String state, String constraint) {
        var error = new ServerErrorMessage("SERROR\0C" + state + "\0n" + constraint + "\0\0");
        return new DataIntegrityViolationException("INSERT failed", new PSQLException(error));
    }
}

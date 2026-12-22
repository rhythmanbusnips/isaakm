// 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
package com.esep.common.exception;

/** The request parameters are invalid in combination (e.g. from > to), even if each one is valid alone. */
public class InvalidRequestException extends RuntimeException {

    public InvalidRequestException(String message) {
        super(message);
    }
}

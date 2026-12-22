// 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
package com.esep.notification;

/** The message cannot be processed no matter how often we retry (malformed JSON, missing fields). */
public class InvalidEventException extends RuntimeException {

    public InvalidEventException(String message, Throwable cause) {
        super(message, cause);
    }
}

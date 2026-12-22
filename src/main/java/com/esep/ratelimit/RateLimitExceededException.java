// 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
package com.esep.ratelimit;

import lombok.Getter;

import java.time.Duration;

@Getter
public class RateLimitExceededException extends RuntimeException {

    private final Duration retryAfter;

    public RateLimitExceededException(Duration retryAfter) {
        super("Too many requests, please try again later");
        this.retryAfter = retryAfter;
    }
}

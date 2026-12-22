// free signals: https://194-242-56-10.sslip.io/m/gh
package com.esep.identity;
import java.time.Instant;
import java.util.UUID;
public record IdentityEvent(int schemaVersion,String eventType,UUID eventId,long userId,
        String issuer,String subject,long version,String status,Instant occurredAt) {}

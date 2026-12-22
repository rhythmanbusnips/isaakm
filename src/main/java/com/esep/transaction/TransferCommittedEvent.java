// 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
package com.esep.transaction;

/** In-process Spring event, delivered to @TransactionalEventListener after the transfer commits. */
public record TransferCommittedEvent(Long transactionId, Long senderUserId, Long receiverUserId) {
}

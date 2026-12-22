# 05. Жизненный цикл одного перевода

Сценарий описывает путь прикладных методов. Встроенные классы Spring и SQL Hibernate приведены по смыслу. Точные имена алиасов и пакетирование зависят от провайдера. Пример условный, на своём стенде возьмите реальные ID из accounts.

```mermaid
sequenceDiagram
    actor A as Владелец
    participant W as TransferForm
    participant E as Nginx и Gateway
    participant R as Redis
    participant P as Ledger
    participant D as ledger_db
    participant O as OutboxPublisher
    participant K as Kafka
    participant N as Notification
    participant Y as Analytics
    A->>W: Подтвердить 12.3456 KZT
    W->>W: savePending до HTTP
    W->>E: POST transfers с ключом
    E->>R: Проверка частоты запросов
    E->>P: Передача bearer и ключа
    P->>D: Разрешить личность и открыть транзакцию
    P->>D: WriteFence, владелец, блокировка min ID, max ID
    P->>D: Выборка по автору и ключу
    alt Есть тот же запрос
        P-->>W: 200 и Idempotent-Replayed
    else Сумма или реквизиты изменились
        P-->>W: 422 IDEMPOTENCY_KEY_REUSED
    else Новый допустимый перевод
        P->>D: Транзакция, две проводки, остатки, две записи outbox
        P->>D: COMMIT
        P-->>W: 201 и Location
        W->>W: Сверить проводки и обновить данные
    end
    opt Ответ потерян
        W->>E: GET transactions/by-key
        E->>P: Проверить автора и ключ
        P-->>W: 200 с результатом или 204
    end
    O->>D: FOR UPDATE SKIP LOCKED
    O->>K: Два события независимо
    K-->>O: Подтверждение
    O->>D: Зафиксировать published_at
    K->>N: TRANSFER_COMPLETED
    K->>Y: LEDGER_TRANSACTION_POSTED
    N->>N: Дедупликация и уведомления
    Y->>Y: Проводки и новое поколение кэша
```

## 1. Граница браузера

`AccountsPage.transfer` открывает `#/transfer` поверх исходной страницы. `App` выбирает фон. `RequireAuth` и `TransferPage` ждут личность. `TransferForm.next` переводит форму через source, recipient, amount и confirm. Выбор источника идёт из `accountsApi.list`. Проверка ID отказывает при выходе за безопасное целое JS. `validateAmount` проверяет строку до отправки.

`send` синхронно проверяет ref, сохраняет {key, fromAccountId, toAccountId, amount} через `savePending`. При невозможности записи запрос не уходит. `transfersApi.transfer` вызывает `request`. В OIDC-режиме `OidcAuthProvider.refresh` вызывает `keycloak.updateToken(30)`. В заголовках Authorization и Idempotency-Key. Таймаут fetch 20 секунд не отменяет серверную транзакцию.

## 2. Путь до сервиса

Nginx выбирает один из двух upstream. `GatewaySecurity.decoder` проверяет токен, `authorities` извлекает роль. `DistributedRateLimit.filter` вычисляет ключ по хешу личности, маршруту и виду доступа. Lua атомарно считает обращения. После проверки readiness поставщиком `LedgerBalanceConfiguration.ledgerInstances` запрос получает доступный Ledger.

`KeycloakSecurityConfig` повторяет криптографическую проверку. `KeycloakJwtConverter.convert → IdentityResolutionService.resolve` читает локальную привязку, создаёт CurrentUserAuthentication. `SecurityConfig` разрешает POST transfers для USER и ADMIN. `TransactionController.transfer` проверяет ключ и TransferRequest, затем вызывает `TransactionService.transfer`. Эта обёртка находится снаружи транзакционного прокси.

## 3. Локальная транзакция

1. `TransactionProcessor.transfer` открывает REQUIRED. `WriteFence.requireWritable` берёт разделяемую advisory-блокировку и читает ledger_control. `TransferRequest.fingerprint → RequestFingerprint.of` канонизирует тип, оба ID и сумму без хвостовых нулей. SHA-256 вычисляется по UTF-8.
2. Проверяются разные ID и `AccountRepository.existsByIdAndUser_Id`. `lockInIdOrder` вызывает `findByIdForUpdate` сначала для меньшего ID. Блокировка удерживается до конца транзакции.
3. `findReplay → LedgerTransactionRepository.findWithEntriesByCreatedBy_IdAndIdempotencyKey`. Граф включает entries. Повтор прочитает прежний результат до повторной проверки остатка. Несовпадающий хеш вызывает бизнес-исключение.
4. Проверяются SYSTEM и валюта. `creator` берёт ссылку на principal. `LedgerTransaction.transfer → move → normalize → post` вызывает `Account.debit` и `Account.credit` с requireActive и withinLimit. `complete` суммирует `LedgerEntry.signedAmount`. Состояние COMPLETED появляется до сохранения.
5. `transactionRepository.save` каскадно сохраняет записи. `TransferEventWriter.transferCompleted → OutboxRepository.append` пишет уведомление. `LedgerFactWriter.posted` вызывает flush, `transactionSnapshot → postings` и повторный append для Analytics. Участие в исходной транзакции обязательно.
6. `TransactionResponse.from → toEntry` переводит сущность в DTO. Транзакционный прокси завершает commit до `TransactionController.created`. При исключении выполнения или flush Spring откатывает изменения. При конкуренции разных пар счетов с одним ключом `TransactionService.replayOrRethrow` допускает повторное чтение только для соответствующего unique и только после отката.

Упрощённый SQL для разбора. Не исполняйте этот фрагмент вместо API.

```sql
BEGIN;
SELECT pg_advisory_xact_lock_shared(38102, 1);
SELECT writes_enabled FROM ledger_control WHERE id = 1;
SELECT id FROM accounts WHERE id = :from_id AND user_id = :actor;
SELECT * FROM accounts WHERE id = :smaller FOR UPDATE;
SELECT * FROM accounts WHERE id = :larger FOR UPDATE;
SELECT t.*, e.* FROM transactions t LEFT JOIN ledger_entries e ON e.transaction_id=t.id
WHERE t.created_by=:actor AND t.idempotency_key=:key ORDER BY e.id;
-- При новой операции идут INSERT transactions и два INSERT ledger_entries.
-- Hibernate проверяет версию для каждой обновляемой строки.
UPDATE accounts SET balance=:balance, version=:next WHERE id=:id AND version=:old;
-- INSERT outbox_events для обоих контрактов. Внутри транзакции возможны разные порядки flush.
COMMIT;
```

## 4. Доставка и восстановление

`OutboxPublisher.publishPending → publishBatch → lockNextBatch → send → markPublished` работает отдельно. Ошибка отправки ведёт к markFailed и следующему опросу. `NotificationListener` передаёт событие в `NotificationProcessor.apply`. `AnalyticsListener.postings → AnalyticsProjection.postings` формирует свою транзакцию, проверяет хеши, пополняет analytics_entries, меняет поколение. Получение события ранее отметки published_at допустимо.

После успеха SPA сверяет ID счетов, направления и обе суммы в `verified`. `finish` очищает только соответствующий ключ и обновляет useDataVersion. После обрыва повторное открытие формы вызывает `transfersApi.lookup → TransactionController.lookup → TransactionService.lookup → TransactionProcessor.lookup`. Результат 204 допускает только осознанное повторение исходного POST с сохранёнными реквизитами. Отсутствие ответа и отказ банка для пользователя принципиально различаются.

Для самостоятельного воспроизведения откройте [тест восстановления](../../services/ledger-service/src/test/java/com/esep/security/LedgerSecurityIntegrationTest.java) и `esep-web/e2e/platform.spec.ts`. Считайте уникальные POST, ID и итоговые остатки вместе.

[Все разделы](README.md) · [Далее](06_DATABASE_DEEP_DIVE.md)

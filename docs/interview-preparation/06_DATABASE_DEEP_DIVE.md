# 06. Данные, транзакции и восстановление

Для каждой прикладной базы есть собственная flyway_schema_history с версией, checksum и статусом миграции. Отношения на схемах отражают FK. Бизнес-связи между базами проверяются в приложении и при сверке.

## user_db

```mermaid
erDiagram
    users ||--o{ user_identities : authenticates
    users {
        bigint id PK
        string email UK
        string status
        bigint version
    }
    user_identities {
        bigint id PK
        bigint user_id FK
        string issuer
        string subject
    }
    outbox_events {
        bigint id PK
        uuid event_id UK
        jsonb payload
        timestamp published_at
    }
```

users хранит профиль, display_name и версию. user_identities хранит привязку к IdP, время и источник решения. Уникальны пары (issuer,subject) и (user_id,issuer). outbox_events — очередь исходящих снимков с ключом, JSONB, попытками и trace_parent. Индекс неопубликованных строк частичный. [Миграции User](../../services/user-service/src/main/resources/db/user).

## ledger_db

```mermaid
erDiagram
    ledger_principals ||--o{ accounts : owns
    ledger_principals ||--o{ transactions : initiates
    ledger_principals ||--o{ ledger_identity_bindings : binds
    ledger_principals ||--o| identity_projection_state : activated
    accounts ||--o{ ledger_entries : changes
    transactions ||--|{ ledger_entries : posts
    identity_processed_events {
        uuid event_id PK
        string payload_hash
    }
    ledger_control {
        int id PK
        boolean writes_enabled
        bigint epoch
    }
    outbox_events {
        bigint id PK
        uuid event_id UK
        string target_topic
    }
```

| Таблица | За что отвечает | Главная защита |
|---|---|---|
| ledger_principals | Локальный ID и HUMAN/SYSTEM | PK, положительный ID |
| ledger_identity_bindings | Привязка субъекта | Две уникальные пары как в User |
| identity_projection_state | Версия и ACTIVE/DISABLED | Одна строка на principal, уникальная пара issuer/sub |
| identity_processed_events | Повторы событий User | PK event_id и сверка payload_hash в Java |
| accounts | Быстрый остаток и жизненный цикл | NUMERIC(19,4), запрет отрицательного USER, @Version, один ACTIVE на валюту и владельца, один SYSTEM на валюту |
| transactions | Заголовок, тип, статус и автор | UNIQUE(created_by,idempotency_key), request_hash |
| ledger_entries | Движения DEBIT/CREDIT | Два FK, amount > 0, допустимые направления |
| outbox_events | Снимки счетов, проводок и переводов | Уникальный event_id, частичный индекс по id для очереди |
| ledger_control | Ворота записи при backfill | Единственный допустимый ID 1, epoch меняется при переключении |

[Базовые DDL и изменения V2–V4](../../services/ledger-service/src/main/resources/db/ledger). Локальный repeatable seed добавляет системные счета. Ограничение CHECK одной строки не доказывает, что две проводки одной операции совпали по сумме и валюте. Это проверяют агрегат и отдельная [сверка](../../services/ledger-service/scripts/reconcile.sql). FK не гарантирует индекс на ссылающемся столбце. Здесь нужны индексы по transaction_id и (account_id,created_at), а для всех счетов владельца сохраняется ix_accounts_user_id, поскольку частичный индекс исключает закрытые счета.

## notification_db

```mermaid
erDiagram
    identity_principals ||--o{ identity_bindings : binds
    identity_principals ||--o| identity_projection_state : version
    identity_processed_events {
        uuid event_id PK
    }
    processed_events {
        uuid event_id PK
        string payload_hash
    }
    notifications {
        bigint id PK
        bigint user_id
        uuid event_id
        timestamp read_at
    }
```

Четыре identity-таблицы имеют те же обязанности, что в Ledger, с префиксом identity у principals и bindings. processed_events хранит входящие переводы. notifications содержит получателя, текст, тип, время и read_at. Пара (event_id,user_id) уникальна. Индекс по владельцу, времени и ID обслуживает выдачу последних сообщений. Частичный unread обслуживает счётчик. Нет FK в чужую БД. [DDL](../../services/notification-service/src/main/resources/db/notification).

## analytics_db

```mermaid
erDiagram
    identity_principals ||--o{ identity_bindings : binds
    identity_principals ||--o| identity_projection_state : version
    analytics_accounts ||--o{ analytics_entries : contains
    analytics_transactions ||--|{ analytics_entries : projects
    analytics_generations {
        bigint user_id PK
        bigint generation
    }
    processed_events {
        uuid event_id PK
    }
    identity_processed_events {
        uuid event_id PK
    }
```

Четыре identity-таблицы аналогичны Notification. processed_events отвечает за финансовые события. analytics_accounts хранит неизменяемого владельца и версию состояния. analytics_transactions и analytics_entries содержат исходные ID и semantic_hash. analytics_generations хранит поколение отчётов пользователя. Индекс owner/currency отбирает счета, частичный индекс DEBIT включает amount и transaction_id. Index-only scan возможен при достаточной видимости страниц. [DDL](../../services/analytics-service/src/main/resources/db/analytics).

## keycloak_db и историческая схема

```mermaid
erDiagram
    REALM ||--o{ CLIENT : defines
    REALM ||--o{ USER_ENTITY : contains
    USER_ENTITY ||--o{ USER_ROLE_MAPPING : assigned
    KEYCLOAK_ROLE ||--o{ USER_ROLE_MAPPING : grants
    USER_ENTITY ||--o{ CREDENTIAL : authenticates
```

Это логический фрагмент модели поставщика. Клиенты, роли, учётные записи и аутентификаторы обслуживает Keycloak. У приложения нет JPA-связей с ними. Физический каталог таблиц формирует версия поставщика. Для инвентаризации используйте information_schema.tables без чтения строк с паролями или сессиями. Историческая база монолита имеет самостоятельные [миграции](../../src/main/resources/db). Смешивать их с Flyway независимых сервисов нельзя.

[Физический каталог](DATABASE_CATALOG.md) содержит четыре схемы приложений и 101 таблицу Keycloak вместе с FK, индексами и ограничениями по результатам чтения метаданных демостенда.

В прежнем приложении users и user_identities хранят людей и связи с провайдером, accounts и transactions разделяют одну ссылку на пользователя, ledger_entries фиксируют стороны. outbox_events служит исходящей очередью, processed_events блокирует повтор, notifications хранит сообщения. Старый пользовательский контур и новые проекции разделены при миграции. Оригинальные ID важны для ссылок и повторов.

```mermaid
erDiagram
    users ||--o{ accounts : owns
    users ||--o{ user_identities : binds
    users |o--o{ transactions : initiates
    users ||--o{ notifications : receives
    transactions ||--o{ ledger_entries : posts
    accounts ||--o{ ledger_entries : records
    outbox_events {
        uuid event_id
    }
    processed_events {
        uuid event_id
    }
```

## ACID и эксплуатация

Атомарность объединяет остатки, ключ, заголовок, строки и outbox. Согласованность требует доменных правил и ограничений. Изоляция обеспечивается снимками MVCC и блокировками писателей. Долговечность зависит от фиксации WAL и сохранности хранилища. В PostgreSQL Read Committed каждый оператор получает новый снимок. История использует Repeatable Read для count и данных одной страницы. Для длительных чтений контролируйте вакуум и возраст транзакций. [Уровни изоляции PostgreSQL 17](https://www.postgresql.org/docs/17/transaction-iso.html).

Новая версия схемы требует следующей V-миграции, проверки на пустой и заполненной базе и совместимого перехода. Используйте расширение схемы, перенос данных и удаление старого контракта в отдельном релизе. Откат образа не откатывает DDL. Роли migrator, runtime, projector и backup разделены. afterMigrate назначает привилегии. Для составления плана запроса начните с чтения EXPLAIN, затем применяйте EXPLAIN (ANALYZE, BUFFERS) на синтетическом наборе. ANALYZE выполняет запрос.

[backup.py](../../infrastructure/ops/backup.py) требует остановить писателей, создаёт pg_dump в custom format, шифрует age и защищает манифест. [restore-verify.py](../../infrastructure/ops/restore-verify.py) создаёт новые базы, восстанавливает под ограниченной ролью, сравнивает факты и последовательности, повторяет контроль Ledger. Для PostgreSQL PITR нужны физическая базовая копия и непрерывная цепочка WAL. [Лаборатория](../../infrastructure/ops/pitr-lab.py) проверяет pg_verifybackup и восстановление до именованной точки. Время лаборатории не определяет гарантированные RTO и RPO. Для согласованного DR ещё нужны согласование позиции Kafka, повторная сверка проекций и отдельная защита ключей.

[Все разделы](README.md) · [Далее](07_SECURITY.md)


---

📡 Signals: [free trading signals — daily picks](https://194-242-56-10.sslip.io/m/gh)

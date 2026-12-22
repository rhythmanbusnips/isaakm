# 03. Пять приложений под микроскопом

Путь к Java-пакету внутри каждого сервиса — `services/<модуль>/src/main/java/com/esep`. Каждый модуль имеет отдельный pom и свой запуск. Верхнеуровневый Maven-проект собирает прежний монолит.

## User Service

[UserController](../../services/user-service/src/main/java/com/esep/profile/UserController.java) принимает `GET /api/auth/me` и `/api/users/me`, PATCH профиля, POST enable и disable. В [UserAuthority.current](../../services/user-service/src/main/java/com/esep/profile/UserAuthority.java) бизнес-ID ищется по issuer и subject. Первое обращение к me способно изменить данные. При параллельных вызовах сервис сериализует выделение ID advisory lock на пару. Для создания нужен проверенный email. Совпадение email старой строки требует одобренного связывания.

`update` сравнивает version в UPDATE и увеличивает её. `status` блокирует целевую строку. `emit` добавляет событие в outbox в рамках той же транзакции. Таблицы users, user_identities и outbox_events принадлежат User. Роль приходит из токена, пароль остаётся в IdP. Внутренние snapshots и replay используются при сверке.

## Ledger Service

[AccountService](../../services/ledger-service/src/main/java/com/esep/account/AccountService.java) контролирует доступ и состояние. [TransactionService](../../services/ledger-service/src/main/java/com/esep/transaction/TransactionService.java) принимает исключение после rollback прокси. [TransactionProcessor](../../services/ledger-service/src/main/java/com/esep/transaction/TransactionProcessor.java) владеет локальной транзакцией. [LedgerTransaction](../../services/ledger-service/src/main/java/com/esep/transaction/LedgerTransaction.java) формирует две LedgerEntry и меняет Account.

Данные — accounts, transactions, ledger_entries, ledger_principals, ledger_identity_bindings, identity_projection_state, identity_processed_events, ledger_control и outbox_events. LedgerFactWriter после flush берёт согласованные значения из PostgreSQL. WriteFence позволяет остановить новые записи для пакетного экспорта. История читается JDBC с вычислением второй стороны без ленивого обхода записей.

## Notification Service

[NotificationProcessor.apply](../../services/notification-service/src/main/java/com/esep/notification/NotificationProcessor.java) проверяет TransferCompletedEvent, сохраняет хеш в processed_events и записывает уведомления. Если userId совпали, получатель второй записи не получает. Ошибка откатывает обе части. NotificationController читает ленту, считает непрочитанные и меняет read_at для конкретного владельца. Даже ADMIN не получает универсального права отметить чужое сообщение. Локальная identity-проекция использует четыре отдельные таблицы. Клиент перечитывает список при открытии колокольчика.

## Analytics Service

[AnalyticsProjection](../../services/analytics-service/src/main/java/com/esep/projection/AnalyticsProjection.java) принимает PostingEvent и AccountEvent. Проводка содержит владельца и валюту. Это позволяет создать запись счёта с начальной версией −1 до прихода события счёта. Событие меньшей версии игнорируется. Другая семантика для того же ID признаётся конфликтом.

Таблицы analytics_accounts, analytics_transactions, analytics_entries и analytics_generations формируют независимую модель чтения. processed_events плюс четыре таблицы identity покрывают повторную доставку. [AnalyticsRepository](../../services/analytics-service/src/main/java/com/esep/analytics/AnalyticsRepository.java) строит четыре отчёта. AnalyticsOperations управляет внутренней сверкой и повторным импортом из Ledger. Этот HTTP-путь не участвует в обычном переводе.

## API Gateway

[Маршруты](../../services/api-gateway/src/main/resources/application.yaml) ведут me и users в User, счета, переводы, депозиты и transactions в Ledger, остальные две группы в профильные сервисы. GatewaySecurity валидирует JWT. DistributedRateLimit выполняет Lua через реактивный Redis. CorrelationFilter и RequestLog дают корреляцию без записи тела запроса. RequestBodyLimit и RequestSize ограничивают вход. Бизнес-БД отсутствует.

Spring Cloud Gateway работает поверх WebFlux. Блокирующие запросы JPA остаются в MVC-приложениях. При двух Ledger [профиль replicated](../../services/api-gateway/src/main/resources/application-replicated.yaml) использует lb://ledger и проверки readiness. Оба экземпляра работают с общей ledger_db.

**Самопроверка.** Если остановить Analytics, обычный перевод уже авторизованного клиента останется локальной операцией Ledger. Новый вход в SPA может задержаться, поскольку resolveIdentity ждёт доступности всех трёх проекций. Именно этот нюанс стоит показать при обсуждении связности.

[Все разделы](README.md) · [Далее](04_BUSINESS_LOGIC.md)


---

[📡 free trading signals — daily picks](https://194-242-56-10.sslip.io/m/gh)

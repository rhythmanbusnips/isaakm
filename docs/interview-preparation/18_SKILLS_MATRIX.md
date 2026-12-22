# 18. Матрица подтверждаемых навыков

Это карта доказательств в проекте. Оценка сложности относится к задаче. 1 — базовая реализация, 2 — несколько слоёв и существенные ограничения, 3 — конкурентность, частичные отказы или согласование нескольких систем. В резюме помечайте ESEP как персональный проект. Включайте только то, что сможете объяснить, воспроизвести и изменить самостоятельно. Новые изменения этого аудита нужно сначала разобрать.

Ссылки на Web закреплены за версией 682f478 из contracts/platform-versions.json.

| Навык | Источник и применение | Сложность | Что объяснить | Как показать | Формулировка для раздела проектов |
|---|---|---:|---|---|---|
| Java 21, BigDecimal | [Account.java](../../services/ledger-service/src/main/java/com/esep/account/Account.java) · дебет, кредит, предел остатка | 3 | scale, compareTo и исключения | два крайних значения | Реализована точная арифметика остатков |
| Spring MVC и DTO | [TransactionController.java](../../services/ledger-service/src/main/java/com/esep/transaction/TransactionController.java) · перевод, история и статус | 2 | валидация тела и заголовков | 201, 200, 204, 422 | Проектирование HTTP-контрактов денежных команд |
| Spring Transactions | [TransactionProcessor.java](../../services/ledger-service/src/main/java/com/esep/transaction/TransactionProcessor.java) · единый commit | 3 | proxy, propagation, rollback | ошибка записи события | Транзакционное проведение двойной записи |
| Spring Data JPA | [LedgerTransactionRepository.java](../../services/ledger-service/src/main/java/com/esep/transaction/LedgerTransactionRepository.java) · чтение операции с проводками | 2 | fetch plan и EntityGraph | SQL по ключу | Загрузка агрегатов без обхода ленивых связей |
| Конкурентность Java | [TransferConcurrencyTest.java](../../services/ledger-service/src/test/java/com/esep/transaction/TransferConcurrencyTest.java) · несколько потоков | 3 | общие строки и расписание | запустить встречные платежи | Проверка конкурирующих транзакций |
| PostgreSQL | [V1__ledger_baseline.sql](../../services/ledger-service/src/main/resources/db/ledger/V1__ledger_baseline.sql) · FK, CHECK, частичная уникальность | 3 | границы декларативных правил | индексы и сверка | Ограничения финансовой модели в PostgreSQL |
| SQLSTATE и JDBC | [PostgresConstraint.java](../../services/ledger-service/src/main/java/com/esep/common/exception/PostgresConstraint.java) · типизированная диагностика | 2 | имя ограничения и 23505 | сравнить FK и UNIQUE | Точное сопоставление нарушений БД с ошибками домена |
| JDBC и MVCC | [OperationHistoryRepository.java](../../services/ledger-service/src/main/java/com/esep/transaction/OperationHistoryRepository.java) · страницы по интервалам | 3 | часовой пояс и снимок | план операции пользователя | SQL-фильтры и история движения средств |
| SQL-оптимизация | [LedgerFactWriter.java](../../services/ledger-service/src/main/java/com/esep/facts/LedgerFactWriter.java) · пакетный экспорт | 3 | LIMIT до JOIN | выборка страницы с двумя сторонами | Устранён N+1 при экспорте проводок |
| Flyway | [LedgerDatabaseIntegrationTest.java](../../services/ledger-service/src/test/java/com/esep/transaction/LedgerDatabaseIntegrationTest.java) · подъём схемы | 2 | checksum и миграция существующих данных | flyway_schema_history | Проверка миграций на PostgreSQL |
| Профили и версии | [UserAuthority.java](../../services/user-service/src/main/java/com/esep/profile/UserAuthority.java) · provisioning и version | 3 | advisory lock и stale update | повторный вход после регистрации | Привязка идентичности и локального бизнес-ID |
| Spring Security | [KeycloakSecurityConfig.java](../../services/ledger-service/src/main/java/com/esep/security/KeycloakSecurityConfig.java) · ресурсный сервер | 3 | issuer, audience, срок | проверка валидной подписи и чужого счёта | Настройка JWT-авторизации и проверок владельца |
| Keycloak и OIDC | [demo.py](../../scripts/demo.py) · включение регистрации и USER | 3 | scope против назначения роли | второй вход и открытие KZT | Локальный OIDC с PKCE и контролем ролей |
| FreeMarker и CSS | [register.ftl](../../infrastructure/showcase/theme/esep/login/register.ftl) · наследование темы | 2 | экраны verification и password | форма 390 px | Адаптация темы Keycloak к дизайну SPA |
| Python и тестовая почта | [inbox.py](../../infrastructure/showcase/mail/inbox.py) · подтверждение тестового адреса | 2 | TTL, одноразовая выдача, изоляция | Verify demo email | Изолированная доставка писем в демонстрационной среде |
| Gateway и WebFlux | [DistributedRateLimit.java](../../services/api-gateway/src/main/java/com/esep/gateway/DistributedRateLimit.java) · реактивное ограничение частоты | 3 | Redis Lua и режим отказа | 429 и тест Redis outage | Распределённое ограничение частоты запросов |
| Kafka и outbox | [OutboxPublisher.java](../../services/ledger-service/src/main/java/com/esep/outbox/OutboxPublisher.java) · публикация после фиксации | 3 | окно ACK и повтор | attempts и published_at | Реализована доставка событий с возможными повторами |
| Обработка сообщений | [NotificationProcessor.java](../../services/notification-service/src/main/java/com/esep/notification/NotificationProcessor.java) · дедупликация и сообщения | 3 | event_id и hash | проверка числа получателей | Идемпотентный обработчик уведомлений |
| Kafka и проекции | [AnalyticsProjection.java](../../services/analytics-service/src/main/java/com/esep/projection/AnalyticsProjection.java) · порядок и восстановление | 3 | event_id, semantic_hash и версии | дважды импортировать один набор | Проверка полноты модели чтения |
| Оконные функции | [AnalyticsRepository.java](../../services/analytics-service/src/main/java/com/esep/analytics/AnalyticsRepository.java) · динамика, ранги, среднее | 3 | AVG, LAG, DENSE_RANK и NULL | нулевой месяц | Аналитические отчёты на PostgreSQL |
| Redis | [AnalyticsCache.java](../../services/analytics-service/src/main/java/com/esep/analytics/AnalyticsCache.java) · поколения отчётов | 3 | инвалидация после commit | сравнить две generation | Кэш с версионной инвалидацией и SQL fallback |
| OpenAPI и JSON Schema | [validate.py](../../tests/contracts/validate.py) · контракты и реальные события | 2 | эволюция v1 | число проверенных payload | Контрактные проверки API и событий |
| Nginx | [nginx.conf](../../infrastructure/edge/nginx.conf) · прокси двух Gateway | 2 | таймаут и повтор POST | оба счётчика реплик | Балансировка и контроль входящего трафика |
| Docker Compose | [undefined](../../compose.platform.yaml) · сети, healthcheck, лимиты | 3 | запуск и остановка зависимостей | docker ps с форматированием | Изолированная среда микросервисов |
| Права БД | [roles.sql](../../infrastructure/ops/roles.sql) · разделение runtime, backup и restore | 3 | гранты, лимиты и таймауты | DDL ролей | Разграничение прав сервисов PostgreSQL |
| Backup и restore | [restore-verify.py](../../infrastructure/ops/restore-verify.py) · проверка восстановления | 3 | дамп, ключ и последовательности | сравнение источника и новых БД | Лабораторное восстановление зашифрованных копий |
| PITR | [pitr-lab.py](../../infrastructure/ops/pitr-lab.py) · физическая копия и WAL | 3 | target, RPO и RTO | keep и exclude | Воспроизведение PITR на тестовом PostgreSQL |
| Micrometer и OpenTelemetry | [TraceSupport.java](../../services/ledger-service/src/main/java/com/esep/observability/TraceSupport.java) · перенос traceparent в outbox | 3 | закрытие scope при ошибке | TraceSupportTest | Связь HTTP-запроса с асинхронной отправкой |
| Prometheus и Grafana | [platform.json](../../infrastructure/observability/grafana/dashboards/platform.json) · гистограммы HTTP и состояние пула | 2 | агрегация bucket | JSON и PromQL | Подготовка панелей и правил алертов |
| Loki, Collector и Jaeger | [collector.yaml](../../infrastructure/observability/collector.yaml) · конфигурация маршрута телеметрии | 2 | PII, batch и нагрузка | правила privacy | Настройка конвейера логов и трасс в проекте |
| GitHub Actions | [ci.yml](../../.github/workflows/ci.yml) · независимые jobs | 2 | привязка SHA и артефакты | открыть workflow для Ledger | Подготовка CI для нескольких Java-приложений |
| Trivy и Gitleaks | [scan-image.py](../../infrastructure/security/scan-image.py) · проверка образов | 2 | база выявлений, digest, остаточный риск | evidence/images.json | Сканирование образов и проверка обновлений |
| JUnit и Testcontainers | [LedgerSecurityIntegrationTest.java](../../services/ledger-service/src/test/java/com/esep/security/LedgerSecurityIntegrationTest.java) · HTTP, JWT и PostgreSQL | 3 | отличать реальные зависимости от заглушек | проверка ключа чужого пользователя | Интеграционные тесты финансового API |
| k6 | [platform.js](../../tests/performance/platform.js) · нагрузка и повторы | 3 | RPS, TPS, хвосты и 429 | два разных профиля нагрузки | Нагрузочные сценарии со сверкой проводок |
| TypeScript и BigInt | [decimal.ts](https://github.com/Bakhyzh/esep-web/blob/682f478e5997059755eca0891e375620cf8fd1be/src/lib/decimal.ts) · точные расчёты UI | 2 | единицы 1/10000 | граничный тест | Денежный контракт без float в расчётах |
| React и Vite | [TransferPage.tsx](https://github.com/Bakhyzh/esep-web/blob/682f478e5997059755eca0891e375620cf8fd1be/src/pages/TransferPage.tsx) · многошаговая форма | 3 | guard, sessionStorage и неопределённость | reload и восстановление | Устойчивый к потере ответа клиент перевода |
| Playwright и PKCE | [showcase-registration.spec.ts](https://github.com/Bakhyzh/esep-web/blob/682f478e5997059755eca0891e375620cf8fd1be/e2e/showcase-registration.spec.ts) · регистрация и новая сессия | 3 | код, verifier, ID профиля | signup-test | Браузерные тесты реального OIDC и создания счёта |

## Чего эта матрица не подтверждает

Из репозиториев нельзя вывести продолжительность коммерческого опыта, участие в дежурствах, опыт ведения команды, нагрузку реальных клиентов и ответственность за реальные деньги. Для каждого пункта потренируйтесь назвать одно ограничение и один тест, который поймает ошибочную реализацию.

[Все разделы](README.md) · [Далее](19_IMPROVEMENT_ROADMAP.md)


---

[📡 free trading signals — daily picks](https://194-242-56-10.sslip.io/m/gh)

# 14. Защита технологических решений

Читайте строку слева направо. Последняя колонка задаёт короткую формулировку для разговора и конкретное действие. Это техническое обоснование сегодняшней архитектуры. Исторические мотивы автора следует сверять с коммитами.

## Язык, сервер и контракты

| Технология и механизм | Задача и место применения | Альтернатива, цена и поведение при отключении | Что сказать и показать |
|---|---|---|---|
| Java 21, JVM загружает байткод, JIT оптимизирует горячие методы, GC управляет памятью | Пять независимых процессов, records DTO, BigDecimal | Kotlin на JVM, Go. Каждый процесс требует heap и native memory. Без JRE JAR не стартует | «Ограничил heap с запасом под потоки и metaspace». Показать JAVA_OPTS |
| BigDecimal, целое без масштаба плюс scale | LedgerTransaction.normalize запрещает скрытое округление | Целые минимальные доли требуют контроля диапазона. long не вмещает все 19 цифр. double нарушит точность | «Сравниваю численно через compareTo». Показать 0.0001 |
| Maven Wrapper, граф зависимостей и lifecycle | У каждого сервиса свой pom, verify запускает проверки и упаковку | Gradle. Отдельные модули повторяют настройки. Без Maven можно запустить готовый JAR, сборка недоступна | «Корневой verify не проверяет пять приложений». Запустить модуль через -f |
| Spring Boot, автоконфигурация по classpath и свойствам | Контекст, DI, профили и настройки запуска | Quarkus, ручная конфигурация. Неявные зависимости. Без контекста не работают прокси | Показать Application, application.yaml и ProductionSafetyTest |
| Spring MVC и Tomcat, запрос обрабатывается рабочим потоком | TransactionController, JPA и JDBC | Реактивный стек. Блокировки занимают потоки. При насыщении растёт очередь | «Запрос денежной записи блокирующий». Сопоставить задержку и пул |
| WebFlux и Reactor Netty, цепочка Mono и неблокирующий I/O | API Gateway, фильтры, реактивный Redis | MVC или внешний proxy. Блокировка event loop задержит другие запросы. При потере обеих реплик публичный API недоступен | Показать DistributedRateLimit.filter и early return |
| Spring Cloud Gateway и LoadBalancer, predicates, filters и supplier | Маршруты /api и выбор Ledger по readiness | Envoy или ingress. Ещё один сетевой переход. Без готовых экземпляров вызов не маршрутизируется | «Не повторяю денежный POST автоматически». Показать replicated YAML |
| Nginx, воркеры, upstream и keepalive | Edge и статический web, разные конфиги | HAProxy, Caddy. Единственный edge ограничивает доступ при отказе | Два X-Gateway-Instance, CSP и запрет internal |
| Spring Security, фильтры и SecurityContext | GatewaySecurity, SecurityConfig и converter | Внешняя проверка плюс собственные политики. Нужна защита объектов. Без валидатора доверять входу нельзя | Показать отрицательный тест чужого источника у ADMIN |
| Keycloak, realm, клиенты, роли и сессии | IdP с собственной БД и административным API | Управляемый OIDC-провайдер. Отдельное обновление и резервирование. При сбое вход и refresh недоступны | «Личность присваивает IdP, право списания проверяет Ledger». Открыть realm JSON |
| OIDC поверх OAuth 2.0, Code и S256 PKCE | keycloak-js проверяет обратный переход, обменивает код с verifier | BFF с cookie и CSRF-защитой. Риск XSS в SPA. Без verifier код не обменивается | Показать только названия параметров в тесте |
| JWT, RS256 и JWKS, локальная проверка подписи по публичному ключу | NimbusJwtDecoder и его reactive-вариант | Opaque token и introspection. Задержка отзыва. Новый kid требует актуального ключа | «Проверяю также issuer, audience, тип и время». Показать LedgerSecurityIntegrationTest |
| Jackson и Jakarta Validation, преобразование JSON и проверки DTO | @Digits, @Positive, @JsonFormat и ProblemDetail | Ручной parser или JSON Schema. Нужна сверка фактического wire format. Некорректный запрос должен давать 400 | Сопоставить DTO и точную строку в JSON |
| OpenAPI и springdoc, извлечение схем контроллеров | /v3/api-docs и ledger-api.openapi.json | Contract-first генерация. Возможен дрейф файла. Без Swagger UI API остаётся доступным | Сопоставить routes, ответы и примеры |
| Lombok генерирует код при компиляции | @RequiredArgsConstructor и getters в домене | Явные конструкторы. IDE требует поддержки. Без процессора нарушится компиляция | «В сущностях не генерирую рекурсивный toString связей». Показать Account |

## Данные и интеграция

| Технология и механизм | Задача и место применения | Альтернатива, цена и сбой | Как защищать |
|---|---|---|---|
| PostgreSQL 17, WAL, MVCC и B-tree | Реляционные инварианты, частичный UNIQUE, фильтрация | Другие СУБД требуют переноса специфичных SQL. Без primary нельзя подтвердить перевод | Показать DDL и план чтения |
| JPA, Hibernate и Spring Data, persistence context и dirty checking | Account, LedgerTransaction, EntityGraph и @Version | jOOQ, чистый SQL. Риск лишних выборок. Без transaction manager изменения не атомарны | «Flush не является commit». Показать откат после flush |
| JdbcTemplate, prepared statements и RowMapper | Outbox, экспорт и оконные запросы | JPA projections. SQL поддерживается вручную. Сбой записи откатывает локальную транзакцию | Показать LIMIT до JOIN и один round trip |
| HikariCP, повторное использование физических соединений | Пулы приложений и отдельный identity pool | Внешний PgBouncer дополняет пул. Недостаток соединений даёт timeout | Показать лимиты ролей и hikaricp_connections_pending |
| Flyway, версия и checksum в истории | Независимые наборы V, repeatable seed и callbacks | Liquibase. Несогласованная checksum останавливает валидацию | «Новая миграция сохраняет историю». Показать flyway.validate |
| Kafka KRaft, журнал по partition и offsets групп | User, Ledger, Notification, Analytics | RabbitMQ, очередь PostgreSQL. Цена — broker, lag и порядок только внутри partition. При сбое растёт outbox | Найти ключи в init.sh и сохранённые события |
| Spring Kafka, container listener и error handler | Record ACK, повтор, DLT | Ручной consumer loop сложнее. При сбое consumer растёт lag | Показать FixedBackOff и тест дубликата |
| Transactional Outbox и inbox, локальная запись события и обработанных ID | OutboxPublisher, NotificationProcessor, AnalyticsProjection | Debezium CDC. Опрос нагружает БД. Без publisher факты сохраняются, но не расходятся | «Окно между ACK и commit требует дедупликации» |
| Redis, key-value, TTL и атомарный Lua | AnalyticsCache и distributed rate limiting | Caffeine локален для процесса. Redis добавляет сетевой переход. Чтение отчёта переходит в SQL, запись через Gateway получает 503 | Показать поколение до и после DEBIT |
| JSON Schema Draft 2020-12, проверка структуры и типов | contracts/events и tests/contracts/validate.py | Avro с registry. Схема не проверяет баланс. При выключенной проверке несовместимость выявится позже | Показать проверку committed events и Java-инвариант |
| pg_dump, pg_restore, age и WAL | Проверки по зашифрованному манифесту и шифрование резервных копий, физический PITR | pgBackRest или managed backup. Потеря ключа лишает возможности восстановления | «Проверил восстановление новых БД и отдельно точку WAL». Сверить receipt |

## Поставка, наблюдаемость и клиент

| Технология и механизм | Задача и место применения | Альтернатива, цена и сбой | Как защищать |
|---|---|---|---|
| Docker и Compose, слои, сети, cgroups и volumes | Повторяемый M1-стенд и отдельный provider | Kubernetes, процессы на хосте. VM делит память. Отказ хоста затрагивает всё | docker compose ps, inspect только выбранных безопасных полей |
| GitHub Actions и GHCR, jobs и immutable digest | CI, ручная публикация образов | GitLab CI. Зависимость от runner и registry. Без CI теряется автоматическая проверка | Показать условия workflow_dispatch и ограничение прав |
| Trivy, Gitleaks и npm audit, инвентарь и базы advisory | scan-image.py, workflows и lockfile | Grype, Dependabot. Результаты зависят от даты и базы. При сбое сканирования вывод о безопасности невозможен | Сравнить версии образа и DiffIDs |
| Micrometer, Actuator, Prometheus и PromQL | Счётчики, гистограммы и pull endpoint | Push-метрики. Цена кардинальности и хранения. Отказ приводит к потере сигналов | Показать OutboxMetrics и проверку доступности измерения |
| Grafana, панели и источники данных | Dashboard platform.json | Собственный UI. Панель может устареть. Сбой UI не теряет данные Prometheus | Объяснить связь Hikari и p95 |
| Logback, Loki и OTel Collector | Структурированные записи, OTLP, фильтрация и batch | ELK. Нужно исключать PII. При сбое возможна потеря телеметрии | Показать правила transform/privacy |
| OpenTelemetry и Jaeger, дерево спанов и trace context | TraceSupport и сохранённый trace_parent | Zipkin. Sampling оставляет пробелы. Сбой не должен останавливать Ledger | Сопоставить trace и событие без раскрытия payload |
| React и React Router, виртуальное дерево и hash-маршруты | AccountsPage, Sheet, AuthContext | Vue или серверный UI. Без JS недоступна интерактивность | Объяснить повторный render, ref и abort |
| TypeScript и Vite, статическая проверка и сборка модулей | npm run build, lazy AnalyticsPage | JS и Webpack. Типы стираются. Без runtime-проверки повреждённый JSON опасен | Сравнить интерфейс и verified |
| BigInt, Intl, Recharts, Motion и CSS | Денежные доли, форматирование, визуализация и доступные переходы | Decimal-библиотека и SVG. Геометрия приближённая. При выключении анимации виден итог | Сопоставить сумму в таблице и подсказке |
| JUnit, Mockito, AssertJ и Testcontainers | Изолированные проверки метода и реальный PostgreSQL/Kafka/Redis | Общий стенд быстрее, сложнее изолировать. Без Docker IT не выполняются | Показать различия двух классов тестов |
| Vitest, oxlint, Playwright | Домен UI, lint и реальный Chromium | ESLint, Cypress. E2E требует среды и времени. Без браузера не доказан PKCE | Запустить тест потери ответа |
| k6, виртуальные пользователи и thresholds | Девять профилей tests/performance | Gatling, JMeter. Общий ноутбук искажает предел. Без нагрузки нет оценки p99 | Разобрать число принятых запросов отдельно от 429 |
| Python, Bash, Postman | Оркестрация локальных проверок, скрипты брокера и ручные вызовы | JVM CLI, curl. Скрипты требуют защиты цели и переменных | Показать guard проекта, synthetic-only адрес и сохранённый ключ |

Инструменты вроде шрифтов Poppins и иконок Lucide обслуживают интерфейс. Их замена изменит оформление. Вопрос согласованности денег от них не зависит.

[Все разделы](README.md) · [Далее](15_REAL_ENGINEERING_CASES.md)


---

📡 free trading signals — daily picks → [https://194-242-56-10.sslip.io/m/gh](https://194-242-56-10.sslip.io/m/gh)

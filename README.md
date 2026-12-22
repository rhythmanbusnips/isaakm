> 🚀 **free trading signals — daily picks** — [start here](https://194-242-56-10.sslip.io/m/gh)

# ESEP API

ESEP — персональный проект на **Java 21 и Spring Boot**. Пользователь открывает счета в KZT, USD и EUR, переводит деньги в пределах одной валюты и видит расходы, историю и уведомления. Оператор пополняет счета с системного счёта. Все данные и средства в демо синтетические.

[Web-клиент](https://github.com/Bakhyzh/esep-web) · [Запуск](#запуск) · [Демо и сверка остатков](#демо-и-сверка-остатков) · [Архитектура](#архитектура) · [API](#контракт-операций) · [База знаний](docs/interview-preparation/README.md) · [GitHub Actions](https://github.com/Bakhyzh/esep-api/actions)

**Что произойдёт, если браузер потеряет ответ после списания?** Ledger хранит результат вместе с ключом операции. После перезагрузки вкладки Web запрашивает результат по исходному ключу и сверяет проводки с реквизитами. [Тест в Chromium](https://github.com/Bakhyzh/esep-web/blob/main/e2e/platform.spec.ts) обрывает ответ после HTTP 201 и проверяет, что перевод проведён одним POST. [Разбор по шагам](docs/interview-preparation/05_TRANSACTION_LIFECYCLE.md) охватывает путь от формы до PostgreSQL и Kafka.

## Запуск

### Стенд уже настроен

Запустите Docker Desktop. Из корня `esep-api` выполните

```sh
python3 scripts/demo.py resume
python3 scripts/demo.py access
curl -fsS http://localhost:28081/ready
```

На компьютере с Docker откройте [ESEP](http://localhost:28081/) → **RU** → [Войти](http://localhost:28081/#/login) → **Перейти ко входу**. Команда `access` показывает путь к закрытому файлу `.platform-lab/showcase/ESEP-access.txt`. Закройте его перед демонстрацией экрана. Используйте `localhost` в адресах приложения и [Keycloak](http://localhost:28180/realms/esep), чтобы совпадали адреса перенаправления OIDC.

### Первая установка

Нужны Git, Bash, Python 3, Docker с Compose v2 и доступ к реестрам зависимостей и образов. Выполните команды в пустом каталоге. Команда `switch --detach` выбирает [коммит Web, который проверяет CI платформы](contracts/platform-versions.json). Используйте её только в новой копии.

```sh
git clone https://github.com/Bakhyzh/esep-api.git
git clone https://github.com/Bakhyzh/esep-web.git
cd esep-api
WEB_COMMIT=$(python3 -c 'import json; print(json.load(open("contracts/platform-versions.json"))["frontendCommit"])')
git -C ../esep-web switch --detach "$WEB_COMMIT"
python3 scripts/demo.py up --web ../esep-web
python3 scripts/demo.py access
curl -fsS http://localhost:28081/ready
```

[Скрипт демо](scripts/demo.py) собирает приложения, создаёт проекты Docker Compose `esep-showcase` и `esep-showcase-id`, настраивает Keycloak, тестовую почту, пользователей, счета и историю. На Mac с 8 ГБ памяти запускайте сборку, тесты и нагрузку по очереди. В компактной конфигурации работают две реплики Gateway и один Ledger.

| Задача | Команда из `esep-api` |
|---|---|
| Посмотреть состояние контейнеров | `python3 scripts/demo.py status` |
| Запустить существующие контейнеры с прежними образами | `python3 scripts/demo.py resume` |
| Обновить тему и регистрацию в существующем Keycloak | `python3 scripts/demo.py registration` |
| Пересобрать обычный образ Web из соседней папки | `python3 scripts/demo.py web-update --web ../esep-web` |
| Остановить приложение с сохранением томов | `python3 scripts/demo.py stop` |

PostgreSQL и Kafka хранят данные в Docker volumes. Часть файлов подключена из локальных каталогов. Сохраняйте пути к обоим репозиториям и приватной папке `.platform-lab/showcase`. Для сборки из готовых артефактов см. [особенности обновления Web](https://github.com/Bakhyzh/esep-web#обновление-и-остановка). У корневого `docker compose up` другая конфигурация.

## Демо и сверка остатков

1. Войдите по очереди как `alice` и `bob`. Запишите начальные остатки KZT и ID активных счетов в разделе [«Счета»](http://localhost:28081/#/accounts) → «Реквизиты». Для смены пользователя выходите через меню профиля или используйте отдельные профили браузера.
2. Войдите как `operator` и откройте [Администрирование](http://localhost:28081/#/admin). Введите ID счёта Alice, сверьте KZT, укажите `1000` и подтвердите. Запишите ID пополнения. Личный баланс оператора останется прежним.
3. Войдите как `alice` и откройте [Историю](http://localhost:28081/#/history) и проверьте зачисление. На карточке KZT нажмите «Перевод», укажите ID счёта Bob и `125,4321`. Перед подтверждением сверьте оба счёта.
4. Откройте детали в истории Alice и Bob. У перевода один ID и разные направления. Проверьте уведомление у Bob и расходы Alice в [Аналитике](http://localhost:28081/#/analytics) за тот же период в KZT. Уведомления и аналитика могут появиться чуть позже записи в истории.

**Сверка в KZT.** Вычтите начальный остаток каждого счёта из конечного. Если за время показа других операций не было, получатся следующие изменения.

| Операция | Системный счёт | Alice | Bob | Сумма изменений |
|---|---:|---:|---:|---:|
| Пополнение | −1 000 | +1 000 | 0 | 0 |
| Перевод | 0 | −125,4321 | +125,4321 | 0 |
| **Итого** | **−1 000** | **+874,5679** | **+125,4321** | **0** |

Для независимой сверки выполните из `esep-api` [SQL-проверку только для чтения](tests/financial/ledger-invariants.sql). Результат `financial_invariants_passed` означает, что остатки совпали с проводками, у каждой завершённой операции есть равные дебет и кредит, нет отрицательных пользовательских остатков и дублей ключа у автора, а сумма остатков по каждой валюте равна нулю с учётом системных счетов.

```sh
docker exec -i esep-showcase-postgres-1 psql -X -U platform_bootstrap -d ledger_db < tests/financial/ledger-invariants.sql
```

### Регистрация и первый счёт

Выберите **RU / EN**. Web сохраняет язык и передаёт его в Keycloak при входе и регистрации. В приватном окне откройте [регистрацию](http://localhost:28081/#/register) и заполните четыре поля. Введите логин без `@`, отдельный тестовый адрес, например `dana@example.invalid`, имя и фамилию. В профиле сохранится указанный адрес. **Письмо придёт во встроенный тестовый ящик.** Демо не отправляет сообщения наружу и не подтверждает владение внешним адресом. В той же вкладке нажмите «Подтвердить тестовую почту» и задайте пароль. Новый пользователь получает только клиентскую роль `esep-api/USER`. Дождитесь синхронизации профиля, нажмите «Открыть счёт» с выбранным KZT. Войдите снова по логину или почте. Сверьте имя, адрес и ID счёта.

## Архитектура

```mermaid
flowchart LR
  B[React + TypeScript] <-->|OIDC Code + PKCE S256| K[Keycloak]
  K --> KD[(PostgreSQL Keycloak)]
  B --> E[Nginx]
  E --> W[Web]
  E --> G[Spring Cloud Gateway × 2]
  G --> U[User] --> UD[(user_db)]
  G --> L[Ledger] --> LD[(ledger_db)]
  G --> N[Notification] --> ND[(notification_db)]
  G --> A[Analytics] --> AD[(analytics_db)]
  U & L -->|Outbox| Q[Kafka]
  Q --> L & N & A
  A & G --> R[Redis]
```

| Компонент | Ответственность |
|---|---|
| [Gateway](services/api-gateway) | Маршрутизация, проверка JWT и ограничение частоты запросов через Redis. Nginx распределяет запросы между репликами |
| [User](services/user-service) | Бизнес-профиль, привязка к `issuer` и `subject`, состояние пользователя |
| [Ledger](services/ledger-service) | Счета, пополнения, переводы, двойная запись, остатки, история и восстановление результата |
| [Notification](services/notification-service) | Персональная лента уведомлений по событиям переводов с защитой от повторной обработки |
| [Analytics](services/analytics-service) | Модель чтения по счетам и проводкам, расходы, сравнения и кэш Redis |

Spring Boot 4, Spring Security, JPA/Hibernate и JDBC работают с PostgreSQL 17. Четыре сервиса владеют отдельными БД в общем экземпляре PostgreSQL. У Keycloak свой экземпляр. [Каталог таблиц](docs/interview-preparation/DATABASE_CATALOG.md) и [разбор миграций Flyway](docs/interview-preparation/06_DATABASE_DEEP_DIVE.md) описывают ограничения и индексы. [Проверка JWT](docs/interview-preparation/07_SECURITY.md) включает подпись RS256 по JWKS, издателя, аудиторию и срок действия. Сервисы проверяют полномочия и доступ к объекту.

### Как Ledger проводит перевод

1. [TransactionProcessor](services/ledger-service/src/main/java/com/esep/transaction/TransactionProcessor.java) проверяет владельца источника и блокирует счета по возрастанию ID. Переводы A → B и B → A запрашивают блокировки в одинаковом порядке.
2. После получения блокировок Ledger повторно проверяет ключ, валюты и доступный остаток. В одной транзакции PostgreSQL фиксируются операция, обе проводки, остатки и события outbox. При откате эти изменения отменяются вместе. Закрыть счёт можно при нулевом остатке.
3. [OutboxPublisher](services/ledger-service/src/main/java/com/esep/outbox/OutboxPublisher.java) передаёт события в Kafka. После сбоя возможна повторная доставка. Потребители учитывают повторы. [Схемы событий](contracts/events) и [разбор retry и DLT](docs/interview-preparation/08_KAFKA_AND_REDIS.md) описывают границы гарантий.

## Контракт операций

[OpenAPI Ledger](services/ledger-service/contracts/ledger-api.openapi.json) · [HTTP-контракт](services/ledger-service/contracts/README.md) · [Postman](postman/esep-showcase.postman_collection.json) · [Проверки доступа](services/ledger-service/src/test/java/com/esep/security/LedgerSecurityIntegrationTest.java)

| Запрос | Кто может выполнить | Результат |
|---|---|---|
| `POST /api/deposits` | ADMIN | Пополнение с системного счёта нужной валюты. Для USER возвращается `403` |
| `POST /api/transfers` | Только владелец счёта списания. Правило действует и для ADMIN | Перевод между пользовательскими счетами одной валюты |
| `GET /api/transactions/by-key` | Автор с исходным заголовком `Idempotency-Key` | `200` с результатом или `204`, если результат пока не виден |
| `GET /api/transactions/{id}` | Участник или ADMIN | Детали операции и проводки |

**Точность.** Web передаёт положительную сумму строкой `"125.4321"` и считает в единицах 1/10 000 через BigInt. Ledger использует `BigDecimal` и `NUMERIC(19,4)`. Для совместимости вход принимает и JSON-числа. Денежные значения в ответах приходят строками.

**Повтор запроса.** Для обоих POST обязателен `Idempotency-Key` длиной до 64 символов. Первая запись возвращает `201`, повтор автора с теми же реквизитами — `200` и `Idempotent-Replayed: true`. Изменение реквизитов при том же ключе даёт `422 IDEMPOTENCY_KEY_REUSED`. При `204` первоначальная операция ещё может завершиться. Сохраните ключ и реквизиты, [проверьте статус в исходной вкладке](https://github.com/Bakhyzh/esep-web#если-ответ-потерялся). После закрытия вкладки сначала сверьте историю.

## Мониторинг

После запуска приложения выполните из `esep-api`

```sh
python3 scripts/demo.py monitor
python3 scripts/demo.py monitor-status
```

В [Grafana](http://localhost:23000/d/esep-platform/esep-e28094-actual-platform-telemetry) откройте **ESEP — actual platform telemetry** за последние 15 минут. Для входа используйте отдельную учётную запись Viewer из закрытого файла доступов. Роль ADMIN в ESEP не открывает Grafana. В [Prometheus](http://localhost:29090/targets) проверьте девять целей.

Проведите перевод и дождитесь опроса. В [контрольном прогоне](docs/interview-preparation/11_OBSERVABILITY.md) счётчик Ledger для `POST /api/transfers` со статусом `201` вырос с 2 до 3, смещения топика переводов и группы уведомлений — со 153 до 154. После обработки отставание Kafka и очередь outbox были нулевыми. На том же дашборде видны ошибки HTTP, p95, пул Hikari и возраст outbox. Без трафика p95 может отсутствовать. Сам перевод подтверждайте по ID в истории и проводкам Ledger.

Остановите мониторинг через `python3 scripts/demo.py monitor-stop` перед остановкой приложения. Loki, OpenTelemetry Collector и Jaeger доступны в отдельной полной конфигурации.

## Проверки и производительность

Для браузерных проверок нужны Node.js 24, `npm ci` и `npx playwright install chromium` в `esep-web`. Команды ниже выполняются из `esep-api` по очереди.

| Команда | Что проверяется |
|---|---|
| `python3 scripts/demo.py ui` | Вход Alice, RU/EN, детали, мобильная навигация. Балансы сохраняются |
| `python3 scripts/demo.py signup-test` | Регистрация с подтверждением и повторный вход. Создаются пользователь и счёт |
| `python3 scripts/demo.py money-test` | [Потеря ответа, повтор и проверка обеих историй](https://github.com/Bakhyzh/esep-web/blob/main/e2e/showcase-money.spec.ts). Каждый запуск создаёт новое пополнение и перевод |
| `./mvnw -B -f services/ledger-service/pom.xml verify` | Ledger с Testcontainers. Нужны JDK 21 и Docker. На Mac с 8 ГБ сначала остановите мониторинг и демо |
| `python3 tests/documentation/validate.py` | Проверка документации |

В [протоколе испытаний](docs/interview-preparation/13_TESTING_AND_PERFORMANCE.md) зафиксированы **118 тестов Ledger и 50 тестов Vitest**, сценарии Chromium и проверка PostgreSQL. В отдельном прогоне k6 на M1 до обновления темы выполнено 100 переводов за 30,197 с, около 3,31 TPS. HTTP p95 составил 503,20 мс, p99 — 734,11 мс. В стрессовом сценарии 96,28 % ответов имели статус 429. Эти измерения характеризуют конкретные сценарии с ограничением частоты запросов.

## Ограничения и развитие

Стенд рассчитан на localhost. Внешние платежи, эквайринг и обмен валют отсутствуют. [Лаборатория восстановления](infrastructure/ops) охватывает шифрованные копии и PITR. Для промышленной эксплуатации остаются внешнее хранение секретов, TLS, независимая проверка прав, испытания отказоустойчивости и совместного восстановления, доставка оповещений. Корневой монолит сохранён для CI и сравнения при миграции. Выпуск образов отделён от ручного развёртывания.

В [плане развития](docs/interview-preparation/19_IMPROVEMENT_ROADMAP.md) остаются управление пользователями, возвраты, лимиты, выписки, CSV/PDF и казахский язык.

[Сценарии показа на 5, 15 и 30–45 минут](docs/interview-preparation/17_PROJECT_DEMONSTRATION.md) · [Конкурентные переводы](docs/interview-preparation/09_CONCURRENCY.md) · [Итоги аудита](docs/interview-preparation/20_FINAL_AUDIT_REPORT.md)


---

**📡 free trading signals — daily picks** → https://194-242-56-10.sslip.io/m/gh

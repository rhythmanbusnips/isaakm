# Состав изменений

Базовые точки сравнения — API 9975148 и Web a70afab. Для проверки Web зафиксирован [e12dbde](https://github.com/Bakhyzh/esep-web/commit/e12dbdeecd7a0326c0db577f2e463b5b9ed1679f). Обозначения Git — A добавление, M изменение, D удаление. Приватные файлы окружения и результаты работы контейнеров в список не входят.

## Что сохранено и зачем

- Микросервисы, Web, Keycloak и изолированный сценарий показа составляют актуальную версию. Запуск описан в [README](../../README.md). Согласованность версий проверяет [CI](../../.github/workflows/ci.yml).
- Корневые pom.xml, src, Dockerfile и docker-compose.yml нужны для регрессии, исторической схемы и существующего выпуска через [deploy.yml](../../.github/workflows/deploy.yml). Старый Web smoke проверяет именно этот контракт. Перед архивированием нужно заменить сборку и согласовать миграцию клиентов и данных.
- Опубликованные миграции сохранены. Повторяющиеся классы разных автономных приложений остаются в своих сборках. Объединять их в общий рантайм без решения о совместимости версий рискованно.
- Патч старой локальной ветки настройки Keycloak уже представлен коммитом 3455c69. Первоначальная лаборатория БД и семь черновиков архитектуры сохранены отдельно в приватном архиве. Они описывают предыдущий этап выделения сервисов. Перезапись действующих документов и схем потеряла бы часть подтверждённой реализации.
- Статусы фаз и измерения предыдущих прогонов нужны для сравнения и разбора ошибок. Сохранены JSON, диагностические логи и исторические отчёты. Убраны 12 логов с одной повторяющейся строкой успеха и 12 генерируемых снимков старого клиента. Проверены ссылки из CI, кода и скриптов. Новые временные снимки пишутся в test-results.
- Из Ledger убрано локальное событие без слушателей. Внешняя публикация outbox и контракты v1 продолжают работать.

## API · 121 файл

```text
M	.github/workflows/ci.yml
M	.gitignore
M	README.md
A	WORK_PROGRESS.md
M	compose.platform.yaml
M	compose.production.yaml
M	contracts/platform-versions.json
M	docs/architecture/CURRENT_STATE.md
M	docs/architecture/MASTER_EXECUTION_STATUS.md
M	docs/architecture/PHASE_D_GATEWAY_REPORT.md
M	docs/architecture/PHASE_E_EDGE_SCALING_REPORT.md
A	docs/interview-preparation/01_PROJECT_OVERVIEW.md
A	docs/interview-preparation/02_SYSTEM_ARCHITECTURE.md
A	docs/interview-preparation/03_MICROSERVICES_DEEP_DIVE.md
A	docs/interview-preparation/04_BUSINESS_LOGIC.md
A	docs/interview-preparation/05_TRANSACTION_LIFECYCLE.md
A	docs/interview-preparation/06_DATABASE_DEEP_DIVE.md
A	docs/interview-preparation/07_SECURITY.md
A	docs/interview-preparation/08_KAFKA_AND_REDIS.md
A	docs/interview-preparation/09_CONCURRENCY.md
A	docs/interview-preparation/10_DEVOPS.md
A	docs/interview-preparation/11_OBSERVABILITY.md
A	docs/interview-preparation/12_FRONTEND.md
A	docs/interview-preparation/13_TESTING_AND_PERFORMANCE.md
A	docs/interview-preparation/14_TECHNOLOGY_DECISIONS.md
A	docs/interview-preparation/15_REAL_ENGINEERING_CASES.md
A	docs/interview-preparation/16_INTERVIEW_QUESTIONS.md
A	docs/interview-preparation/17_PROJECT_DEMONSTRATION.md
A	docs/interview-preparation/18_SKILLS_MATRIX.md
A	docs/interview-preparation/19_IMPROVEMENT_ROADMAP.md
A	docs/interview-preparation/20_FINAL_AUDIT_REPORT.md
A	docs/interview-preparation/DATABASE_CATALOG.md
A	docs/interview-preparation/README.md
A	docs/interview-preparation/evidence/images.json
A	docs/interview-preparation/evidence/java.json
A	docs/interview-preparation/evidence/k6.json
A	docs/interview-preparation/evidence/keycloak-login.png
A	docs/interview-preparation/evidence/keycloak-register.png
A	docs/interview-preparation/evidence/plans.sql
A	docs/interview-preparation/evidence/plans.txt
M	infrastructure/keycloak/compose.yaml
M	infrastructure/platform/.env.example
M	infrastructure/platform/compose.identity-security.yaml
M	infrastructure/platform/configure-edge-client.py
A	infrastructure/platform/edge/Dockerfile
M	infrastructure/platform/identity-upgrade.py
M	infrastructure/platform/kafka/Dockerfile
M	infrastructure/platform/postgres/Dockerfile
A	infrastructure/platform/redis/Dockerfile
M	infrastructure/production/validate.py
A	infrastructure/showcase/README.md
A	infrastructure/showcase/mail/Dockerfile
A	infrastructure/showcase/mail/inbox.py
A	infrastructure/showcase/mail/requirements.txt
A	infrastructure/showcase/theme/esep/login/messages/messages_en.properties
A	infrastructure/showcase/theme/esep/login/register.ftl
A	infrastructure/showcase/theme/esep/login/resources/css/esep.css
A	infrastructure/showcase/theme/esep/login/resources/fonts/OFL.txt
A	infrastructure/showcase/theme/esep/login/resources/fonts/poppins-latin-400-normal.woff2
A	infrastructure/showcase/theme/esep/login/resources/fonts/poppins-latin-600-normal.woff2
A	infrastructure/showcase/theme/esep/login/resources/fonts/poppins-latin-800-normal.woff2
A	infrastructure/showcase/theme/esep/login/resources/img/esep.svg
A	infrastructure/showcase/theme/esep/login/resources/img/wallet.svg
A	infrastructure/showcase/theme/esep/login/resources/js/demo.js
A	infrastructure/showcase/theme/esep/login/theme.properties
A	infrastructure/showcase/verification.conf
A	postman/esep-showcase.postman_collection.json
A	scripts/demo.py
M	scripts/platform.py
M	services/analytics-service/README.md
M	services/analytics-service/pom.xml
M	services/analytics-service/src/main/java/com/esep/analytics/dto/MonthlyComparison.java
M	services/analytics-service/src/main/java/com/esep/analytics/dto/MovingAveragePoint.java
M	services/analytics-service/src/main/java/com/esep/analytics/dto/SpendingPoint.java
M	services/analytics-service/src/main/java/com/esep/analytics/dto/TopTransaction.java
M	services/analytics-service/src/test/java/com/esep/projection/AnalyticsIntegrationTest.java
M	services/api-gateway/README.md
M	services/api-gateway/pom.xml
M	services/ledger-service/contracts/README.md
M	services/ledger-service/contracts/ledger-api.openapi.json
M	services/ledger-service/pom.xml
M	services/ledger-service/src/main/java/com/esep/account/AccountService.java
M	services/ledger-service/src/main/java/com/esep/account/dto/AccountResponse.java
A	services/ledger-service/src/main/java/com/esep/common/exception/PostgresConstraint.java
M	services/ledger-service/src/main/java/com/esep/facts/LedgerExportController.java
M	services/ledger-service/src/main/java/com/esep/facts/LedgerFactWriter.java
M	services/ledger-service/src/main/java/com/esep/transaction/LedgerTransaction.java
M	services/ledger-service/src/main/java/com/esep/transaction/OperationHistoryService.java
M	services/ledger-service/src/main/java/com/esep/transaction/TransactionController.java
M	services/ledger-service/src/main/java/com/esep/transaction/TransactionProcessor.java
M	services/ledger-service/src/main/java/com/esep/transaction/TransactionService.java
D	services/ledger-service/src/main/java/com/esep/transaction/TransferCommittedEvent.java
M	services/ledger-service/src/main/java/com/esep/transaction/dto/DepositRequest.java
M	services/ledger-service/src/main/java/com/esep/transaction/dto/OperationResponse.java
M	services/ledger-service/src/main/java/com/esep/transaction/dto/TransactionResponse.java
M	services/ledger-service/src/main/java/com/esep/transaction/dto/TransferRequest.java
M	services/ledger-service/src/test/java/com/esep/account/AccountServiceTest.java
M	services/ledger-service/src/test/java/com/esep/observability/TraceSupportTest.java
M	services/ledger-service/src/test/java/com/esep/security/LedgerSecurityIntegrationTest.java
A	services/ledger-service/src/test/java/com/esep/support/DatabaseFailure.java
M	services/ledger-service/src/test/java/com/esep/transaction/LedgerDatabaseIntegrationTest.java
M	services/ledger-service/src/test/java/com/esep/transaction/TransactionProcessorTest.java
M	services/ledger-service/src/test/java/com/esep/transaction/TransactionServiceTest.java
M	services/notification-service/pom.xml
M	services/user-service/pom.xml
M	tests/documentation/validate.py
M	tests/e2e/identity-flow.py
D	tests/performance/results/20261107T075112Z-a995b4d7672d/baseline.log
D	tests/performance/results/20261107T075445Z-fddb4b1b87b4/baseline.log
D	tests/performance/results/20261107T075445Z-fddb4b1b87b4/normal.log
D	tests/performance/results/20261107T075445Z-fddb4b1b87b4/soak.log
D	tests/performance/results/20261107T075445Z-fddb4b1b87b4/spike.log
D	tests/performance/results/20261107T075445Z-fddb4b1b87b4/stress.log
D	tests/performance/results/20261107T075445Z-fddb4b1b87b4/transfers.log
D	tests/performance/results/20261107T081204Z-e934fce080d5/analytics.log
D	tests/performance/results/20261107T081204Z-e934fce080d5/balancing.log
D	tests/performance/results/20261107T081204Z-e934fce080d5/duplicates.log
D	tests/performance/results/20261107T081642Z-44ee6fffb4a6/balancing.log
D	tests/performance/results/20261107T082328Z-cb5e8acd0c73/baseline.log
M	tests/performance/run.py
A	docs/interview-preparation/CHANGED_FILES.md
```

## Web · 51 файлов

```text
M	.env.example
M	Dockerfile
M	OIDC_LOCAL.md
M	README.md
M	docs/architecture/PHASE_D_GATEWAY_INTEGRATION.md
M	docs/architecture/PHASE_E_EDGE_HOSTING.md
D	docs/screenshots/01-login-1280.png
D	docs/screenshots/01-login-390.png
D	docs/screenshots/02-accounts-1280.png
D	docs/screenshots/02-accounts-390.png
D	docs/screenshots/03-transfer-1280.png
D	docs/screenshots/03-transfer-390.png
D	docs/screenshots/04-transfer-success-1280.png
D	docs/screenshots/04-transfer-success-390.png
D	docs/screenshots/05-history-1280.png
D	docs/screenshots/05-history-390.png
D	docs/screenshots/06-analytics-1280.png
D	docs/screenshots/06-analytics-390.png
M	e2e/platform.spec.ts
A	e2e/showcase-registration.spec.ts
A	e2e/showcase.spec.ts
M	e2e/smoke.spec.ts
M	package-lock.json
M	package.json
M	src/api/client.test.ts
M	src/api/client.ts
M	src/api/esep.ts
M	src/api/types.ts
M	src/auth/OidcLoginPage.tsx
M	src/auth/oidc.ts
M	src/components/BankCard.tsx
M	src/components/ChartTooltip.tsx
M	src/index.css
M	src/lib/decimal.test.ts
M	src/lib/decimal.ts
M	src/lib/errors.ts
M	src/lib/format.ts
A	src/lib/pendingTransfer.test.ts
A	src/lib/pendingTransfer.ts
M	src/lib/useCountUp.ts
M	src/pages/AccountsPage.tsx
M	src/pages/AnalyticsPage.tsx
M	src/pages/HistoryPage.tsx
M	src/pages/IntroPage.tsx
M	src/pages/LoginPage.tsx
M	src/pages/TransferPage.tsx
M	src/pages/dashboard/BalanceHero.tsx
M	src/pages/dashboard/SpendingPanel.tsx
M	src/styles/card.css
M	src/styles/dashboard.css
M	src/styles/sheet.css
```

[К реестру замечаний](20_FINAL_AUDIT_REPORT.md) · [Все разделы](README.md)


---

📡 daily picks: [https://194-242-56-10.sslip.io/m/gh](https://194-242-56-10.sslip.io/m/gh)

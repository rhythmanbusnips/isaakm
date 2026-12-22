# 17. Показ ESEP своими словами

## Подготовка до созвона

Используйте только синтетическую витрину. Из каталога esep-api проверьте контейнеры, затем подготовьте приватное окно для регистрации и обычное для Alice. Не показывайте ввод пароля, файл доступов, консоль провайдера со списком клиентов, URL callback, заголовки и содержимое браузерного хранилища. При демонстрации делитесь вкладкой после входа.

```sh
python3 scripts/demo.py status
python3 scripts/demo.py resume
curl -fsS http://localhost:28081/ready
docker ps --filter name=esep-showcase --format '{{.Names}} {{.Status}}'
```

Готовность — UP, в текущей конфигурации 14 работающих контейнеров приложения. Команда `python3 scripts/demo.py monitor` добавляет ещё 5. Перед встречей проверьте `python3 scripts/demo.py monitor-status`. Отдельный kafka-init завершился с exit 0. Базы сохраняются. Если стенд уже запущен, resume можно опустить. Откройте [инструкцию регистрации](../../infrastructure/showcase/README.md), [главную](http://localhost:28081/), [схему](02_SYSTEM_ARCHITECTURE.md) и [результаты](13_TESTING_AND_PERFORMANCE.md). Проверьте номер KZT-получателя в отдельном окне Bob. В этом запуске у Alice KZT № 4 и USD № 5, у Bob KZT № 6. В новом окружении номера могут отличаться.

### Подготовленные вкладки для всех сценариев

| Вкладка | Что именно показать |
|---|---|
| Docker | В Desktop проекты esep-showcase и esep-showcase-id, состояние edge, двух Gateway, Ledger, Kafka, PostgreSQL, Keycloak и demo-mail. Не открывать Inspect с переменными окружения |
| PostgreSQL | Выполнить блоки A и B ниже в выделенной витрине. Все запросы читают только тестовые данные |
| Kafka | [Создание топиков](../../infrastructure/platform/kafka/init.sh), [производитель](../../services/ledger-service/src/main/java/com/esep/outbox/OutboxPublisher.java) и [получатель](../../services/notification-service/src/main/java/com/esep/notification/NotificationProcessor.java). Для показа реального эффекта связать event_id из блока B. Флаг published_at сам по себе не доказывает обработку получателем |
| Grafana | Открыть [ESEP — actual platform telemetry](http://localhost:23000/d/esep-platform/esep-e28094-actual-platform-telemetry) под Viewer. Сравнить HTTP, p95, Hikari, возраст outbox и lag. Для конкретного перевода сверить [счётчики и проводки](11_OBSERVABILITY.md) |
| GitHub Actions | [API](https://github.com/Bakhyzh/esep-api/actions) → CI → ledger, gateway, hardening. [Web](https://github.com/Bakhyzh/esep-web/actions) → опубликованный запуск. Сопоставить SHA. Локальные изменения показывайте через git и отчёты тестов. Не запускать Deploy или Release |

### Блок A. Выбрать операцию и показать две стороны

```sh
docker exec -i esep-showcase-postgres-1 psql -X -U platform_bootstrap -d ledger_db -v ON_ERROR_STOP=1 <<'SQL'
BEGIN READ ONLY;
SELECT id, currency, status, balance FROM accounts WHERE type='USER' ORDER BY id LIMIT 8;
SELECT t.id,t.type,t.status,e.account_id,e.direction,e.amount
FROM transactions t JOIN ledger_entries e ON e.transaction_id=t.id
WHERE t.id=(SELECT max(id) FROM transactions WHERE type='TRANSFER')
ORDER BY e.id;
SELECT currency,sum(balance) AS including_funding FROM accounts GROUP BY currency;
COMMIT;
SQL
docker exec -i esep-showcase-postgres-1 psql -X -U platform_bootstrap -d ledger_db < tests/financial/ledger-invariants.sql
```

После своего перевода сравните ID со страницей подтверждения. При других участниках вместо max используйте точный ID. В итог по валюте входят системные счета.

### Блок B. Связать отправку с проекцией

```sh
docker exec esep-showcase-postgres-1 psql -X -U platform_bootstrap -d ledger_db -c \
  "SELECT event_id, event_type, published_at IS NOT NULL AS sent, attempts FROM outbox_events ORDER BY id DESC LIMIT 6"
docker exec esep-showcase-postgres-1 psql -X -U platform_bootstrap -d notification_db -c \
  "SELECT event_id, count(*) AS recipients FROM notifications GROUP BY event_id ORDER BY max(id) DESC LIMIT 3"
docker exec esep-showcase-postgres-1 psql -X -U platform_bootstrap -d analytics_db -c \
  "SELECT transaction_id,count(*) FROM analytics_entries GROUP BY transaction_id ORDER BY 1 DESC LIMIT 3"
```

## Пять минут для HR

| Время | Экран и действие | Что сказать |
|---|---|---|
| 0–1 | Главная → Sign in, затем заранее открытый экран Alice | «Я сделал учебную платёжную платформу. В ней можно проверить, куда ушли деньги, даже если пропал ответ сервера» |
| 1–2 | Accounts → переключить KZT и USD → Transfer. Выбрать KZT, Continue, номер Bob, Continue, 1.2500, Continue | «Показываю отправителя, получателя и сумму до отправки. В этом переводе нет обмена валют» |
| 2–3 | Send один раз → Done. Сравнить баланс, открыть History и колокольчик | «Две записи показывают одну операцию с разных сторон. Повторный ответ не означает новое списание» |
| 3–4 | Analytics → Refresh reports, затем коротко вкладки Docker и блок A | «Это работающая система на тестовых данных. Отчёт обновляется после события Kafka». При интересе открыть TransactionProcessor.transfer и строку события в блоке B |
| 4–5 | Сопоставить опубликованный CI с локальным отчётом, показать подготовленную панель Grafana или JSON | «Я проверял конкурентные платежи, потерю ответа и восстановление БД. Вот границы этих результатов». Показать ограничение одного ноутбука |

Частые вопросы — как войти с нуля, было ли это в реальном банке, что сделано лично. Покажите [пустую форму](evidence/keycloak-register.png) и объясните, что опыт относится к личному проекту. Команды подготовки и A лучше исполнить заранее.

## Пятнадцать минут для технического руководителя

1. **0–3 минуты.** Приватное окно → [регистрация](http://localhost:28081/#/register) → логин без `@`, вымышленный адрес, имя и фамилия → Create account → Verify demo email → Submit → No accounts yet → меню профиля → Open account → Sign out → повторный вход → сверка KZT-счёта. Показать [UserAuthority.current](../../services/user-service/src/main/java/com/esep/profile/UserAuthority.java). «ID появляется после подтверждения. Роль даёт группа провайдера, права владельца проверяет Ledger». Вопрос об окне 403 раскрывает доставку identity.
2. **3–6 минут.** В отдельном окне оператора показать [админку](http://localhost:28081/#/admin), проверить ID KZT-счёта Alice, пополнить на 1000 и сохранить номер операции. Показать разницу между SYSTEM и личным кошельком. У Alice открыть детали зачисления и перевести Bob 125,4321. Сверить обе истории. Открыть TransactionController.transfer, TransactionService.replayOrRethrow и TransactionProcessor.lockInIdOrder. «На одном пути фиксируются обе стороны. Для разных пар с общим ключом защитой служит ещё и уникальность автора». Показать блок A. Вопрос о двух встречных переводах — разобрать меньший ID первым.
3. **6–9 минут.** Показать в Web `e2e/platform.spec.ts`, участок route.fetch и abort, затем `transfersApi.lookup`. «Сервер уже ответил 201. Браузер его не получил. После reload статус читается по прежнему ключу». Сравнить результат и 204. Этот тест запускает более широкий стенд, для встречи достаточно разобрать сохранённый прогон.
4. **9–12 минут.** В Docker показать контейнеры, в Kafka — два назначения событий. Исполнить B и сравнить ID. Открыть NotificationProcessor.apply, AnalyticsProjection.postings и AnalyticsCache. «Показываю, как отличить задержку публикации от задержки обработки». Вопрос о дублях — объяснить окно ACK и commit.
5. **12–15 минут.** Открыть Hikari и HTTP на подготовленной панели или определения метрик, затем CI и jobs проверки. Показать `git log -1 --oneline` в обоих каталогах и [отчёт](20_FINAL_AUDIT_REPORT.md). «При stress большинство ответов 429. Для переводов измерял отдельный сценарий и считал созданные операции». Вопрос о готовности — назвать три условия релиза из roadmap.

## Тридцать–сорок пять минут для глубокого интервью

| Минуты | Практика | Вопрос и главный аргумент |
|---|---|---|
| 0–4 | Схема сервисов, Docker status, корневой pom и services. Показать отдельную БД Keycloak | Почему не разделены дебет и кредит? Локальный commit в Ledger гарантирует целостность |
| 4–10 | Запустить `python3 scripts/demo.py signup-test --web ../esep-web` либо повторить регистрацию руками. Показать OidcAuthProvider, identityReady, UserAuthority, IdentityProjection | Достаточно ли подписи? Проверяются issuer, audience, роли и локальная привязка. Повторный вход должен дать тот же ID |
| 10–16 | Показать Alice, перевод и два баланса. Блок A, Account.debit, LedgerTransaction, TransferConcurrencyTest, PostgresConstraint | Можно ли сделать проверку exists единственной? Нет, показать параллельную вставку и диагностику 23505 |
| 16–21 | Разобрать [sequence](05_TRANSACTION_LIFECYCLE.md) и by-key. В Postman открыть одноимённые запросы без демонстрации секретных переменных | Чем 204 отличается от отказа? На момент чтения commit мог быть невидим. Смену payload покажет 422 |
| 21–26 | `docker exec -i esep-showcase-postgres-1 psql -X -U platform_bootstrap -d ledger_db < docs/interview-preparation/evidence/plans.sql`. Разобрать EXPLAIN и LedgerFactWriter | Чем дорого N+1? Показать LIMIT на операциях до JOIN и обе стороны последней записи |
| 26–32 | Kafka init.sh, OutboxPublisher, блок B, inbox, DLT и версии, затем Redis generation | Можно ли потерять ACK? Да, получатель защищается повторно. Как обновить отчёт при другой последовательности событий? Проверить версию и хеш |
| 32–37 | Grafana, JSON панели и запрос из раздела 11, логи без реквизитов, TraceSupportTest, k6 | Почему p95 падает на перегрузке? Показать 429 и счётчик успешных запросов отдельно |
| 37–42 | GitHub Actions, pinned Web, migration job, edge, backup.py → restore-verify.py → pitr-lab.py | Сколько займёт общий DR? Лабораторные времена не отвечают на этот вопрос. Нужен согласованный план сервисов, Kafka, ключей и IdP |
| 42–45 | Обсудить приоритет лимитов, аудита и компенсации. Закончить на профиле с активным счётом | Какие решения пересмотреть? Связность входа с проекциями и блокировки outbox во время ожидания Kafka |

Для 30 минут сократите регистрацию до результата теста, SQL до одного плана, часть эксплуатации до двух графиков и одного сценария restore. При недоступности интернета показывайте локальные workflow и результаты с датой. Не отключайте брокер и не запускайте стресс-тест на стенде, пока слушатели им пользуются.

[Все разделы](README.md) · [Далее](18_SKILLS_MATRIX.md)

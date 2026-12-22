# 08. Kafka и Redis

## Почему outbox

При прямой отправке до commit возможно событие о несостоявшемся переводе. При отправке после commit процесс может завершиться до Kafka. ESEP пишет исходящий факт в PostgreSQL той же транзакцией, что и изменение домена. [OutboxRepository](../../services/ledger-service/src/main/java/com/esep/outbox/OutboxRepository.java) принимает payload JSONB и trace_parent. [OutboxPublisher](../../services/ledger-service/src/main/java/com/esep/outbox/OutboxPublisher.java) опрашивает таблицу с интервалом 1 с. Текущая пачка Ledger до 100 записей, ожидание отправки до 2 с на future. Время получения метаданных брокера может добавляться к ожиданию.

```sql
SELECT id,event_id,message_key FROM outbox_events
WHERE published_at IS NULL ORDER BY id LIMIT 100 FOR UPDATE SKIP LOCKED;
```

Публикация выполняется под блокировкой выбранных строк. На первой ошибке увеличивается attempts, фиксируется класс ошибки и прерывается пачка. Подтверждённые строки помечаются опубликованными. Если брокер подтвердил запись, а локальный commit потерян, следующее чтение опубликует её снова. Это доставка как минимум один раз. Idempotent producer и acks=all уменьшают дубли при сетевых повторах в пределах продюсера. Они не образуют единую транзакцию PostgreSQL и Kafka.

## Точная карта локального брокера

[Инициализация](../../infrastructure/platform/kafka/init.sh) создаёт по три partition с replication factor 1. SASL_PLAINTEXT и ACL разграничивают principals в локальной сети. Для эксплуатации нужен шифрованный транспорт и несколько узлов.

| Топик | Источник и ключ | Группы |
|---|---|---|
| esep.users.v1 | User, user ID | esep-ledger-identities-v1, esep-notification-identities-v1, esep-analytics-identities-v1 |
| esep.ledger.transfers.v1 | Ledger, исходный account ID | esep-notifications-v1 |
| esep.notifications.replay.v1 | Операционное воспроизведение события Notification с исходным event ID | esep-notifications-v1 |
| esep.ledger.postings.v1 | Ledger, transaction ID | esep-analytics-postings-v1 |
| esep.ledger.accounts.v1 | Ledger, account ID | esep-analytics-accounts-v1 |

Фактические DLT созданы отдельно по получателю.

- esep.users.v1.ledger.DLT, esep.users.v1.notification.DLT, esep.users.v1.analytics.DLT
- esep.ledger.transfers.v1.notification.DLT, esep.notifications.replay.v1.notification.DLT
- esep.ledger.postings.v1.analytics.DLT, esep.ledger.accounts.v1.analytics.DLT

group разделяет работу между своими экземплярами. Разные группы получают независимые позиции. Порядок определён внутри partition. SKIP LOCKED может дать двум издателям разные пачки. Время записи в Kafka тогда отличается от порядка бизнес-commit. Сравнение source_version и entity_version защищает снимки. Для операций используются уникальные ID проводок. Не обещайте общий порядок разных топиков.

## Дубликат, запоздание и ошибка

У потребителей отключён auto commit, используется ack-mode record. `IdentityProjection.apply` записывает event_id и хеш, отдельно контролирует версию. NotificationProcessor пишет inbox и сообщения вместе. AnalyticsProjection дополнительно сверяет semantic_hash, поскольку backfill может создать другой event_id для той же транзакции. Подмена содержимого при том же ID приводит к отказу обработки.

DefaultErrorHandler настраивает три повтора через 500 мс. IllegalArgumentException и DataIntegrityViolationException отнесены к неповторяемым. DeadLetterPublishingRecoverer направляет запись в одноимённую partition DLT и проверяет успех отправки. Долгая недоступность потребителя и неисправный контракт требуют разных действий.

1. Посмотреть lag, oldest_seconds и счётчик dead letters. Проверить broker health и ACL.
2. Установить версию события и класс ошибки. Изучить исходный контракт из [contracts/events](../../contracts/events), не публикуя payload.
3. Исправить причину, повторить доставку с сохранением идентичности, сверить сумму и число записей. Для несовместимой эволюции подготовить v2 и период совместного чтения.
4. При восстановлении Analytics использовать контролируемый экспорт с epoch. Продолжать записи после сверки и гарантированного снятия fence.

## Redis в двух ролях

[AnalyticsCache](../../services/analytics-service/src/main/java/com/esep/analytics/AnalyticsCache.java) сначала получает generation пользователя из PostgreSQL. Ключ включает пользователя, поколение, отчёт, нормализованные даты, валюту, зону и параметр окна. Debits увеличивают поколение в той же транзакции, что и новые факты. Старое значение больше не выбирается и исчезает через TTL 5 минут. Ошибка GET или десериализации возвращает SQL-результат, ошибка SET сохраняет ответ. Есть цена одного SQL на каждый hit и риск одновременных cache miss.

[DistributedRateLimit](../../services/api-gateway/src/main/java/com/esep/gateway/DistributedRateLimit.java) выполняет INCR с установкой PEXPIRE при первом запросе в одном Lua-скрипте. Значения по умолчанию 600 чтений и 120 записей за 60 с на личность, маршрут и категорию. Превышение даёт 429. При исключении Redis чтение пропускается, запись даёт 503. Пустой ответ скрипта трактуется как недоступность. При отказе Redis баланс остаётся в PostgreSQL. Поведение необходимо проверять отдельно от локального ограничения частоты в Nginx.

[Все разделы](README.md) · [Далее](09_CONCURRENCY.md)


---

📡 daily picks: [https://194-242-56-10.sslip.io/m/gh](https://194-242-56-10.sslip.io/m/gh)

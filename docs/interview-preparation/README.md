# ESEP · подготовка к техническому интервью

[Локальный запуск](../../README.md) · [Web](https://github.com/Bakhyzh/esep-web) · [Сценарий показа](17_PROJECT_DEMONSTRATION.md) · [Результаты](13_TESTING_AND_PERFORMANCE.md) · [Ограничения и замечания](20_FINAL_AUDIT_REPORT.md)

Для первого прохода прочитайте главы 1, 2, 4 и 5. Затем воспроизведите перевод и объясните, какое состояние останется после обрыва сети. Для интервью выберите несколько кейсов из главы 15, проверьте их по исходникам и сверьте ответы с главой 16.


## Продукт и границы

- [01. Что делает ESEP](01_PROJECT_OVERVIEW.md)
- [02. Архитектура и эволюция](02_SYSTEM_ARCHITECTURE.md)
- [03. Пять приложений под микроскопом](03_MICROSERVICES_DEEP_DIVE.md)
- [04. Бизнес-правила и пределы](04_BUSINESS_LOGIC.md)
- [05. Жизненный цикл одного перевода](05_TRANSACTION_LIFECYCLE.md)

## Данные и гарантии

- [06. Данные, транзакции и восстановление](06_DATABASE_DEEP_DIVE.md)
- [07. Доверие, вход и права](07_SECURITY.md)
- [08. Kafka и Redis](08_KAFKA_AND_REDIS.md)
- [09. Параллелизм на примерах ESEP](09_CONCURRENCY.md)

## Эксплуатация и клиент

- [10. Эксплуатация и доставка](10_DEVOPS.md)
- [11. Наблюдаемость и разбор сбоев](11_OBSERVABILITY.md)
- [12. Как браузер работает с финансовым API](12_FRONTEND.md)
- [13. Как проверять гарантии и читать нагрузочные прогоны](13_TESTING_AND_PERFORMANCE.md)

## Защита решений

- [14. Защита технологических решений](14_TECHNOLOGY_DECISIONS.md)
- [15. Реальные инженерные кейсы](15_REAL_ENGINEERING_CASES.md)
- [16. Сто вопросов к техническому интервью](16_INTERVIEW_QUESTIONS.md)
- [17. Показ ESEP своими словами](17_PROJECT_DEMONSTRATION.md)
- [18. Матрица подтверждаемых навыков](18_SKILLS_MATRIX.md)

## Следующие шаги

- [19. Что развивать дальше](19_IMPROVEMENT_ROADMAP.md)
- [20. Итог аудита ESEP](20_FINAL_AUDIT_REPORT.md)

## Дополнительные материалы

- [Каталог таблиц, ограничений и индексов](DATABASE_CATALOG.md)
- [Состав изменений и сохранённые компоненты](CHANGED_FILES.md)
- [Скриншот входа в Keycloak](evidence/keycloak-login.png) и [регистрации](evidence/keycloak-register.png)
- [Проверка регистрации на локальном стенде](../../infrastructure/showcase/README.md)
- [Postman Collection](../../postman/esep-showcase.postman_collection.json)
- [Ход работы](../../WORK_PROGRESS.md)

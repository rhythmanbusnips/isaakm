# Каталог схем PostgreSQL

Срез синтетического стенда 16 декабря 2026 года. Только схема public, без данных. Источники — pg_class, pg_attribute, pg_constraint, pg_indexes. Обозначение ! означает NOT NULL. Индексы PK и UNIQUE перечислены также в определениях ключей. Направление стрелки в подписи FK дано в SQL. Бизнес-смысл прикладных таблиц описан в [разделе 06](06_DATABASE_DEEP_DIVE.md).

## user_db · 4 таблиц

### flyway_schema_history

`installed_rank integer!, version character varying(50), description character varying(200)!, type character varying(20)!, script character varying(1000)!, checksum integer, installed_by character varying(100)!, installed_on timestamp without time zone!, execution_time integer!, success boolean!`

```sql
-- flyway_schema_history_pk
PRIMARY KEY (installed_rank)
CREATE INDEX flyway_schema_history_s_idx ON public.flyway_schema_history USING btree (success);
CREATE UNIQUE INDEX flyway_schema_history_pk ON public.flyway_schema_history USING btree (installed_rank);
```

### outbox_events

`id bigint!, event_id uuid!, aggregate_type character varying(50)!, aggregate_id bigint!, event_type character varying(50)!, message_key character varying(100)!, payload jsonb!, created_at timestamp with time zone!, published_at timestamp with time zone, attempts integer!, last_error character varying(1000), trace_parent character varying(55)`

```sql
-- outbox_events_pkey
PRIMARY KEY (id)
-- uq_outbox_events_event_id
UNIQUE (event_id)
CREATE INDEX ix_outbox_events_unpublished ON public.outbox_events USING btree (id) WHERE (published_at IS NULL);
CREATE UNIQUE INDEX outbox_events_pkey ON public.outbox_events USING btree (id);
CREATE UNIQUE INDEX uq_outbox_events_event_id ON public.outbox_events USING btree (event_id);
```

### user_identities

`id bigint!, user_id bigint!, issuer character varying(512)!, subject character varying(255)!, linked_at timestamp with time zone!, linked_by character varying(255)!`

```sql
-- user_identities_issuer_check
CHECK ((length(btrim((issuer)::text)) > 0))
-- user_identities_issuer_subject_key
UNIQUE (issuer, subject)
-- user_identities_pkey
PRIMARY KEY (id)
-- user_identities_subject_check
CHECK ((length(btrim((subject)::text)) > 0))
-- user_identities_user_id_fkey
FOREIGN KEY (user_id) REFERENCES users(id)
-- user_identities_user_id_issuer_key
UNIQUE (user_id, issuer)
CREATE UNIQUE INDEX user_identities_issuer_subject_key ON public.user_identities USING btree (issuer, subject);
CREATE UNIQUE INDEX user_identities_pkey ON public.user_identities USING btree (id);
CREATE UNIQUE INDEX user_identities_user_id_issuer_key ON public.user_identities USING btree (user_id, issuer);
```

### users

`id bigint!, email character varying(255)!, display_name character varying(100)!, status character varying(10)!, version bigint!, created_at timestamp with time zone!`

```sql
-- users_email_key
UNIQUE (email)
-- users_id_check
CHECK ((id > 0))
-- users_pkey
PRIMARY KEY (id)
-- users_status_check
CHECK (((status)::text = ANY ((ARRAY['ACTIVE'::character varying, 'DISABLED'::character varying])::text[])))
-- users_version_check
CHECK ((version > 0))
CREATE UNIQUE INDEX users_email_key ON public.users USING btree (email);
CREATE UNIQUE INDEX users_pkey ON public.users USING btree (id);
```

## ledger_db · 10 таблиц

### accounts

`id bigint!, user_id bigint!, currency character varying(3)!, balance numeric(19,4)!, version bigint!, created_at timestamp with time zone!, status character varying(10)!, closed_at timestamp with time zone, type character varying(10)!`

```sql
-- accounts_pkey
PRIMARY KEY (id)
-- accounts_user_id_fkey
FOREIGN KEY (user_id) REFERENCES ledger_principals(id)
-- ck_accounts_balance_non_negative
CHECK ((((type)::text = 'SYSTEM'::text) OR (balance >= (0)::numeric)))
-- ck_accounts_currency_iso
CHECK (((currency)::text ~ '^[A-Z]{3}$'::text))
-- ck_accounts_status
CHECK (((status)::text = ANY ((ARRAY['ACTIVE'::character varying, 'CLOSED'::character varying])::text[])))
-- ck_accounts_type
CHECK (((type)::text = ANY ((ARRAY['USER'::character varying, 'SYSTEM'::character varying])::text[])))
CREATE INDEX ix_accounts_user_id ON public.accounts USING btree (user_id);
CREATE UNIQUE INDEX accounts_pkey ON public.accounts USING btree (id);
CREATE UNIQUE INDEX ux_accounts_system_currency ON public.accounts USING btree (currency) WHERE ((type)::text = 'SYSTEM'::text);
CREATE UNIQUE INDEX ux_accounts_user_currency_active ON public.accounts USING btree (user_id, currency) WHERE ((status)::text = 'ACTIVE'::text);
```

### flyway_schema_history

`installed_rank integer!, version character varying(50), description character varying(200)!, type character varying(20)!, script character varying(1000)!, checksum integer, installed_by character varying(100)!, installed_on timestamp without time zone!, execution_time integer!, success boolean!`

```sql
-- flyway_schema_history_pk
PRIMARY KEY (installed_rank)
CREATE INDEX flyway_schema_history_s_idx ON public.flyway_schema_history USING btree (success);
CREATE UNIQUE INDEX flyway_schema_history_pk ON public.flyway_schema_history USING btree (installed_rank);
```

### identity_processed_events

`event_id uuid!, payload_hash character varying(64)!, processed_at timestamp with time zone!`

```sql
-- identity_processed_events_pkey
PRIMARY KEY (event_id)
CREATE UNIQUE INDEX identity_processed_events_pkey ON public.identity_processed_events USING btree (event_id);
```

### identity_projection_state

`user_id bigint!, issuer character varying(512)!, subject character varying(255)!, source_version bigint!, status character varying(10)!, updated_at timestamp with time zone!`

```sql
-- identity_projection_state_issuer_subject_key
UNIQUE (issuer, subject)
-- identity_projection_state_pkey
PRIMARY KEY (user_id)
-- identity_projection_state_source_version_check
CHECK ((source_version > 0))
-- identity_projection_state_status_check
CHECK (((status)::text = ANY ((ARRAY['ACTIVE'::character varying, 'DISABLED'::character varying])::text[])))
-- identity_projection_state_user_id_fkey
FOREIGN KEY (user_id) REFERENCES ledger_principals(id)
CREATE UNIQUE INDEX identity_projection_state_issuer_subject_key ON public.identity_projection_state USING btree (issuer, subject);
CREATE UNIQUE INDEX identity_projection_state_pkey ON public.identity_projection_state USING btree (user_id);
```

### ledger_control

`id integer!, writes_enabled boolean!, epoch bigint!, changed_at timestamp with time zone!`

```sql
-- ledger_control_id_check
CHECK ((id = 1))
-- ledger_control_pkey
PRIMARY KEY (id)
CREATE UNIQUE INDEX ledger_control_pkey ON public.ledger_control USING btree (id);
```

### ledger_entries

`id bigint!, transaction_id bigint!, account_id bigint!, amount numeric(19,4)!, direction character varying(6)!, created_at timestamp with time zone!`

```sql
-- ck_ledger_entries_amount_positive
CHECK ((amount > (0)::numeric))
-- ck_ledger_entries_direction
CHECK (((direction)::text = ANY ((ARRAY['DEBIT'::character varying, 'CREDIT'::character varying])::text[])))
-- ledger_entries_account_id_fkey
FOREIGN KEY (account_id) REFERENCES accounts(id)
-- ledger_entries_pkey
PRIMARY KEY (id)
-- ledger_entries_transaction_id_fkey
FOREIGN KEY (transaction_id) REFERENCES transactions(id)
CREATE INDEX ix_ledger_entries_account_id ON public.ledger_entries USING btree (account_id, created_at);
CREATE INDEX ix_ledger_entries_transaction_id ON public.ledger_entries USING btree (transaction_id);
CREATE UNIQUE INDEX ledger_entries_pkey ON public.ledger_entries USING btree (id);
```

### ledger_identity_bindings

`id bigint!, user_id bigint!, issuer character varying(512)!, subject character varying(255)!, linked_at timestamp with time zone!, linked_by character varying(255)!`

```sql
-- ledger_identity_bindings_issuer_check
CHECK ((length(btrim((issuer)::text)) > 0))
-- ledger_identity_bindings_issuer_subject_key
UNIQUE (issuer, subject)
-- ledger_identity_bindings_linked_by_check
CHECK ((length(btrim((linked_by)::text)) > 0))
-- ledger_identity_bindings_pkey
PRIMARY KEY (id)
-- ledger_identity_bindings_subject_check
CHECK ((length(btrim((subject)::text)) > 0))
-- ledger_identity_bindings_user_id_fkey
FOREIGN KEY (user_id) REFERENCES ledger_principals(id)
-- ledger_identity_bindings_user_id_issuer_key
UNIQUE (user_id, issuer)
CREATE UNIQUE INDEX ledger_identity_bindings_issuer_subject_key ON public.ledger_identity_bindings USING btree (issuer, subject);
CREATE UNIQUE INDEX ledger_identity_bindings_pkey ON public.ledger_identity_bindings USING btree (id);
CREATE UNIQUE INDEX ledger_identity_bindings_user_id_issuer_key ON public.ledger_identity_bindings USING btree (user_id, issuer);
```

### ledger_principals

`id bigint!, kind character varying(10)!`

```sql
-- ledger_principals_id_check
CHECK ((id > 0))
-- ledger_principals_kind_check
CHECK (((kind)::text = ANY ((ARRAY['HUMAN'::character varying, 'SYSTEM'::character varying])::text[])))
-- ledger_principals_pkey
PRIMARY KEY (id)
CREATE UNIQUE INDEX ledger_principals_pkey ON public.ledger_principals USING btree (id);
```

### outbox_events

`id bigint!, event_id uuid!, aggregate_type character varying(50)!, aggregate_id bigint!, event_type character varying(50)!, message_key character varying(100)!, payload jsonb!, created_at timestamp with time zone!, published_at timestamp with time zone, attempts integer!, last_error character varying(1000), target_topic character varying(200), trace_parent character varying(55)`

```sql
-- outbox_events_pkey
PRIMARY KEY (id)
-- uq_outbox_events_event_id
UNIQUE (event_id)
CREATE INDEX ix_outbox_events_unpublished ON public.outbox_events USING btree (id) WHERE (published_at IS NULL);
CREATE UNIQUE INDEX outbox_events_pkey ON public.outbox_events USING btree (id);
CREATE UNIQUE INDEX uq_outbox_events_event_id ON public.outbox_events USING btree (event_id);
```

### transactions

`id bigint!, type character varying(20)!, status character varying(20)!, idempotency_key character varying(64)!, created_at timestamp with time zone!, created_by bigint!, request_hash character varying(64)!`

```sql
-- ck_transactions_status
CHECK (((status)::text = ANY ((ARRAY['PENDING'::character varying, 'COMPLETED'::character varying, 'FAILED'::character varying])::text[])))
-- ck_transactions_type
CHECK (((type)::text = ANY ((ARRAY['TRANSFER'::character varying, 'DEPOSIT'::character varying, 'WITHDRAWAL'::character varying])::text[])))
-- transactions_created_by_fkey
FOREIGN KEY (created_by) REFERENCES ledger_principals(id)
-- transactions_pkey
PRIMARY KEY (id)
-- uq_transactions_created_by_idempotency_key
UNIQUE (created_by, idempotency_key)
CREATE UNIQUE INDEX transactions_pkey ON public.transactions USING btree (id);
CREATE UNIQUE INDEX uq_transactions_created_by_idempotency_key ON public.transactions USING btree (created_by, idempotency_key);
```

## analytics_db · 10 таблиц

### analytics_accounts

`id bigint!, user_id bigint!, type character varying(10)!, currency character varying(3)!, status character varying(10)!, entity_version bigint!, created_at timestamp with time zone!, closed_at timestamp with time zone`

```sql
-- analytics_accounts_pkey
PRIMARY KEY (id)
-- analytics_accounts_status_check
CHECK (((status)::text = ANY ((ARRAY['ACTIVE'::character varying, 'CLOSED'::character varying])::text[])))
-- analytics_accounts_type_check
CHECK (((type)::text = ANY ((ARRAY['USER'::character varying, 'SYSTEM'::character varying])::text[])))
CREATE INDEX ix_analytics_accounts_owner_currency ON public.analytics_accounts USING btree (user_id, currency);
CREATE UNIQUE INDEX analytics_accounts_pkey ON public.analytics_accounts USING btree (id);
```

### analytics_entries

`id bigint!, transaction_id bigint!, account_id bigint!, direction character varying(6)!, amount numeric(19,4)!, created_at timestamp with time zone!, semantic_hash character varying(64)!`

```sql
-- analytics_entries_account_id_fkey
FOREIGN KEY (account_id) REFERENCES analytics_accounts(id)
-- analytics_entries_amount_check
CHECK ((amount > (0)::numeric))
-- analytics_entries_direction_check
CHECK (((direction)::text = ANY ((ARRAY['DEBIT'::character varying, 'CREDIT'::character varying])::text[])))
-- analytics_entries_pkey
PRIMARY KEY (id)
-- analytics_entries_transaction_id_fkey
FOREIGN KEY (transaction_id) REFERENCES analytics_transactions(id)
CREATE INDEX ix_analytics_entries_debit_account_created ON public.analytics_entries USING btree (account_id, created_at) INCLUDE (amount, transaction_id) WHERE ((direction)::text = 'DEBIT'::text);
CREATE INDEX ix_analytics_entries_tx ON public.analytics_entries USING btree (transaction_id);
CREATE UNIQUE INDEX analytics_entries_pkey ON public.analytics_entries USING btree (id);
```

### analytics_generations

`user_id bigint!, generation bigint!, updated_at timestamp with time zone!`

```sql
-- analytics_generations_pkey
PRIMARY KEY (user_id)
CREATE UNIQUE INDEX analytics_generations_pkey ON public.analytics_generations USING btree (user_id);
```

### analytics_transactions

`id bigint!, type character varying(20)!, created_at timestamp with time zone!, semantic_hash character varying(64)!`

```sql
-- analytics_transactions_pkey
PRIMARY KEY (id)
CREATE UNIQUE INDEX analytics_transactions_pkey ON public.analytics_transactions USING btree (id);
```

### flyway_schema_history

`installed_rank integer!, version character varying(50), description character varying(200)!, type character varying(20)!, script character varying(1000)!, checksum integer, installed_by character varying(100)!, installed_on timestamp without time zone!, execution_time integer!, success boolean!`

```sql
-- flyway_schema_history_pk
PRIMARY KEY (installed_rank)
CREATE INDEX flyway_schema_history_s_idx ON public.flyway_schema_history USING btree (success);
CREATE UNIQUE INDEX flyway_schema_history_pk ON public.flyway_schema_history USING btree (installed_rank);
```

### identity_bindings

`id bigint!, user_id bigint!, issuer character varying(512)!, subject character varying(255)!, linked_at timestamp with time zone!, linked_by character varying(255)!`

```sql
-- identity_bindings_issuer_check
CHECK ((length(btrim((issuer)::text)) > 0))
-- identity_bindings_issuer_subject_key
UNIQUE (issuer, subject)
-- identity_bindings_linked_by_check
CHECK ((length(btrim((linked_by)::text)) > 0))
-- identity_bindings_pkey
PRIMARY KEY (id)
-- identity_bindings_subject_check
CHECK ((length(btrim((subject)::text)) > 0))
-- identity_bindings_user_id_fkey
FOREIGN KEY (user_id) REFERENCES identity_principals(id)
-- identity_bindings_user_id_issuer_key
UNIQUE (user_id, issuer)
CREATE UNIQUE INDEX identity_bindings_issuer_subject_key ON public.identity_bindings USING btree (issuer, subject);
CREATE UNIQUE INDEX identity_bindings_pkey ON public.identity_bindings USING btree (id);
CREATE UNIQUE INDEX identity_bindings_user_id_issuer_key ON public.identity_bindings USING btree (user_id, issuer);
```

### identity_principals

`id bigint!, kind character varying(10)!`

```sql
-- identity_principals_id_check
CHECK ((id > 0))
-- identity_principals_kind_check
CHECK (((kind)::text = ANY ((ARRAY['HUMAN'::character varying, 'SYSTEM'::character varying])::text[])))
-- identity_principals_pkey
PRIMARY KEY (id)
CREATE UNIQUE INDEX identity_principals_pkey ON public.identity_principals USING btree (id);
```

### identity_processed_events

`event_id uuid!, payload_hash character varying(64)!, processed_at timestamp with time zone!`

```sql
-- identity_processed_events_pkey
PRIMARY KEY (event_id)
CREATE UNIQUE INDEX identity_processed_events_pkey ON public.identity_processed_events USING btree (event_id);
```

### identity_projection_state

`user_id bigint!, issuer character varying(512)!, subject character varying(255)!, source_version bigint!, status character varying(10)!, updated_at timestamp with time zone!`

```sql
-- identity_projection_state_issuer_subject_key
UNIQUE (issuer, subject)
-- identity_projection_state_pkey
PRIMARY KEY (user_id)
-- identity_projection_state_source_version_check
CHECK ((source_version > 0))
-- identity_projection_state_status_check
CHECK (((status)::text = ANY ((ARRAY['ACTIVE'::character varying, 'DISABLED'::character varying])::text[])))
-- identity_projection_state_user_id_fkey
FOREIGN KEY (user_id) REFERENCES identity_principals(id)
CREATE UNIQUE INDEX identity_projection_state_issuer_subject_key ON public.identity_projection_state USING btree (issuer, subject);
CREATE UNIQUE INDEX identity_projection_state_pkey ON public.identity_projection_state USING btree (user_id);
```

### processed_events

`event_id uuid!, payload_hash character varying(64)!, processed_at timestamp with time zone!`

```sql
-- processed_events_pkey
PRIMARY KEY (event_id)
CREATE UNIQUE INDEX processed_events_pkey ON public.processed_events USING btree (event_id);
```

## notification_db · 7 таблиц

### flyway_schema_history

`installed_rank integer!, version character varying(50), description character varying(200)!, type character varying(20)!, script character varying(1000)!, checksum integer, installed_by character varying(100)!, installed_on timestamp without time zone!, execution_time integer!, success boolean!`

```sql
-- flyway_schema_history_pk
PRIMARY KEY (installed_rank)
CREATE INDEX flyway_schema_history_s_idx ON public.flyway_schema_history USING btree (success);
CREATE UNIQUE INDEX flyway_schema_history_pk ON public.flyway_schema_history USING btree (installed_rank);
```

### identity_bindings

`id bigint!, user_id bigint!, issuer character varying(512)!, subject character varying(255)!, linked_at timestamp with time zone!, linked_by character varying(255)!`

```sql
-- identity_bindings_issuer_check
CHECK ((length(btrim((issuer)::text)) > 0))
-- identity_bindings_issuer_subject_key
UNIQUE (issuer, subject)
-- identity_bindings_linked_by_check
CHECK ((length(btrim((linked_by)::text)) > 0))
-- identity_bindings_pkey
PRIMARY KEY (id)
-- identity_bindings_subject_check
CHECK ((length(btrim((subject)::text)) > 0))
-- identity_bindings_user_id_fkey
FOREIGN KEY (user_id) REFERENCES identity_principals(id)
-- identity_bindings_user_id_issuer_key
UNIQUE (user_id, issuer)
CREATE UNIQUE INDEX identity_bindings_issuer_subject_key ON public.identity_bindings USING btree (issuer, subject);
CREATE UNIQUE INDEX identity_bindings_pkey ON public.identity_bindings USING btree (id);
CREATE UNIQUE INDEX identity_bindings_user_id_issuer_key ON public.identity_bindings USING btree (user_id, issuer);
```

### identity_principals

`id bigint!, kind character varying(10)!`

```sql
-- identity_principals_id_check
CHECK ((id > 0))
-- identity_principals_kind_check
CHECK (((kind)::text = ANY ((ARRAY['HUMAN'::character varying, 'SYSTEM'::character varying])::text[])))
-- identity_principals_pkey
PRIMARY KEY (id)
CREATE UNIQUE INDEX identity_principals_pkey ON public.identity_principals USING btree (id);
```

### identity_processed_events

`event_id uuid!, payload_hash character varying(64)!, processed_at timestamp with time zone!`

```sql
-- identity_processed_events_pkey
PRIMARY KEY (event_id)
CREATE UNIQUE INDEX identity_processed_events_pkey ON public.identity_processed_events USING btree (event_id);
```

### identity_projection_state

`user_id bigint!, issuer character varying(512)!, subject character varying(255)!, source_version bigint!, status character varying(10)!, updated_at timestamp with time zone!`

```sql
-- identity_projection_state_issuer_subject_key
UNIQUE (issuer, subject)
-- identity_projection_state_pkey
PRIMARY KEY (user_id)
-- identity_projection_state_source_version_check
CHECK ((source_version > 0))
-- identity_projection_state_status_check
CHECK (((status)::text = ANY ((ARRAY['ACTIVE'::character varying, 'DISABLED'::character varying])::text[])))
-- identity_projection_state_user_id_fkey
FOREIGN KEY (user_id) REFERENCES identity_principals(id)
CREATE UNIQUE INDEX identity_projection_state_issuer_subject_key ON public.identity_projection_state USING btree (issuer, subject);
CREATE UNIQUE INDEX identity_projection_state_pkey ON public.identity_projection_state USING btree (user_id);
```

### notifications

`id bigint!, user_id bigint!, event_id uuid!, type character varying(30)!, message character varying(500)!, created_at timestamp with time zone!, read_at timestamp with time zone`

```sql
-- notifications_event_id_user_id_key
UNIQUE (event_id, user_id)
-- notifications_pkey
PRIMARY KEY (id)
-- notifications_type_check
CHECK (((type)::text = ANY ((ARRAY['TRANSFER_SENT'::character varying, 'TRANSFER_RECEIVED'::character varying])::text[])))
-- notifications_user_id_check
CHECK ((user_id > 0))
CREATE INDEX ix_notifications_owner_created ON public.notifications USING btree (user_id, created_at DESC, id DESC);
CREATE INDEX ix_notifications_unread ON public.notifications USING btree (user_id) WHERE (read_at IS NULL);
CREATE UNIQUE INDEX notifications_event_id_user_id_key ON public.notifications USING btree (event_id, user_id);
CREATE UNIQUE INDEX notifications_pkey ON public.notifications USING btree (id);
```

### processed_events

`event_id uuid!, payload_hash character varying(64)!, processed_at timestamp with time zone!`

```sql
-- processed_events_pkey
PRIMARY KEY (event_id)
CREATE UNIQUE INDEX processed_events_pkey ON public.processed_events USING btree (event_id);
```

## keycloak_db · 101 таблиц

Назначение по подсистемам Keycloak. Наличие таблицы в схеме само по себе не означает, что ESEP использует эту функцию. Изменения выполняет поставщик при миграции. Из приложений эти таблицы не изменяются.

- Состояние и блокировка миграций — `databasechangelog`, `databasechangeloglock`, `migration_model`.
- Кластер, доставка служебных событий и обнаружение узлов — `cluster_event`, `jgroups_ping`, `outbox_entry`.
- Административные действия, события входа и учёт неудач — `admin_event_entity`, `event_entity`, `login_failure`.
- Связи с внешними провайдерами, их настройки и сопоставление атрибутов — `broker_link`, `federated_identity`, `identity_provider`, `identity_provider_config`, `identity_provider_mapper`, `idp_mapper_config`.
- Федерация, внешние профили, их права, согласия и реквизиты — `fed_issued_ver_credential`, `fed_user_attribute`, `fed_user_consent`, `fed_user_consent_cl_scope`, `fed_user_credential`, `fed_user_group_membership`, `fed_user_required_action`, `fed_user_role_mapping`, `fed_user_ver_credential`, `federated_user`, `user_federation_config`, `user_federation_mapper`, `user_federation_mapper_config`, `user_federation_provider`.
- Клиенты OIDC, их области, разрешённые адреса и преобразование claims — `client`, `client_attributes`, `client_auth_flow_bindings`, `client_initial_access`, `client_node_registrations`, `client_scope`, `client_scope_attributes`, `client_scope_client`, `client_scope_role_mapping`, `default_client_scope`, `protocol_mapper`, `protocol_mapper_config`, `redirect_uris`, `scope_mapping`, `web_origins`.
- Стадии аутентификации, конфигурации шагов и обязательные действия — `authentication_execution`, `authentication_flow`, `authenticator_config`, `authenticator_config_entry`, `required_action_config`, `required_action_provider`, `workflow_state`.
- Сеансы входа и offline, отзыв и одноразовые объекты — `auth_session`, `offline_client_session`, `offline_user_session`, `revoked_token`, `root_auth_session`, `single_use_object`.
- Профили, аутентификаторы, согласия, участие в группах и назначения ролей — `credential`, `issued_ver_credential`, `user_attribute`, `user_consent`, `user_consent_client_scope`, `user_entity`, `user_group_membership`, `user_required_action`, `user_role_mapping`, `user_ver_credential`.
- Группы, роли и наследование прав — `composite_role`, `group_attribute`, `group_role_mapping`, `keycloak_group`, `keycloak_role`, `role_attribute`.
- Организации, домены, приглашения и подключённые провайдеры — `org`, `org_domain`, `org_identity_provider`, `org_invitation`.
- Ресурсы Authorization Services, политики и разрешения — `associated_policy`, `policy_config`, `resource_attribute`, `resource_policy`, `resource_scope`, `resource_server`, `resource_server_perm_ticket`, `resource_server_policy`, `resource_server_resource`, `resource_server_scope`, `resource_uris`, `scope_policy`.
- Realm, локализация, события и конфигурация почты — `realm`, `realm_attribute`, `realm_default_groups`, `realm_enabled_event_types`, `realm_events_listeners`, `realm_localizations`, `realm_required_credential`, `realm_smtp_config`, `realm_supported_locales`.
- Серверные компоненты и их параметры — `component`, `component_config`, `server_config`.

### admin_event_entity

`id character varying(36)!, admin_event_time bigint, realm_id character varying(255), operation_type character varying(255), auth_realm_id character varying(255), auth_client_id character varying(255), auth_user_id character varying(255), ip_address character varying(255), resource_path character varying(2550), representation text, error character varying(255), resource_type character varying(64), details_json text`

```sql
-- constraint_admin_event_entity
PRIMARY KEY (id)
CREATE INDEX idx_admin_event_time ON public.admin_event_entity USING btree (realm_id, admin_event_time);
CREATE UNIQUE INDEX constraint_admin_event_entity ON public.admin_event_entity USING btree (id);
```

### associated_policy

`policy_id character varying(36)!, associated_policy_id character varying(36)!`

```sql
-- constraint_farsrpap
PRIMARY KEY (policy_id, associated_policy_id)
-- fk_frsr5s213xcx4wnkog82ssrfy
FOREIGN KEY (associated_policy_id) REFERENCES resource_server_policy(id)
-- fk_frsrpas14xcx4wnkog82ssrfy
FOREIGN KEY (policy_id) REFERENCES resource_server_policy(id)
CREATE INDEX idx_assoc_pol_assoc_pol_id ON public.associated_policy USING btree (associated_policy_id);
CREATE UNIQUE INDEX constraint_farsrpap ON public.associated_policy USING btree (policy_id, associated_policy_id);
```

### auth_session

`root_auth_session_id character varying(36)!, tab_id character varying(36)!, client_uuid character varying(255), auth_user_id character varying(255), timestamp bigint, version integer, redirect_uri text, action character varying(255), protocol character varying(255), client_scopes text, execution_status text, client_notes text, auth_notes text, required_actions text, user_session_notes text`

```sql
-- fk_auth_session_root
FOREIGN KEY (root_auth_session_id) REFERENCES root_auth_session(id) ON DELETE CASCADE
-- pk_auth_session
PRIMARY KEY (root_auth_session_id, tab_id)
CREATE INDEX idx_auth_session_auth_user_id ON public.auth_session USING btree (auth_user_id);
CREATE UNIQUE INDEX pk_auth_session ON public.auth_session USING btree (root_auth_session_id, tab_id);
```

### authentication_execution

`id character varying(36)!, alias character varying(255), authenticator character varying(36), realm_id character varying(36), flow_id character varying(36), requirement integer, priority integer, authenticator_flow boolean!, auth_flow_id character varying(36), auth_config character varying(36)`

```sql
-- constraint_auth_exec_pk
PRIMARY KEY (id)
-- fk_auth_exec_flow
FOREIGN KEY (flow_id) REFERENCES authentication_flow(id)
-- fk_auth_exec_realm
FOREIGN KEY (realm_id) REFERENCES realm(id)
CREATE INDEX idx_auth_exec_flow ON public.authentication_execution USING btree (flow_id);
CREATE INDEX idx_auth_exec_realm_flow ON public.authentication_execution USING btree (realm_id, flow_id);
CREATE UNIQUE INDEX constraint_auth_exec_pk ON public.authentication_execution USING btree (id);
```

### authentication_flow

`id character varying(36)!, alias character varying(255), description character varying(255), realm_id character varying(36), provider_id character varying(36)!, top_level boolean!, built_in boolean!`

```sql
-- constraint_auth_flow_pk
PRIMARY KEY (id)
-- fk_auth_flow_realm
FOREIGN KEY (realm_id) REFERENCES realm(id)
CREATE INDEX idx_auth_flow_realm ON public.authentication_flow USING btree (realm_id);
CREATE UNIQUE INDEX constraint_auth_flow_pk ON public.authentication_flow USING btree (id);
```

### authenticator_config

`id character varying(36)!, alias character varying(255), realm_id character varying(36)`

```sql
-- constraint_auth_pk
PRIMARY KEY (id)
-- fk_auth_realm
FOREIGN KEY (realm_id) REFERENCES realm(id)
CREATE INDEX idx_auth_config_realm ON public.authenticator_config USING btree (realm_id);
CREATE UNIQUE INDEX constraint_auth_pk ON public.authenticator_config USING btree (id);
```

### authenticator_config_entry

`authenticator_id character varying(36)!, value text, name character varying(255)!`

```sql
-- constraint_auth_cfg_pk
PRIMARY KEY (authenticator_id, name)
CREATE UNIQUE INDEX constraint_auth_cfg_pk ON public.authenticator_config_entry USING btree (authenticator_id, name);
```

### broker_link

`identity_provider character varying(255)!, storage_provider_id character varying(255), realm_id character varying(36)!, broker_user_id character varying(255), broker_username character varying(255), token text, user_id character varying(255)!`

```sql
-- constr_broker_link_pk
PRIMARY KEY (identity_provider, user_id)
CREATE INDEX idx_broker_link_identity_provider ON public.broker_link USING btree (realm_id, identity_provider, broker_user_id);
CREATE INDEX idx_broker_link_user_id ON public.broker_link USING btree (user_id);
CREATE UNIQUE INDEX constr_broker_link_pk ON public.broker_link USING btree (identity_provider, user_id);
```

### client

`id character varying(36)!, enabled boolean!, full_scope_allowed boolean!, client_id character varying(255), not_before integer, public_client boolean!, secret character varying(255), base_url character varying(255), bearer_only boolean!, management_url character varying(255), surrogate_auth_required boolean!, realm_id character varying(36), protocol character varying(255), node_rereg_timeout integer, frontchannel_logout boolean!, consent_required boolean!, name character varying(255), service_accounts_enabled boolean!, client_authenticator_type character varying(255), root_url character varying(255), description character varying(255), registration_token character varying(255), standard_flow_enabled boolean!, implicit_flow_enabled boolean!, direct_access_grants_enabled boolean!, always_display_in_console boolean!, created_timestamp bigint, last_modified_timestamp bigint`

```sql
-- constraint_7
PRIMARY KEY (id)
-- uk_b71cjlbenv945rb6gcon438at
UNIQUE (realm_id, client_id)
CREATE INDEX idx_client_id ON public.client USING btree (client_id);
CREATE UNIQUE INDEX constraint_7 ON public.client USING btree (id);
CREATE UNIQUE INDEX uk_b71cjlbenv945rb6gcon438at ON public.client USING btree (realm_id, client_id);
```

### client_attributes

`client_id character varying(36)!, name character varying(255)!, value text`

```sql
-- constraint_3c
PRIMARY KEY (client_id, name)
-- fk3c47c64beacca966
FOREIGN KEY (client_id) REFERENCES client(id)
CREATE INDEX idx_client_att_by_name_value ON public.client_attributes USING btree (name, substr(value, 1, 255));
CREATE UNIQUE INDEX constraint_3c ON public.client_attributes USING btree (client_id, name);
```

### client_auth_flow_bindings

`client_id character varying(36)!, flow_id character varying(36), binding_name character varying(255)!`

```sql
-- c_cli_flow_bind
PRIMARY KEY (client_id, binding_name)
CREATE UNIQUE INDEX c_cli_flow_bind ON public.client_auth_flow_bindings USING btree (client_id, binding_name);
```

### client_initial_access

`id character varying(36)!, realm_id character varying(36)!, timestamp integer, expiration integer, count integer, remaining_count integer`

```sql
-- cnstr_client_init_acc_pk
PRIMARY KEY (id)
-- fk_client_init_acc_realm
FOREIGN KEY (realm_id) REFERENCES realm(id)
CREATE INDEX idx_client_init_acc_realm ON public.client_initial_access USING btree (realm_id);
CREATE UNIQUE INDEX cnstr_client_init_acc_pk ON public.client_initial_access USING btree (id);
```

### client_node_registrations

`client_id character varying(36)!, value integer, name character varying(255)!`

```sql
-- constraint_84
PRIMARY KEY (client_id, name)
-- fk4129723ba992f594
FOREIGN KEY (client_id) REFERENCES client(id)
CREATE UNIQUE INDEX constraint_84 ON public.client_node_registrations USING btree (client_id, name);
```

### client_scope

`id character varying(36)!, name character varying(255), realm_id character varying(36), description character varying(255), protocol character varying(255)`

```sql
-- pk_cli_template
PRIMARY KEY (id)
-- uk_cli_scope
UNIQUE (realm_id, name)
CREATE INDEX idx_realm_clscope ON public.client_scope USING btree (realm_id);
CREATE UNIQUE INDEX pk_cli_template ON public.client_scope USING btree (id);
CREATE UNIQUE INDEX uk_cli_scope ON public.client_scope USING btree (realm_id, name);
```

### client_scope_attributes

`scope_id character varying(36)!, value character varying(2048), name character varying(255)!`

```sql
-- fk_cl_scope_attr_scope
FOREIGN KEY (scope_id) REFERENCES client_scope(id)
-- pk_cl_tmpl_attr
PRIMARY KEY (scope_id, name)
CREATE INDEX idx_clscope_attrs ON public.client_scope_attributes USING btree (scope_id);
CREATE UNIQUE INDEX pk_cl_tmpl_attr ON public.client_scope_attributes USING btree (scope_id, name);
```

### client_scope_client

`client_id character varying(255)!, scope_id character varying(255)!, default_scope boolean!`

```sql
-- c_cli_scope_bind
PRIMARY KEY (client_id, scope_id)
CREATE INDEX idx_cl_clscope ON public.client_scope_client USING btree (scope_id);
CREATE INDEX idx_clscope_cl ON public.client_scope_client USING btree (client_id);
CREATE UNIQUE INDEX c_cli_scope_bind ON public.client_scope_client USING btree (client_id, scope_id);
```

### client_scope_role_mapping

`scope_id character varying(36)!, role_id character varying(36)!`

```sql
-- fk_cl_scope_rm_scope
FOREIGN KEY (scope_id) REFERENCES client_scope(id)
-- pk_template_scope
PRIMARY KEY (scope_id, role_id)
CREATE INDEX idx_clscope_role ON public.client_scope_role_mapping USING btree (scope_id);
CREATE INDEX idx_role_clscope ON public.client_scope_role_mapping USING btree (role_id);
CREATE UNIQUE INDEX pk_template_scope ON public.client_scope_role_mapping USING btree (scope_id, role_id);
```

### cluster_event

`id character varying(36)!, target_cluster character varying(200)!, sender_cluster character varying(200)!, event_data oid!, created_at bigint!`

```sql
-- pk_cluster_event
PRIMARY KEY (id, target_cluster)
CREATE INDEX idx_cluster_event_target ON public.cluster_event USING btree (target_cluster, created_at);
CREATE UNIQUE INDEX pk_cluster_event ON public.cluster_event USING btree (id, target_cluster);
```

### component

`id character varying(36)!, name character varying(255), parent_id character varying(36), provider_id character varying(36), provider_type character varying(255), realm_id character varying(36), sub_type character varying(255)`

```sql
-- constr_component_pk
PRIMARY KEY (id)
-- fk_component_realm
FOREIGN KEY (realm_id) REFERENCES realm(id)
CREATE INDEX idx_component_provider_type ON public.component USING btree (provider_type);
CREATE INDEX idx_component_realm ON public.component USING btree (realm_id);
CREATE UNIQUE INDEX constr_component_pk ON public.component USING btree (id);
```

### component_config

`id character varying(36)!, component_id character varying(36)!, name character varying(255)!, value text`

```sql
-- constr_component_config_pk
PRIMARY KEY (id)
-- fk_component_config
FOREIGN KEY (component_id) REFERENCES component(id)
CREATE INDEX idx_compo_config_compo ON public.component_config USING btree (component_id);
CREATE UNIQUE INDEX constr_component_config_pk ON public.component_config USING btree (id);
```

### composite_role

`composite character varying(36)!, child_role character varying(36)!`

```sql
-- constraint_composite_role
PRIMARY KEY (composite, child_role)
-- fk_a63wvekftu8jo1pnj81e7mce2
FOREIGN KEY (composite) REFERENCES keycloak_role(id)
-- fk_gr7thllb9lu8q4vqa4524jjy8
FOREIGN KEY (child_role) REFERENCES keycloak_role(id)
CREATE INDEX idx_composite ON public.composite_role USING btree (composite);
CREATE INDEX idx_composite_child ON public.composite_role USING btree (child_role);
CREATE UNIQUE INDEX constraint_composite_role ON public.composite_role USING btree (composite, child_role);
```

### credential

`id character varying(36)!, salt bytea, type character varying(255), user_id character varying(36), created_date bigint, user_label character varying(255), secret_data text, credential_data text, priority integer, version integer`

```sql
-- constraint_f
PRIMARY KEY (id)
-- fk_pfyr0glasqyl0dei3kl69r6v0
FOREIGN KEY (user_id) REFERENCES user_entity(id)
CREATE INDEX idx_user_credential ON public.credential USING btree (user_id);
CREATE UNIQUE INDEX constraint_f ON public.credential USING btree (id);
```

### databasechangelog

`id character varying(255)!, author character varying(255)!, filename character varying(255)!, dateexecuted timestamp without time zone!, orderexecuted integer!, exectype character varying(10)!, md5sum character varying(35), description character varying(255), comments character varying(255), tag character varying(255), liquibase character varying(20), contexts character varying(255), labels character varying(255), deployment_id character varying(10)`

```sql
```

### databasechangeloglock

`id integer!, locked boolean!, lockgranted timestamp without time zone, lockedby character varying(255)`

```sql
-- databasechangeloglock_pkey
PRIMARY KEY (id)
CREATE UNIQUE INDEX databasechangeloglock_pkey ON public.databasechangeloglock USING btree (id);
```

### default_client_scope

`realm_id character varying(36)!, scope_id character varying(36)!, default_scope boolean!`

```sql
-- fk_r_def_cli_scope_realm
FOREIGN KEY (realm_id) REFERENCES realm(id)
-- r_def_cli_scope_bind
PRIMARY KEY (realm_id, scope_id)
CREATE INDEX idx_defcls_realm ON public.default_client_scope USING btree (realm_id);
CREATE INDEX idx_defcls_scope ON public.default_client_scope USING btree (scope_id);
CREATE UNIQUE INDEX r_def_cli_scope_bind ON public.default_client_scope USING btree (realm_id, scope_id);
```

### event_entity

`id character varying(36)!, client_id character varying(255), details_json character varying(2550), error character varying(255), ip_address character varying(255), realm_id character varying(255), session_id character varying(255), event_time bigint, type character varying(255), user_id character varying(255), details_json_long_value text`

```sql
-- constraint_4
PRIMARY KEY (id)
CREATE INDEX idx_event_entity_user_id_type ON public.event_entity USING btree (user_id, type, event_time);
CREATE INDEX idx_event_time ON public.event_entity USING btree (realm_id, event_time);
CREATE UNIQUE INDEX constraint_4 ON public.event_entity USING btree (id);
```

### fed_issued_ver_credential

`id character varying(36)!, user_id character varying(255)!, realm_id character varying(36)!, storage_provider_id character varying(36)!, ver_credential_id character varying(36)!, issued_at bigint!, expires_at bigint, client_id character varying(36), revision character varying(36)!`

```sql
-- fk_fed_issued_vc_ver_cred
FOREIGN KEY (ver_credential_id) REFERENCES fed_user_ver_credential(id)
-- pk_fed_issued_ver_credential
PRIMARY KEY (id)
CREATE INDEX idx_fed_issued_vc_cred_id ON public.fed_issued_ver_credential USING btree (ver_credential_id);
CREATE INDEX idx_fed_issued_vc_expires ON public.fed_issued_ver_credential USING btree (expires_at);
CREATE INDEX idx_fed_issued_vc_storage ON public.fed_issued_ver_credential USING btree (storage_provider_id);
CREATE INDEX idx_fed_issued_vc_user ON public.fed_issued_ver_credential USING btree (user_id, realm_id, issued_at);
CREATE UNIQUE INDEX pk_fed_issued_ver_credential ON public.fed_issued_ver_credential USING btree (id);
```

### fed_user_attribute

`id character varying(36)!, name character varying(255)!, user_id character varying(255)!, realm_id character varying(36)!, storage_provider_id character varying(36), value character varying(2024), long_value_hash bytea, long_value_hash_lower_case bytea, long_value text`

```sql
-- constr_fed_user_attr_pk
PRIMARY KEY (id)
CREATE INDEX fed_user_attr_long_values ON public.fed_user_attribute USING btree (long_value_hash, name);
CREATE INDEX fed_user_attr_long_values_lower_case ON public.fed_user_attribute USING btree (long_value_hash_lower_case, name);
CREATE INDEX idx_fu_attribute ON public.fed_user_attribute USING btree (user_id, realm_id, name);
CREATE UNIQUE INDEX constr_fed_user_attr_pk ON public.fed_user_attribute USING btree (id);
```

### fed_user_consent

`id character varying(36)!, client_id character varying(255), user_id character varying(255)!, realm_id character varying(36)!, storage_provider_id character varying(36), created_date bigint, last_updated_date bigint, client_storage_provider character varying(36), external_client_id character varying(255)`

```sql
-- constr_fed_user_consent_pk
PRIMARY KEY (id)
CREATE INDEX idx_fu_cnsnt_ext ON public.fed_user_consent USING btree (user_id, client_storage_provider, external_client_id);
CREATE INDEX idx_fu_consent ON public.fed_user_consent USING btree (user_id, client_id);
CREATE INDEX idx_fu_consent_ru ON public.fed_user_consent USING btree (realm_id, user_id);
CREATE UNIQUE INDEX constr_fed_user_consent_pk ON public.fed_user_consent USING btree (id);
```

### fed_user_consent_cl_scope

`user_consent_id character varying(36)!, scope_id character varying(36)!, parameter character varying(255)!`

```sql
-- constraint_fgrntcsnt_clsc_pm
PRIMARY KEY (user_consent_id, scope_id, parameter)
CREATE UNIQUE INDEX constraint_fgrntcsnt_clsc_pm ON public.fed_user_consent_cl_scope USING btree (user_consent_id, scope_id, parameter);
```

### fed_user_credential

`id character varying(36)!, salt bytea, type character varying(255), created_date bigint, user_id character varying(255)!, realm_id character varying(36)!, storage_provider_id character varying(36), user_label character varying(255), secret_data text, credential_data text, priority integer`

```sql
-- constr_fed_user_cred_pk
PRIMARY KEY (id)
CREATE INDEX idx_fu_credential ON public.fed_user_credential USING btree (user_id, type);
CREATE INDEX idx_fu_credential_ru ON public.fed_user_credential USING btree (realm_id, user_id);
CREATE UNIQUE INDEX constr_fed_user_cred_pk ON public.fed_user_credential USING btree (id);
```

### fed_user_group_membership

`group_id character varying(36)!, user_id character varying(255)!, realm_id character varying(36)!, storage_provider_id character varying(36)`

```sql
-- constr_fed_user_group
PRIMARY KEY (group_id, user_id)
CREATE INDEX idx_fu_group_membership ON public.fed_user_group_membership USING btree (user_id, group_id);
CREATE INDEX idx_fu_group_membership_ru ON public.fed_user_group_membership USING btree (realm_id, user_id);
CREATE UNIQUE INDEX constr_fed_user_group ON public.fed_user_group_membership USING btree (group_id, user_id);
```

### fed_user_required_action

`required_action character varying(255)!, user_id character varying(255)!, realm_id character varying(36)!, storage_provider_id character varying(36)`

```sql
-- constr_fed_required_action
PRIMARY KEY (required_action, user_id)
CREATE INDEX idx_fu_required_action ON public.fed_user_required_action USING btree (user_id, required_action);
CREATE INDEX idx_fu_required_action_ru ON public.fed_user_required_action USING btree (realm_id, user_id);
CREATE UNIQUE INDEX constr_fed_required_action ON public.fed_user_required_action USING btree (required_action, user_id);
```

### fed_user_role_mapping

`role_id character varying(36)!, user_id character varying(255)!, realm_id character varying(36)!, storage_provider_id character varying(36)`

```sql
-- constr_fed_user_role
PRIMARY KEY (role_id, user_id)
CREATE INDEX idx_fu_role_mapping ON public.fed_user_role_mapping USING btree (user_id, role_id);
CREATE INDEX idx_fu_role_mapping_ru ON public.fed_user_role_mapping USING btree (realm_id, user_id);
CREATE UNIQUE INDEX constr_fed_user_role ON public.fed_user_role_mapping USING btree (role_id, user_id);
```

### fed_user_ver_credential

`id character varying(36)!, user_id character varying(255)!, realm_id character varying(36)!, storage_provider_id character varying(36), client_scope_id character varying(36)!, revision character varying(36)!, user_attributes text, created_date bigint, updated_date bigint, version integer!`

```sql
-- pk_fed_user_ver_credential
PRIMARY KEY (id)
-- uk_fed_user_vc
UNIQUE (user_id, client_scope_id)
CREATE INDEX idx_fed_user_vc_realm_user ON public.fed_user_ver_credential USING btree (realm_id, user_id);
CREATE UNIQUE INDEX pk_fed_user_ver_credential ON public.fed_user_ver_credential USING btree (id);
CREATE UNIQUE INDEX uk_fed_user_vc ON public.fed_user_ver_credential USING btree (user_id, client_scope_id);
```

### federated_identity

`identity_provider character varying(255)!, realm_id character varying(36), federated_user_id character varying(255), federated_username character varying(255), token text, user_id character varying(36)!`

```sql
-- constraint_40
PRIMARY KEY (identity_provider, user_id)
-- fk404288b92ef007a6
FOREIGN KEY (user_id) REFERENCES user_entity(id)
CREATE INDEX idx_fedidentity_feduser ON public.federated_identity USING btree (federated_user_id);
CREATE INDEX idx_fedidentity_user ON public.federated_identity USING btree (user_id);
CREATE UNIQUE INDEX constraint_40 ON public.federated_identity USING btree (identity_provider, user_id);
```

### federated_user

`id character varying(255)!, storage_provider_id character varying(255), realm_id character varying(36)!`

```sql
-- constr_federated_user
PRIMARY KEY (id)
CREATE UNIQUE INDEX constr_federated_user ON public.federated_user USING btree (id);
```

### group_attribute

`id character varying(36)!, name character varying(255)!, value character varying(255), group_id character varying(36)!`

```sql
-- constraint_group_attribute_pk
PRIMARY KEY (id)
-- fk_group_attribute_group
FOREIGN KEY (group_id) REFERENCES keycloak_group(id)
CREATE INDEX idx_group_att_by_name_value ON public.group_attribute USING btree (name, ((value)::character varying(250)));
CREATE INDEX idx_group_attr_group ON public.group_attribute USING btree (group_id);
CREATE UNIQUE INDEX constraint_group_attribute_pk ON public.group_attribute USING btree (id);
```

### group_role_mapping

`role_id character varying(36)!, group_id character varying(36)!`

```sql
-- constraint_group_role
PRIMARY KEY (role_id, group_id)
-- fk_group_role_group
FOREIGN KEY (group_id) REFERENCES keycloak_group(id)
CREATE INDEX idx_group_role_mapp_group ON public.group_role_mapping USING btree (group_id);
CREATE UNIQUE INDEX constraint_group_role ON public.group_role_mapping USING btree (role_id, group_id);
```

### identity_provider

`internal_id character varying(36)!, enabled boolean!, provider_alias character varying(255), provider_id character varying(255), store_token boolean, authenticate_by_default boolean, realm_id character varying(36), add_token_role boolean, trust_email boolean, first_broker_login_flow_id character varying(36), post_broker_login_flow_id character varying(36), provider_display_name character varying(255), link_only boolean, hide_on_login boolean`

```sql
-- constraint_2b
PRIMARY KEY (internal_id)
-- fk2b4ebc52ae5c3b34
FOREIGN KEY (realm_id) REFERENCES realm(id)
-- uk_2daelwnibji49avxsrtuf6xj33
UNIQUE (provider_alias, realm_id)
CREATE INDEX idx_ident_prov_realm ON public.identity_provider USING btree (realm_id);
CREATE INDEX idx_idp_for_login ON public.identity_provider USING btree (realm_id, enabled, link_only, hide_on_login);
CREATE UNIQUE INDEX constraint_2b ON public.identity_provider USING btree (internal_id);
CREATE UNIQUE INDEX uk_2daelwnibji49avxsrtuf6xj33 ON public.identity_provider USING btree (provider_alias, realm_id);
```

### identity_provider_config

`identity_provider_id character varying(36)!, value text, name character varying(255)!`

```sql
-- constraint_d
PRIMARY KEY (identity_provider_id, name)
-- fkdc4897cf864c4e43
FOREIGN KEY (identity_provider_id) REFERENCES identity_provider(internal_id)
CREATE UNIQUE INDEX constraint_d ON public.identity_provider_config USING btree (identity_provider_id, name);
```

### identity_provider_mapper

`id character varying(36)!, name character varying(255)!, idp_alias character varying(255)!, idp_mapper_name character varying(255)!, realm_id character varying(36)!`

```sql
-- constraint_idpm
PRIMARY KEY (id)
-- fk_idpm_realm
FOREIGN KEY (realm_id) REFERENCES realm(id)
CREATE INDEX idx_id_prov_mapp_realm ON public.identity_provider_mapper USING btree (realm_id);
CREATE UNIQUE INDEX constraint_idpm ON public.identity_provider_mapper USING btree (id);
```

### idp_mapper_config

`idp_mapper_id character varying(36)!, value text, name character varying(255)!`

```sql
-- constraint_idpmconfig
PRIMARY KEY (idp_mapper_id, name)
-- fk_idpmconfig
FOREIGN KEY (idp_mapper_id) REFERENCES identity_provider_mapper(id)
CREATE UNIQUE INDEX constraint_idpmconfig ON public.idp_mapper_config USING btree (idp_mapper_id, name);
```

### issued_ver_credential

`id character varying(36)!, user_id character varying(36)!, ver_credential_id character varying(36)!, issued_at bigint!, expires_at bigint, client_id character varying(36), revision character varying(36)!`

```sql
-- fk_issued_ver_credential_user
FOREIGN KEY (user_id) REFERENCES user_entity(id)
-- fk_issued_ver_credential_vc
FOREIGN KEY (ver_credential_id) REFERENCES user_ver_credential(id)
-- pk_issued_ver_credential
PRIMARY KEY (id)
CREATE INDEX idx_issued_ver_credential_expires_at ON public.issued_ver_credential USING btree (expires_at);
CREATE INDEX idx_issued_ver_credential_user ON public.issued_ver_credential USING btree (user_id, issued_at);
CREATE INDEX idx_issued_ver_credential_vc ON public.issued_ver_credential USING btree (ver_credential_id);
CREATE UNIQUE INDEX pk_issued_ver_credential ON public.issued_ver_credential USING btree (id);
```

### jgroups_ping

`address character varying(200)!, name character varying(200), cluster_name character varying(200)!, ip character varying(200)!, coord boolean, last_update bigint, coordinated_by character varying(200)`

```sql
-- constraint_jgroups_ping
PRIMARY KEY (address)
CREATE UNIQUE INDEX constraint_jgroups_ping ON public.jgroups_ping USING btree (address);
```

### keycloak_group

`id character varying(36)!, name character varying(255), parent_group character varying(36)!, realm_id character varying(36), type integer!, description character varying(255), org_id character varying(255), created_timestamp bigint, last_modified_timestamp bigint`

```sql
-- constraint_group
PRIMARY KEY (id)
-- fk_group_organization
FOREIGN KEY (org_id) REFERENCES org(id)
-- sibling_names
UNIQUE (realm_id, parent_group, name)
CREATE INDEX idx_group_org_id ON public.keycloak_group USING btree (org_id);
CREATE UNIQUE INDEX constraint_group ON public.keycloak_group USING btree (id);
CREATE UNIQUE INDEX sibling_names ON public.keycloak_group USING btree (realm_id, parent_group, name);
```

### keycloak_role

`id character varying(36)!, client_realm_constraint character varying(255), client_role boolean!, description character varying(255), name character varying(255), realm_id character varying(255), client character varying(36), realm character varying(36)`

```sql
-- UK_J3RWUVD56ONTGSUHOGM184WW2-2
UNIQUE (name, client_realm_constraint)
-- constraint_a
PRIMARY KEY (id)
-- fk_6vyqfe4cn4wlq8r6kt5vdsj5c
FOREIGN KEY (realm) REFERENCES realm(id)
CREATE INDEX idx_keycloak_role_client ON public.keycloak_role USING btree (client);
CREATE INDEX idx_keycloak_role_realm ON public.keycloak_role USING btree (realm);
CREATE UNIQUE INDEX "UK_J3RWUVD56ONTGSUHOGM184WW2-2" ON public.keycloak_role USING btree (name, client_realm_constraint);
CREATE UNIQUE INDEX constraint_a ON public.keycloak_role USING btree (id);
```

### login_failure

`realm_id character varying(36)!, user_id character varying(255)!, failed_login_not_before bigint, num_failures integer, num_temporary_lockouts integer, last_failure bigint, last_ip_failure character varying(255), num_secondary_auth_failures integer`

```sql
-- pk_login_failure
PRIMARY KEY (realm_id, user_id)
CREATE INDEX idx_login_failure_expire ON public.login_failure USING btree (last_failure);
CREATE UNIQUE INDEX pk_login_failure ON public.login_failure USING btree (realm_id, user_id);
```

### migration_model

`id character varying(36)!, version character varying(36), update_time bigint!`

```sql
-- constraint_migmod
PRIMARY KEY (id)
-- uk_migration_update_time
UNIQUE (update_time)
-- uk_migration_version
UNIQUE (version)
CREATE INDEX idx_update_time ON public.migration_model USING btree (update_time);
CREATE UNIQUE INDEX constraint_migmod ON public.migration_model USING btree (id);
CREATE UNIQUE INDEX uk_migration_update_time ON public.migration_model USING btree (update_time);
CREATE UNIQUE INDEX uk_migration_version ON public.migration_model USING btree (version);
```

### offline_client_session

`user_session_id character varying(36)!, client_id character varying(255)!, offline_flag character varying(4)!, timestamp integer, data text, client_storage_provider character varying(36)!, external_client_id character varying(255)!, version integer, realm_id character varying(36)`

```sql
-- constraint_offl_cl_ses_pk3
PRIMARY KEY (user_session_id, client_id, client_storage_provider, external_client_id, offline_flag)
CREATE INDEX idx_offline_css_by_client ON public.offline_client_session USING btree (client_id, offline_flag) WHERE ((client_id)::text <> 'external'::text);
CREATE INDEX idx_offline_css_by_client_and_realm ON public.offline_client_session USING btree (realm_id, offline_flag, client_id, client_storage_provider, external_client_id);
CREATE INDEX idx_offline_css_by_client_storage_provider ON public.offline_client_session USING btree (client_storage_provider, external_client_id, offline_flag) WHERE ((client_storage_provider)::text <> 'internal'::text);
CREATE UNIQUE INDEX constraint_offl_cl_ses_pk3 ON public.offline_client_session USING btree (user_session_id, client_id, client_storage_provider, external_client_id, offline_flag);
```

### offline_user_session

`user_session_id character varying(36)!, user_id character varying(255)!, realm_id character varying(36)!, created_on integer!, offline_flag character varying(4)!, data text, last_session_refresh integer!, broker_session_id character varying(1024), version integer, remember_me boolean, session_bucket smallint!, last_session_refresh_coarse bigint!`

```sql
-- constraint_offl_us_ses_pk2
PRIMARY KEY (user_session_id, offline_flag)
CREATE INDEX idx_offline_uss_by_broker_session_id ON public.offline_user_session USING btree (broker_session_id, realm_id) WHERE (broker_session_id IS NOT NULL);
CREATE INDEX idx_offline_uss_by_user ON public.offline_user_session USING btree (user_id, realm_id, offline_flag);
CREATE INDEX idx_user_session_expiration_created ON public.offline_user_session USING btree (realm_id, offline_flag, remember_me, session_bucket, created_on);
CREATE INDEX idx_user_session_expiration_last_refresh ON public.offline_user_session USING btree (realm_id, offline_flag, remember_me, session_bucket, last_session_refresh_coarse);
CREATE UNIQUE INDEX constraint_offl_us_ses_pk2 ON public.offline_user_session USING btree (user_session_id, offline_flag);
```

### org

`id character varying(255)!, enabled boolean!, realm_id character varying(255)!, group_id character varying(255)!, name character varying(255)!, description character varying(4000), alias character varying(255)!, redirect_url character varying(2048)`

```sql
-- ORG_pkey
PRIMARY KEY (id)
-- uk_org_alias
UNIQUE (realm_id, alias)
-- uk_org_group
UNIQUE (group_id)
-- uk_org_name
UNIQUE (realm_id, name)
CREATE UNIQUE INDEX "ORG_pkey" ON public.org USING btree (id);
CREATE UNIQUE INDEX uk_org_alias ON public.org USING btree (realm_id, alias);
CREATE UNIQUE INDEX uk_org_group ON public.org USING btree (group_id);
CREATE UNIQUE INDEX uk_org_name ON public.org USING btree (realm_id, name);
```

### org_domain

`id character varying(36)!, name character varying(255)!, verified boolean!, org_id character varying(255)!, realm_id character varying(255)!, idp_id character varying(36), auto_redirect boolean!`

```sql
-- ORG_DOMAIN_pkey
PRIMARY KEY (id, name)
-- fk_org_domain_idp
FOREIGN KEY (idp_id) REFERENCES identity_provider(internal_id) ON DELETE SET NULL
-- fk_org_domain_org
FOREIGN KEY (org_id) REFERENCES org(id) ON DELETE CASCADE
-- uk_org_domain_realm_name
UNIQUE (realm_id, name)
CREATE INDEX idx_org_domain_idp_id ON public.org_domain USING btree (idp_id);
CREATE INDEX idx_org_domain_org_id ON public.org_domain USING btree (org_id);
CREATE INDEX idx_org_domain_realm ON public.org_domain USING btree (realm_id);
CREATE UNIQUE INDEX "ORG_DOMAIN_pkey" ON public.org_domain USING btree (id, name);
CREATE UNIQUE INDEX uk_org_domain_realm_name ON public.org_domain USING btree (realm_id, name);
```

### org_identity_provider

`organization_id character varying(255)!, identity_provider_id character varying(36)!, auto_membership boolean!, membership_type character varying(255)`

```sql
-- fk_org_idp_idp
FOREIGN KEY (identity_provider_id) REFERENCES identity_provider(internal_id) ON DELETE CASCADE
-- fk_org_idp_org
FOREIGN KEY (organization_id) REFERENCES org(id) ON DELETE CASCADE
-- pk_org_idp
PRIMARY KEY (organization_id, identity_provider_id)
CREATE INDEX idx_org_idp_idp_id ON public.org_identity_provider USING btree (identity_provider_id);
CREATE INDEX idx_org_idp_org_id ON public.org_identity_provider USING btree (organization_id);
CREATE UNIQUE INDEX pk_org_idp ON public.org_identity_provider USING btree (organization_id, identity_provider_id);
```

### org_invitation

`id character varying(36)!, organization_id character varying(255)!, email character varying(255)!, first_name character varying(255), last_name character varying(255), created_at integer!, expires_at integer, invite_link character varying(2048)`

```sql
-- constraint_org_invitation
PRIMARY KEY (id)
-- fk_org_invitation_org
FOREIGN KEY (organization_id) REFERENCES org(id) ON DELETE CASCADE
-- uk_org_invitation_email
UNIQUE (organization_id, email)
CREATE INDEX idx_org_invitation_email ON public.org_invitation USING btree (email);
CREATE INDEX idx_org_invitation_expires ON public.org_invitation USING btree (expires_at);
CREATE INDEX idx_org_invitation_org_id ON public.org_invitation USING btree (organization_id);
CREATE UNIQUE INDEX constraint_org_invitation ON public.org_invitation USING btree (id);
CREATE UNIQUE INDEX uk_org_invitation_email ON public.org_invitation USING btree (organization_id, email);
```

### outbox_entry

`id character varying(36)!, entry_kind character varying(64)!, realm_id character varying(36)!, owner_id character varying(64)!, container_id character varying(64), correlation_id character varying(255)!, entry_type character varying(256)!, payload text!, metadata text, status character varying(16)!, attempts integer!, next_attempt_at timestamp without time zone!, last_error character varying(2048), created_at timestamp without time zone!, delivered_at timestamp without time zone`

```sql
-- pk_outbox_entry
PRIMARY KEY (id)
-- uc_outbox_kind_owner_correlation
UNIQUE (entry_kind, owner_id, correlation_id)
CREATE INDEX idx_outbox_container ON public.outbox_entry USING btree (entry_kind, owner_id, container_id);
CREATE INDEX idx_outbox_drain ON public.outbox_entry USING btree (entry_kind, status, next_attempt_at);
CREATE INDEX idx_outbox_owner ON public.outbox_entry USING btree (entry_kind, owner_id, status);
CREATE INDEX idx_outbox_realm ON public.outbox_entry USING btree (entry_kind, realm_id, status);
CREATE UNIQUE INDEX pk_outbox_entry ON public.outbox_entry USING btree (id);
CREATE UNIQUE INDEX uc_outbox_kind_owner_correlation ON public.outbox_entry USING btree (entry_kind, owner_id, correlation_id);
```

### policy_config

`policy_id character varying(36)!, name character varying(255)!, value text`

```sql
-- constraint_dpc
PRIMARY KEY (policy_id, name)
-- fkdc34197cf864c4e43
FOREIGN KEY (policy_id) REFERENCES resource_server_policy(id)
CREATE UNIQUE INDEX constraint_dpc ON public.policy_config USING btree (policy_id, name);
```

### protocol_mapper

`id character varying(36)!, name character varying(255)!, protocol character varying(255)!, protocol_mapper_name character varying(255)!, client_id character varying(36), client_scope_id character varying(36)`

```sql
-- constraint_pcm
PRIMARY KEY (id)
-- fk_cli_scope_mapper
FOREIGN KEY (client_scope_id) REFERENCES client_scope(id)
-- fk_pcm_realm
FOREIGN KEY (client_id) REFERENCES client(id)
CREATE INDEX idx_clscope_protmap ON public.protocol_mapper USING btree (client_scope_id);
CREATE INDEX idx_protocol_mapper_client ON public.protocol_mapper USING btree (client_id);
CREATE UNIQUE INDEX constraint_pcm ON public.protocol_mapper USING btree (id);
```

### protocol_mapper_config

`protocol_mapper_id character varying(36)!, value text, name character varying(255)!`

```sql
-- constraint_pmconfig
PRIMARY KEY (protocol_mapper_id, name)
-- fk_pmconfig
FOREIGN KEY (protocol_mapper_id) REFERENCES protocol_mapper(id)
CREATE UNIQUE INDEX constraint_pmconfig ON public.protocol_mapper_config USING btree (protocol_mapper_id, name);
```

### realm

`id character varying(36)!, access_code_lifespan integer, user_action_lifespan integer, access_token_lifespan integer, account_theme character varying(255), admin_theme character varying(255), email_theme character varying(255), enabled boolean!, events_enabled boolean!, events_expiration bigint, login_theme character varying(255), name character varying(255), not_before integer, password_policy character varying(2550), registration_allowed boolean!, remember_me boolean!, reset_password_allowed boolean!, social boolean!, ssl_required character varying(255), sso_idle_timeout integer, sso_max_lifespan integer, update_profile_on_soc_login boolean!, verify_email boolean!, master_admin_client character varying(36), login_lifespan integer, internationalization_enabled boolean!, default_locale character varying(255), reg_email_as_username boolean!, admin_events_enabled boolean!, admin_events_details_enabled boolean!, edit_username_allowed boolean!, otp_policy_counter integer, otp_policy_window integer, otp_policy_period integer, otp_policy_digits integer, otp_policy_alg character varying(36), otp_policy_type character varying(36), browser_flow character varying(36), registration_flow character varying(36), direct_grant_flow character varying(36), reset_credentials_flow character varying(36), client_auth_flow character varying(36), offline_session_idle_timeout integer, revoke_refresh_token boolean!, access_token_life_implicit integer, login_with_email_allowed boolean!, duplicate_emails_allowed boolean!, docker_auth_flow character varying(36), refresh_token_max_reuse integer, allow_user_managed_access boolean!, sso_max_lifespan_remember_me integer!, sso_idle_timeout_remember_me integer!, default_role character varying(255), display_name character varying(255)`

```sql
-- constraint_4a
PRIMARY KEY (id)
-- uk_orvsdmla56612eaefiq6wl5oi
UNIQUE (name)
CREATE INDEX idx_realm_master_adm_cli ON public.realm USING btree (master_admin_client);
CREATE UNIQUE INDEX constraint_4a ON public.realm USING btree (id);
CREATE UNIQUE INDEX uk_orvsdmla56612eaefiq6wl5oi ON public.realm USING btree (name);
```

### realm_attribute

`name character varying(255)!, realm_id character varying(36)!, value text`

```sql
-- constraint_9
PRIMARY KEY (name, realm_id)
-- fk_8shxd6l3e9atqukacxgpffptw
FOREIGN KEY (realm_id) REFERENCES realm(id)
CREATE INDEX idx_realm_attr_realm ON public.realm_attribute USING btree (realm_id);
CREATE UNIQUE INDEX constraint_9 ON public.realm_attribute USING btree (name, realm_id);
```

### realm_default_groups

`realm_id character varying(36)!, group_id character varying(36)!`

```sql
-- con_group_id_def_groups
UNIQUE (group_id)
-- constr_realm_default_groups
PRIMARY KEY (realm_id, group_id)
-- fk_def_groups_realm
FOREIGN KEY (realm_id) REFERENCES realm(id)
CREATE INDEX idx_realm_def_grp_realm ON public.realm_default_groups USING btree (realm_id);
CREATE UNIQUE INDEX con_group_id_def_groups ON public.realm_default_groups USING btree (group_id);
CREATE UNIQUE INDEX constr_realm_default_groups ON public.realm_default_groups USING btree (realm_id, group_id);
```

### realm_enabled_event_types

`realm_id character varying(36)!, value character varying(255)!`

```sql
-- constr_realm_enabl_event_types
PRIMARY KEY (realm_id, value)
-- fk_h846o4h0w8epx5nwedrf5y69j
FOREIGN KEY (realm_id) REFERENCES realm(id)
CREATE INDEX idx_realm_evt_types_realm ON public.realm_enabled_event_types USING btree (realm_id);
CREATE UNIQUE INDEX constr_realm_enabl_event_types ON public.realm_enabled_event_types USING btree (realm_id, value);
```

### realm_events_listeners

`realm_id character varying(36)!, value character varying(255)!`

```sql
-- constr_realm_events_listeners
PRIMARY KEY (realm_id, value)
-- fk_h846o4h0w8epx5nxev9f5y69j
FOREIGN KEY (realm_id) REFERENCES realm(id)
CREATE INDEX idx_realm_evt_list_realm ON public.realm_events_listeners USING btree (realm_id);
CREATE UNIQUE INDEX constr_realm_events_listeners ON public.realm_events_listeners USING btree (realm_id, value);
```

### realm_localizations

`realm_id character varying(255)!, locale character varying(255)!, texts text!`

```sql
-- realm_localizations_pkey
PRIMARY KEY (realm_id, locale)
CREATE UNIQUE INDEX realm_localizations_pkey ON public.realm_localizations USING btree (realm_id, locale);
```

### realm_required_credential

`type character varying(255)!, form_label character varying(255), input boolean!, secret boolean!, realm_id character varying(36)!`

```sql
-- constraint_92
PRIMARY KEY (realm_id, type)
-- fk_5hg65lybevavkqfki3kponh9v
FOREIGN KEY (realm_id) REFERENCES realm(id)
CREATE UNIQUE INDEX constraint_92 ON public.realm_required_credential USING btree (realm_id, type);
```

### realm_smtp_config

`realm_id character varying(36)!, value character varying(255), name character varying(255)!`

```sql
-- constraint_e
PRIMARY KEY (realm_id, name)
-- fk_70ej8xdxgxd0b9hh6180irr0o
FOREIGN KEY (realm_id) REFERENCES realm(id)
CREATE UNIQUE INDEX constraint_e ON public.realm_smtp_config USING btree (realm_id, name);
```

### realm_supported_locales

`realm_id character varying(36)!, value character varying(255)!`

```sql
-- constr_realm_supported_locales
PRIMARY KEY (realm_id, value)
-- fk_supported_locales_realm
FOREIGN KEY (realm_id) REFERENCES realm(id)
CREATE INDEX idx_realm_supp_local_realm ON public.realm_supported_locales USING btree (realm_id);
CREATE UNIQUE INDEX constr_realm_supported_locales ON public.realm_supported_locales USING btree (realm_id, value);
```

### redirect_uris

`client_id character varying(36)!, value character varying(255)!`

```sql
-- constraint_redirect_uris
PRIMARY KEY (client_id, value)
-- fk_1burs8pb4ouj97h5wuppahv9f
FOREIGN KEY (client_id) REFERENCES client(id)
CREATE INDEX idx_redir_uri_client ON public.redirect_uris USING btree (client_id);
CREATE UNIQUE INDEX constraint_redirect_uris ON public.redirect_uris USING btree (client_id, value);
```

### required_action_config

`required_action_id character varying(36)!, value text, name character varying(255)!`

```sql
-- constraint_req_act_cfg_pk
PRIMARY KEY (required_action_id, name)
CREATE UNIQUE INDEX constraint_req_act_cfg_pk ON public.required_action_config USING btree (required_action_id, name);
```

### required_action_provider

`id character varying(36)!, alias character varying(255), name character varying(255), realm_id character varying(36), enabled boolean!, default_action boolean!, provider_id character varying(255), priority integer`

```sql
-- constraint_req_act_prv_pk
PRIMARY KEY (id)
-- fk_req_act_realm
FOREIGN KEY (realm_id) REFERENCES realm(id)
CREATE INDEX idx_req_act_prov_realm ON public.required_action_provider USING btree (realm_id);
CREATE UNIQUE INDEX constraint_req_act_prv_pk ON public.required_action_provider USING btree (id);
```

### resource_attribute

`id character varying(36)!, name character varying(255)!, value character varying(255), resource_id character varying(36)!`

```sql
-- fk_5hrm2vlf9ql5fu022kqepovbr
FOREIGN KEY (resource_id) REFERENCES resource_server_resource(id)
-- res_attr_pk
PRIMARY KEY (id)
CREATE UNIQUE INDEX res_attr_pk ON public.resource_attribute USING btree (id);
```

### resource_policy

`resource_id character varying(36)!, policy_id character varying(36)!`

```sql
-- constraint_farsrpp
PRIMARY KEY (resource_id, policy_id)
-- fk_frsrpos53xcx4wnkog82ssrfy
FOREIGN KEY (resource_id) REFERENCES resource_server_resource(id)
-- fk_frsrpp213xcx4wnkog82ssrfy
FOREIGN KEY (policy_id) REFERENCES resource_server_policy(id)
CREATE INDEX idx_res_policy_policy ON public.resource_policy USING btree (policy_id);
CREATE UNIQUE INDEX constraint_farsrpp ON public.resource_policy USING btree (resource_id, policy_id);
```

### resource_scope

`resource_id character varying(36)!, scope_id character varying(36)!`

```sql
-- constraint_farsrsp
PRIMARY KEY (resource_id, scope_id)
-- fk_frsrpos13xcx4wnkog82ssrfy
FOREIGN KEY (resource_id) REFERENCES resource_server_resource(id)
-- fk_frsrps213xcx4wnkog82ssrfy
FOREIGN KEY (scope_id) REFERENCES resource_server_scope(id)
CREATE INDEX idx_res_scope_scope ON public.resource_scope USING btree (scope_id);
CREATE UNIQUE INDEX constraint_farsrsp ON public.resource_scope USING btree (resource_id, scope_id);
```

### resource_server

`id character varying(36)!, allow_rs_remote_mgmt boolean!, policy_enforce_mode smallint!, decision_strategy smallint!`

```sql
-- pk_resource_server
PRIMARY KEY (id)
CREATE UNIQUE INDEX pk_resource_server ON public.resource_server USING btree (id);
```

### resource_server_perm_ticket

`id character varying(36)!, owner character varying(255)!, requester character varying(255)!, created_timestamp bigint!, granted_timestamp bigint, resource_id character varying(36)!, scope_id character varying(36), resource_server_id character varying(36)!, policy_id character varying(36)`

```sql
-- constraint_fapmt
PRIMARY KEY (id)
-- fk_frsrho213xcx4wnkog82sspmt
FOREIGN KEY (resource_server_id) REFERENCES resource_server(id)
-- fk_frsrho213xcx4wnkog83sspmt
FOREIGN KEY (resource_id) REFERENCES resource_server_resource(id)
-- fk_frsrho213xcx4wnkog84sspmt
FOREIGN KEY (scope_id) REFERENCES resource_server_scope(id)
-- fk_frsrpo2128cx4wnkog82ssrfy
FOREIGN KEY (policy_id) REFERENCES resource_server_policy(id)
-- uk_frsr6t700s9v50bu18ws5pmt
UNIQUE (owner, requester, resource_server_id, resource_id, scope_id)
CREATE INDEX idx_perm_ticket_owner ON public.resource_server_perm_ticket USING btree (owner);
CREATE INDEX idx_perm_ticket_requester ON public.resource_server_perm_ticket USING btree (requester);
CREATE UNIQUE INDEX constraint_fapmt ON public.resource_server_perm_ticket USING btree (id);
CREATE UNIQUE INDEX uk_frsr6t700s9v50bu18ws5pmt ON public.resource_server_perm_ticket USING btree (owner, requester, resource_server_id, resource_id, scope_id);
```

### resource_server_policy

`id character varying(36)!, name character varying(255)!, description character varying(255), type character varying(255)!, decision_strategy smallint, logic smallint, resource_server_id character varying(36)!, owner character varying(255)`

```sql
-- constraint_farsrp
PRIMARY KEY (id)
-- fk_frsrpo213xcx4wnkog82ssrfy
FOREIGN KEY (resource_server_id) REFERENCES resource_server(id)
-- uk_frsrpt700s9v50bu18ws5ha6
UNIQUE (name, resource_server_id)
CREATE INDEX idx_res_serv_pol_res_serv ON public.resource_server_policy USING btree (resource_server_id);
CREATE UNIQUE INDEX constraint_farsrp ON public.resource_server_policy USING btree (id);
CREATE UNIQUE INDEX uk_frsrpt700s9v50bu18ws5ha6 ON public.resource_server_policy USING btree (name, resource_server_id);
```

### resource_server_resource

`id character varying(36)!, name character varying(255)!, type character varying(255), icon_uri character varying(255), owner character varying(255)!, resource_server_id character varying(36)!, owner_managed_access boolean!, display_name character varying(255)`

```sql
-- constraint_farsr
PRIMARY KEY (id)
-- fk_frsrho213xcx4wnkog82ssrfy
FOREIGN KEY (resource_server_id) REFERENCES resource_server(id)
-- uk_frsr6t700s9v50bu18ws5ha6
UNIQUE (name, owner, resource_server_id)
CREATE INDEX idx_res_srv_res_res_srv ON public.resource_server_resource USING btree (resource_server_id);
CREATE UNIQUE INDEX constraint_farsr ON public.resource_server_resource USING btree (id);
CREATE UNIQUE INDEX uk_frsr6t700s9v50bu18ws5ha6 ON public.resource_server_resource USING btree (name, owner, resource_server_id);
```

### resource_server_scope

`id character varying(36)!, name character varying(255)!, icon_uri character varying(255), resource_server_id character varying(36)!, display_name character varying(255)`

```sql
-- constraint_farsrs
PRIMARY KEY (id)
-- fk_frsrso213xcx4wnkog82ssrfy
FOREIGN KEY (resource_server_id) REFERENCES resource_server(id)
-- uk_frsrst700s9v50bu18ws5ha6
UNIQUE (name, resource_server_id)
CREATE INDEX idx_res_srv_scope_res_srv ON public.resource_server_scope USING btree (resource_server_id);
CREATE UNIQUE INDEX constraint_farsrs ON public.resource_server_scope USING btree (id);
CREATE UNIQUE INDEX uk_frsrst700s9v50bu18ws5ha6 ON public.resource_server_scope USING btree (name, resource_server_id);
```

### resource_uris

`resource_id character varying(36)!, value character varying(255)!`

```sql
-- constraint_resour_uris_pk
PRIMARY KEY (resource_id, value)
-- fk_resource_server_uris
FOREIGN KEY (resource_id) REFERENCES resource_server_resource(id)
CREATE UNIQUE INDEX constraint_resour_uris_pk ON public.resource_uris USING btree (resource_id, value);
```

### revoked_token

`id character varying(255)!, expire bigint!`

```sql
-- constraint_rt
PRIMARY KEY (id)
CREATE INDEX idx_rev_token_on_expire ON public.revoked_token USING btree (expire);
CREATE UNIQUE INDEX constraint_rt ON public.revoked_token USING btree (id);
```

### role_attribute

`id character varying(36)!, role_id character varying(36)!, name character varying(255)!, value character varying(255)`

```sql
-- constraint_role_attribute_pk
PRIMARY KEY (id)
-- fk_role_attribute_id
FOREIGN KEY (role_id) REFERENCES keycloak_role(id)
CREATE INDEX idx_role_attribute ON public.role_attribute USING btree (role_id);
CREATE UNIQUE INDEX constraint_role_attribute_pk ON public.role_attribute USING btree (id);
```

### root_auth_session

`id character varying(36)!, realm_id character varying(36)!, timestamp bigint, version integer, session_bucket smallint!, created_on bigint!, timestamp_coarse bigint!`

```sql
-- pk_root_auth_session
PRIMARY KEY (id)
CREATE INDEX idx_root_auth_session_realm ON public.root_auth_session USING btree (realm_id, session_bucket, timestamp_coarse);
CREATE UNIQUE INDEX pk_root_auth_session ON public.root_auth_session USING btree (id);
```

### scope_mapping

`client_id character varying(36)!, role_id character varying(36)!`

```sql
-- constraint_81
PRIMARY KEY (client_id, role_id)
-- fk_ouse064plmlr732lxjcn1q5f1
FOREIGN KEY (client_id) REFERENCES client(id)
CREATE INDEX idx_scope_mapping_role ON public.scope_mapping USING btree (role_id);
CREATE UNIQUE INDEX constraint_81 ON public.scope_mapping USING btree (client_id, role_id);
```

### scope_policy

`scope_id character varying(36)!, policy_id character varying(36)!`

```sql
-- constraint_farsrsps
PRIMARY KEY (scope_id, policy_id)
-- fk_frsrasp13xcx4wnkog82ssrfy
FOREIGN KEY (policy_id) REFERENCES resource_server_policy(id)
-- fk_frsrpass3xcx4wnkog82ssrfy
FOREIGN KEY (scope_id) REFERENCES resource_server_scope(id)
CREATE INDEX idx_scope_policy_policy ON public.scope_policy USING btree (policy_id);
CREATE UNIQUE INDEX constraint_farsrsps ON public.scope_policy USING btree (scope_id, policy_id);
```

### server_config

`server_config_key character varying(255)!, value text!, version integer`

```sql
-- SERVER_CONFIG_pkey
PRIMARY KEY (server_config_key)
CREATE UNIQUE INDEX "SERVER_CONFIG_pkey" ON public.server_config USING btree (server_config_key);
```

### single_use_object

`id character varying(255)!, notes text, expire bigint!`

```sql
-- pk_single_use_object
PRIMARY KEY (id)
CREATE INDEX idx_single_use_obj_expire ON public.single_use_object USING btree (expire);
CREATE UNIQUE INDEX pk_single_use_object ON public.single_use_object USING btree (id);
```

### user_attribute

`name character varying(255)!, value character varying(255), user_id character varying(36)!, id character varying(36)!, long_value_hash bytea, long_value_hash_lower_case bytea, long_value text`

```sql
-- constraint_user_attribute_pk
PRIMARY KEY (id)
-- fk_5hrm2vlf9ql5fu043kqepovbr
FOREIGN KEY (user_id) REFERENCES user_entity(id)
CREATE INDEX idx_user_attribute ON public.user_attribute USING btree (user_id);
CREATE INDEX idx_user_attribute_name ON public.user_attribute USING btree (name, value);
CREATE INDEX user_attr_long_values ON public.user_attribute USING btree (long_value_hash, name);
CREATE INDEX user_attr_long_values_lower_case ON public.user_attribute USING btree (long_value_hash_lower_case, name);
CREATE UNIQUE INDEX constraint_user_attribute_pk ON public.user_attribute USING btree (id);
```

### user_consent

`id character varying(36)!, client_id character varying(255), user_id character varying(36)!, created_date bigint, last_updated_date bigint, client_storage_provider character varying(36), external_client_id character varying(255)`

```sql
-- constraint_grntcsnt_pm
PRIMARY KEY (id)
-- fk_grntcsnt_user
FOREIGN KEY (user_id) REFERENCES user_entity(id)
-- uk_external_consent
UNIQUE (client_storage_provider, external_client_id, user_id)
-- uk_local_consent
UNIQUE (client_id, user_id)
CREATE INDEX idx_user_consent ON public.user_consent USING btree (user_id);
CREATE UNIQUE INDEX constraint_grntcsnt_pm ON public.user_consent USING btree (id);
CREATE UNIQUE INDEX uk_external_consent ON public.user_consent USING btree (client_storage_provider, external_client_id, user_id);
CREATE UNIQUE INDEX uk_local_consent ON public.user_consent USING btree (client_id, user_id);
```

### user_consent_client_scope

`user_consent_id character varying(36)!, scope_id character varying(36)!, parameter character varying(255)!`

```sql
-- constraint_grntcsnt_clsc_pm
PRIMARY KEY (user_consent_id, scope_id, parameter)
-- fk_grntcsnt_clsc_usc
FOREIGN KEY (user_consent_id) REFERENCES user_consent(id)
CREATE INDEX idx_usconsent_clscope ON public.user_consent_client_scope USING btree (user_consent_id);
CREATE INDEX idx_usconsent_scope_id ON public.user_consent_client_scope USING btree (scope_id);
CREATE UNIQUE INDEX constraint_grntcsnt_clsc_pm ON public.user_consent_client_scope USING btree (user_consent_id, scope_id, parameter);
```

### user_entity

`id character varying(36)!, email character varying(255), email_constraint character varying(255), email_verified boolean!, enabled boolean!, federation_link character varying(255), first_name character varying(255), last_name character varying(255), realm_id character varying(255), username character varying(255), created_timestamp bigint, service_account_client_link character varying(255), not_before integer!, last_modified_timestamp bigint`

```sql
-- constraint_fb
PRIMARY KEY (id)
-- uk_dykn684sl8up1crfei6eckhd7
UNIQUE (realm_id, email_constraint)
-- uk_ru8tt6t700s9v50bu18ws5ha6
UNIQUE (realm_id, username)
CREATE INDEX idx_user_created_timestamp ON public.user_entity USING btree (realm_id, created_timestamp);
CREATE INDEX idx_user_email ON public.user_entity USING btree (email);
CREATE INDEX idx_user_service_account ON public.user_entity USING btree (realm_id, service_account_client_link);
CREATE UNIQUE INDEX constraint_fb ON public.user_entity USING btree (id);
CREATE UNIQUE INDEX uk_dykn684sl8up1crfei6eckhd7 ON public.user_entity USING btree (realm_id, email_constraint);
CREATE UNIQUE INDEX uk_ru8tt6t700s9v50bu18ws5ha6 ON public.user_entity USING btree (realm_id, username);
```

### user_federation_config

`user_federation_provider_id character varying(36)!, value character varying(255), name character varying(255)!`

```sql
-- constraint_f9
PRIMARY KEY (user_federation_provider_id, name)
-- fk_t13hpu1j94r2ebpekr39x5eu5
FOREIGN KEY (user_federation_provider_id) REFERENCES user_federation_provider(id)
CREATE UNIQUE INDEX constraint_f9 ON public.user_federation_config USING btree (user_federation_provider_id, name);
```

### user_federation_mapper

`id character varying(36)!, name character varying(255)!, federation_provider_id character varying(36)!, federation_mapper_type character varying(255)!, realm_id character varying(36)!`

```sql
-- constraint_fedmapperpm
PRIMARY KEY (id)
-- fk_fedmapperpm_fedprv
FOREIGN KEY (federation_provider_id) REFERENCES user_federation_provider(id)
-- fk_fedmapperpm_realm
FOREIGN KEY (realm_id) REFERENCES realm(id)
CREATE INDEX idx_usr_fed_map_fed_prv ON public.user_federation_mapper USING btree (federation_provider_id);
CREATE INDEX idx_usr_fed_map_realm ON public.user_federation_mapper USING btree (realm_id);
CREATE UNIQUE INDEX constraint_fedmapperpm ON public.user_federation_mapper USING btree (id);
```

### user_federation_mapper_config

`user_federation_mapper_id character varying(36)!, value character varying(255), name character varying(255)!`

```sql
-- constraint_fedmapper_cfg_pm
PRIMARY KEY (user_federation_mapper_id, name)
-- fk_fedmapper_cfg
FOREIGN KEY (user_federation_mapper_id) REFERENCES user_federation_mapper(id)
CREATE UNIQUE INDEX constraint_fedmapper_cfg_pm ON public.user_federation_mapper_config USING btree (user_federation_mapper_id, name);
```

### user_federation_provider

`id character varying(36)!, changed_sync_period integer, display_name character varying(255), full_sync_period integer, last_sync integer, priority integer, provider_name character varying(255), realm_id character varying(36)`

```sql
-- constraint_5c
PRIMARY KEY (id)
-- fk_1fj32f6ptolw2qy60cd8n01e8
FOREIGN KEY (realm_id) REFERENCES realm(id)
CREATE INDEX idx_usr_fed_prv_realm ON public.user_federation_provider USING btree (realm_id);
CREATE UNIQUE INDEX constraint_5c ON public.user_federation_provider USING btree (id);
```

### user_group_membership

`group_id character varying(36)!, user_id character varying(36)!, membership_type character varying(255)!`

```sql
-- constraint_user_group
PRIMARY KEY (group_id, user_id)
-- fk_user_group_user
FOREIGN KEY (user_id) REFERENCES user_entity(id)
CREATE INDEX idx_user_group_mapping ON public.user_group_membership USING btree (user_id);
CREATE UNIQUE INDEX constraint_user_group ON public.user_group_membership USING btree (group_id, user_id);
```

### user_required_action

`user_id character varying(36)!, required_action character varying(255)!`

```sql
-- constraint_required_action
PRIMARY KEY (required_action, user_id)
-- fk_6qj3w1jw9cvafhe19bwsiuvmd
FOREIGN KEY (user_id) REFERENCES user_entity(id)
CREATE INDEX idx_user_reqactions ON public.user_required_action USING btree (user_id);
CREATE UNIQUE INDEX constraint_required_action ON public.user_required_action USING btree (required_action, user_id);
```

### user_role_mapping

`role_id character varying(255)!, user_id character varying(36)!`

```sql
-- constraint_c
PRIMARY KEY (role_id, user_id)
-- fk_c4fqv34p1mbylloxang7b1q3l
FOREIGN KEY (user_id) REFERENCES user_entity(id)
CREATE INDEX idx_user_role_mapping ON public.user_role_mapping USING btree (user_id);
CREATE UNIQUE INDEX constraint_c ON public.user_role_mapping USING btree (role_id, user_id);
```

### user_ver_credential

`id character varying(36)!, client_scope_id character varying(36)!, user_id character varying(36)!, revision character varying(36)!, created_date bigint, updated_date bigint, user_attributes text, version integer`

```sql
-- constraint_vcred_pm
PRIMARY KEY (id)
-- fk_vcred_user
FOREIGN KEY (user_id) REFERENCES user_entity(id)
-- uk_kkuwuvd67ontgsugogm8uewre
UNIQUE (user_id, client_scope_id)
CREATE UNIQUE INDEX constraint_vcred_pm ON public.user_ver_credential USING btree (id);
CREATE UNIQUE INDEX uk_kkuwuvd67ontgsugogm8uewre ON public.user_ver_credential USING btree (user_id, client_scope_id);
```

### web_origins

`client_id character varying(36)!, value character varying(255)!`

```sql
-- constraint_web_origins
PRIMARY KEY (client_id, value)
-- fk_lojpho213xcx4wnkog82ssrfy
FOREIGN KEY (client_id) REFERENCES client(id)
CREATE INDEX idx_web_orig_client ON public.web_origins USING btree (client_id);
CREATE UNIQUE INDEX constraint_web_origins ON public.web_origins USING btree (client_id, value);
```

### workflow_state

`execution_id character varying(255)!, resource_id character varying(255)!, workflow_id character varying(255)!, resource_type character varying(255), scheduled_step_id character varying(255), scheduled_step_timestamp bigint`

```sql
-- pk_workflow_state
PRIMARY KEY (execution_id)
-- uq_workflow_resource
UNIQUE (workflow_id, resource_id)
CREATE INDEX idx_workflow_state_provider ON public.workflow_state USING btree (resource_id);
CREATE INDEX idx_workflow_state_scheduled ON public.workflow_state USING btree (workflow_id, scheduled_step_timestamp);
CREATE INDEX idx_workflow_state_step ON public.workflow_state USING btree (workflow_id, scheduled_step_id);
CREATE UNIQUE INDEX pk_workflow_state ON public.workflow_state USING btree (execution_id);
CREATE UNIQUE INDEX uq_workflow_resource ON public.workflow_state USING btree (workflow_id, resource_id);
```


---

📡 daily picks: [https://194-242-56-10.sslip.io/m/gh](https://194-242-56-10.sslip.io/m/gh)

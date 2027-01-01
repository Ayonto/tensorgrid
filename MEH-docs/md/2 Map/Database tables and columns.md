# Database tables and columns

[Index](../00%20INDEX.md) · Map

All tables are classes in `backend/models.py`. These are the ones my features use.

## `rentals`

| Column | Type | |
|---|---|---|
| `id` | INTEGER | **key** |
| `node_id` | INTEGER | → `nodes.id` required |
| `renter_id` | INTEGER | → `users.id` required |
| `hours` | INTEGER | required |
| `locked_rate` | NUMERIC(12, 2) | required |
| `max_cost` | NUMERIC(12, 2) | required |
| `status` | String(20) | required |
| `start_mode` | String(20) | required |
| `started_at` | DATETIME |  |
| `ends_at` | DATETIME |  |
| `used_minutes` | INTEGER |  |
| `actual_cost` | NUMERIC(12, 2) |  |
| `escrow_txn_id` | INTEGER |  |
| `created_at` | DATETIME |  |

## `rental_notices`

| Column | Type | |
|---|---|---|
| `id` | INTEGER | **key** |
| `rental_id` | INTEGER | → `rentals.id` required |
| `recipient_id` | INTEGER | → `users.id` required |
| `event` | String(20) | required |
| `hours` | INTEGER | required |
| `created_at` | DATETIME | required |
| `read_at` | DATETIME |  |

## `node_booking_policies`

| Column | Type | |
|---|---|---|
| `node_id` | INTEGER | **key** → `nodes.id` |
| `auto_accept` | BOOLEAN | required |

## `wallets`

| Column | Type | |
|---|---|---|
| `id` | INTEGER | **key** |
| `user_id` | INTEGER | → `users.id` required |
| `balance` | NUMERIC(12, 2) | required |
| `reserved` | NUMERIC(12, 2) | required |
| `currency` | String(10) | required |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

## `transactions`

| Column | Type | |
|---|---|---|
| `id` | INTEGER | **key** |
| `wallet_id` | INTEGER | → `wallets.id` required |
| `user_id` | INTEGER | → `users.id` required |
| `type` | String(20) | required |
| `amount` | NUMERIC(12, 2) | required |
| `balance_after` | NUMERIC(12, 2) | required |
| `status` | String(20) | required |
| `reference` | String(200) |  |
| `rental_id` | INTEGER |  |
| `gateway_ref` | String(100) |  |
| `created_at` | DATETIME |  |

## `shurjopay_payments`

| Column | Type | |
|---|---|---|
| `tran_id` | String(30) | **key** |
| `user_id` | INTEGER | → `users.id` required |
| `amount` | NUMERIC(12, 2) | required |
| `status` | String(20) | required |
| `sp_order_id` | String(64) | required |
| `gateway_id` | String(64) |  |
| `created_at` | DATETIME | required |

## `billing_requests`

| Column | Type | |
|---|---|---|
| `user_id` | INTEGER | **key** → `users.id` |
| `request_id` | String(64) | **key** |

## `node_telemetry`

| Column | Type | |
|---|---|---|
| `id` | INTEGER | **key** |
| `node_id` | INTEGER | → `nodes.id` required |
| `reported_at` | DATETIME | required |
| `gpu_util_pct` | FLOAT | required |
| `vram_used_gb` | FLOAT | required |
| `vram_total_gb` | FLOAT | required |
| `gpu_temp_c` | FLOAT | required |
| `cpu_util_pct` | FLOAT | required |
| `ram_used_gb` | FLOAT | required |
| `ram_total_gb` | FLOAT | required |
| `simulated` | BOOLEAN | required |
| `gpu_name` | String(100) |  |

## `workspace_violations`

| Column | Type | |
|---|---|---|
| `id` | INTEGER | **key** |
| `node_id` | INTEGER | → `nodes.id` required |
| `job_id` | INTEGER | → `jobs.id` |
| `operation` | String(30) | required |
| `attempted_path` | String(500) | required |
| `reason` | String(200) | required |
| `job_stopped` | BOOLEAN | required |
| `created_at` | DATETIME |  |

## `nodes`

| Column | Type | |
|---|---|---|
| `id` | INTEGER | **key** |
| `host_id` | INTEGER | → `users.id` required |
| `gpu_model` | String(100) | required |
| `vram_gb` | INTEGER | required |
| `cpu_model` | String(100) | required |
| `cpu_cores` | INTEGER | required |
| `system_ram_gb` | INTEGER | required |
| `storage` | String(100) |  |
| `python_versions` | JSON | required |
| `hourly_rate` | NUMERIC(12, 2) | required |
| `temperature_limit_c` | INTEGER |  |
| `accept_new_rentals` | BOOLEAN | required |
| `status` | String(20) | required |
| `cuda_version` | String(20) |  |
| `driver_version` | String(40) |  |
| `agent_api_key` | String(80) |  |
| `sessions_count` | INTEGER |  |
| `interrupted_count` | INTEGER |  |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

## `jobs`

| Column | Type | |
|---|---|---|
| `id` | INTEGER | **key** |
| `rental_id` | INTEGER | → `rentals.id` |
| `user_id` | INTEGER | → `users.id` required |
| `name` | String(120) | required |
| `workspace_drive_folder` | String(300) |  |
| `entry_command` | String(300) | required |
| `arguments` | String(500) |  |
| `python_version` | String(20) |  |
| `dependency_file` | String(100) |  |
| `output_dir` | String(120) |  |
| `checkpoint_dir` | String(120) |  |
| `status` | String(20) | required |
| `billed_cost` | NUMERIC(12, 2) |  |
| `duration_seconds` | INTEGER |  |
| `created_at` | DATETIME |  |
| `started_at` | DATETIME |  |
| `finished_at` | DATETIME |  |

## `job_runs`

| Column | Type | |
|---|---|---|
| `job_id` | INTEGER | **key** → `jobs.id` |
| `active_node_id` | INTEGER | → `nodes.id` |
| `last_contact` | DATETIME | required |
| `stop_requested` | BOOLEAN | required |
| `exit_code` | INTEGER |  |
| `message` | String(500) |  |

## `users`

| Column | Type | |
|---|---|---|
| `id` | INTEGER | **key** |
| `google_sub` | String(255) |  |
| `email` | String(255) | required |
| `full_name` | String(150) | required |
| `avatar_url` | String(500) |  |
| `phone` | String(30) |  |
| `home_address` | String(300) |  |
| `date_of_birth` | String(20) |  |
| `is_researcher` | BOOLEAN | required |
| `is_host` | BOOLEAN | required |
| `is_admin` | BOOLEAN | required |
| `status` | String(20) | required |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

## Relations in simple words

- One **user** has one **wallet**, and one wallet has many **transactions**. `transactions.wallet_id → wallets.id`
- One **node** has many **rentals**. `rentals.node_id → nodes.id`. The researcher is `rentals.renter_id → users.id`.
- One **rental** has one rate (`locked_rate`) and many transactions: escrow, charge, refund. `transactions.rental_id` is the rental.
- One **node** has many reports in **node_telemetry**, one every 10 seconds, for 24 hours.
- One **job** can have many **workspace_violations**.
- One **rental** has several **rental_notices**, one for each person and event.

Create a new table: [Build a complete feature (table, API and page): create, read, update, delete](../9%20Any%20feature/Build%20a%20complete%20feature%20table%20API%20and%20page%20-%20create%20read%20update%20delete.md). Add a column: [Add a new field to a GPU (Location), new column](../10%20More%20examples/F1%20Add%20a%20new%20field%20to%20a%20GPU%20Location%20new%20column.md). Look at the data: [See and change data with SQL](../2%20Map/See%20and%20change%20data%20with%20SQL.md).

---

Search words: database schema table column models erd foreign key relation primary key

<!-- made by _build/build.py, edits here are lost -->

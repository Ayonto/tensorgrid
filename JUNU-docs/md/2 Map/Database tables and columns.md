# Database tables and columns

[Index](../00%20INDEX.md) · Map

All tables are classes in `backend/models.py`. These are the ones my features use.

## `rental_queues`

| Column | Type | |
|---|---|---|
| `rental_id` | INTEGER | **key** → `rentals.id` |
| `paused` | BOOLEAN | required |
| `pause_on_failure` | BOOLEAN | required |
| `paused_by_job_id` | INTEGER | → `jobs.id` |
| `min_remaining_minutes` | INTEGER | required |
| `unstarted_count` | INTEGER | required |

## `job_queue_entries`

| Column | Type | |
|---|---|---|
| `job_id` | INTEGER | **key** → `jobs.id` |
| `submitted_at` | DATETIME | required |
| `sort_rank` | INTEGER | required |

## `drive_connections`

| Column | Type | |
|---|---|---|
| `id` | INTEGER | **key** |
| `user_id` | INTEGER | → `users.id` required |
| `google_email` | String(255) |  |
| `refresh_token_enc` | TEXT | required |
| `scopes` | String(500) |  |
| `status` | String(20) | required |
| `results_folder_id` | String(128) |  |
| `connected_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

## `workspaces`

| Column | Type | |
|---|---|---|
| `id` | INTEGER | **key** |
| `user_id` | INTEGER | → `users.id` required |
| `name` | String(120) | required |
| `drive_folder_id` | String(128) | required |
| `drive_folder_path` | String(500) |  |
| `script_file_id` | String(128) |  |
| `script_path` | String(500) |  |
| `config_file_id` | String(128) |  |
| `config_path` | String(500) |  |
| `created_at` | DATETIME |  |
| `updated_at` | DATETIME |  |

## `job_outputs`

| Column | Type | |
|---|---|---|
| `id` | INTEGER | **key** |
| `job_id` | INTEGER | → `jobs.id` required |
| `workspace_id` | INTEGER | → `workspaces.id` |
| `kind` | String(20) | required |
| `path` | String(500) | required |
| `size_bytes` | BIGINT | required |
| `drive_file_id` | String(128) | required |
| `drive_link` | String(500) |  |
| `created_at` | DATETIME |  |

## `job_recoveries`

| Column | Type | |
|---|---|---|
| `source_id` | INTEGER | **key** → `jobs.id` |
| `checkpoint_id` | INTEGER | → `job_outputs.id` required |
| `replacement_id` | INTEGER | → `jobs.id` required |
| `created_at` | DATETIME | required |

## `job_runs`

| Column | Type | |
|---|---|---|
| `job_id` | INTEGER | **key** → `jobs.id` |
| `active_node_id` | INTEGER | → `nodes.id` |
| `last_contact` | DATETIME | required |
| `stop_requested` | BOOLEAN | required |
| `exit_code` | INTEGER |  |
| `message` | String(500) |  |

## `node_verifications`

| Column | Type | |
|---|---|---|
| `id` | INTEGER | **key** |
| `node_id` | INTEGER | → `nodes.id` required |
| `current` | BOOLEAN |  |
| `checked_at` | DATETIME | required |
| `status` | String(12) | required |
| `reason` | String(32) | required |
| `registered` | JSON | required |
| `detected` | JSON |  |
| `mismatched_fields` | JSON | required |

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

- One **rental** has one **rental_queues** row with settings (only when something was changed) and many **jobs**.
- One waiting **job** has one **job_queue_entries** row. The lowest `sort_rank` starts first.
- One **user** has one **drive_connections** row and many **workspaces**.
- One **job** has many **job_outputs**. The file is in Google Drive, the table only keeps its Drive id.
- One **job_recoveries** row connects the interrupted job, the checkpoint and the replacement job.
- One **node** has many **node_verifications**, but only one with `current = true`.

Create a new table: [Build a complete feature (table, API and page): create, read, update, delete](../9%20Any%20feature/Build%20a%20complete%20feature%20table%20API%20and%20page%20-%20create%20read%20update%20delete.md). Add a column: [Add a new field to a GPU (Location), new column](../10%20More%20examples/F1%20Add%20a%20new%20field%20to%20a%20GPU%20Location%20new%20column.md). Look at the data: [See and change data with SQL](../2%20Map/See%20and%20change%20data%20with%20SQL.md).

---

Search words: database schema table column models erd foreign key relation primary key

<!-- made by _build/build.py, edits here are lost -->

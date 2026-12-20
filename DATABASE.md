# Database Design — LedgerOS

Primary database: **PostgreSQL 16** (with Django ORM migrations under `apps/*/migrations/`).

## Core Entities & Relationships

1. **`accounts_organization`** (`id` UUID PK, `name`, `slug` unique, `base_currency`, `fiscal_year_start_month`, `is_demo`, `created_at`).
2. **`accounts_user`** (`id` UUID PK, `email` unique, `organization_id` FK -> Organization, `role`, `is_active`). Index on `(organization_id, role)`.
3. **`ledger_account`** (`id` UUID PK, `organization_id` FK, `code`, `name`, `account_type`, `normal_balance`, `parent_id` self-FK, `is_cash_account`, `is_active`). Unique `(organization_id, code)`. Index `(organization_id, account_type, is_active)`.
4. **`ledger_fiscalperiod`** (`id` UUID PK, `organization_id` FK, `name`, `start_date`, `end_date`, `status`, `closed_by_id` FK, `closed_at`). Unique `(organization_id, name)`. Index `(organization_id, start_date, end_date)`.
5. **`ledger_journalentry`** (`id` UUID PK, `organization_id` FK, `entry_number`, `entry_date`, `description`, `reference`, `status`, `period_id` FK PROTECT, `created_by_id`, `posted_by_id`, `posted_at`, `reversal_of_id` OneToOneField PROTECT, `is_closing_entry`). Unique `(organization_id, entry_number)`.
6. **`ledger_journalline`** (`id` UUID PK, `journal_entry_id` FK CASCADE, `account_id` FK PROTECT, `debit` NUMERIC(14,2), `credit` NUMERIC(14,2), `memo`, `is_reconciled`, `reconciled_at`).
   - Check constraint `jl_non_negative`: `debit >= 0 AND credit >= 0`.
   - Check constraint `jl_exactly_one_side`: `(debit > 0 AND credit = 0) OR (credit > 0 AND debit = 0)`.
7. **`banking_bankimportbatch`** (`id` UUID PK, `organization_id` FK, `cash_account_id` FK, `filename`, `imported_count`, `skipped_duplicates`, `matching_status`).
8. **`banking_banktransaction`** (`id` UUID PK, `organization_id` FK, `batch_id` FK, `cash_account_id` FK, `tx_date`, `description`, `reference`, `amount` NUMERIC(14,2), `fingerprint` CHAR(64), `status`, `suggested_line_id` FK, `suggestion_score`, `suggestion_reason`). Unique `(organization_id, fingerprint)`.
9. **`banking_reconciliationmatch`** (`id` UUID PK, `organization_id` FK, `bank_transaction_id` OneToOne, `journal_line_id` OneToOne, `matched_by_id`, `confidence_score`, `note`, `matched_at`).
10. **`audit_auditevent`** (`id` UUID PK, `organization_id` FK, `actor_id`, `actor_email`, `actor_role`, `action`, `entity_type`, `entity_id`, `summary`, `metadata` JSONB, `created_at`).

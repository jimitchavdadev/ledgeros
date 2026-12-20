# Technical Decisions — LedgerOS: Financial Operations Platform (F01)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## Recorded Architectural & Implementation Decisions
# Architecture Decisions — LedgerOS

## ADR-001: Django + PostgreSQL for Double-Entry Core
- **Context**: Bookkeeping requires strict transactional ACID guarantees, row-level locking (`select_for_update`), and schema-enforced numeric constraints (`NUMERIC(14,2)`).
- **Decision**: Use Django 5.1 + DRF + PostgreSQL 16 with explicit DB `CheckConstraint`s on `JournalLine`.
- **Alternatives**: NoSQL stores or Node ORMs without decimal check constraints; rejected due to weaker native decimal/constraint semantics.

## ADR-002: Immutable Posted Entries with Reversals
- **Context**: Auditors require full historical traceability; deleting or editing posted transactions breaks compliance.
- **Decision**: Reject `PUT`/`PATCH`/`DELETE` on `POSTED` or `REVERSED` entries (`409 Conflict`) and implement `reverse_journal_entry` linking via `reversal_of`.

## ADR-003: Pandas CSV Ingestion + Celery Async Reconciliation
- **Context**: Bank CSV statements vary in formatting and duplicate uploads are common; matching against thousands of cash lines should not block HTTP uploads.
- **Decision**: Normalize CSVs with Pandas, deduplicate via SHA-256 row fingerprints, and run candidate scoring in a Celery task backed by Redis, with synchronous fallback if the broker is unreachable in constrained dev runs.

## ADR-004: Next.js App Router + Tailwind CSS v4
- **Context**: Finance operators need clean tabular density, clear status badges, accessible keyboard workflows, and fast client navigation.
- **Decision**: Build a modular App Router UI with `tabular-nums`, role-aware navigation, and zero barrel imports.

- Local Docker networking uses `docker-compose.host.yml` alongside `docker-compose.yml` on hosts where bridge `veth` creation is restricted.

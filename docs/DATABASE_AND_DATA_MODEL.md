# Database and Data Model — LedgerOS: Financial Operations Platform (F01)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## 1. Database Technology
- Infrastructure images: postgres:16-alpine, redis:7-alpine

## 2. Detected Entities / Tables
- `Organization`
- `AuditEvent`
- `BankImportBatch`
- `BankTransaction`
- `ReconciliationMatch`
- `Account`
- `FiscalPeriod`
- `JournalEntry`
- `JournalLine`

## 3. Entity Relationship Diagram
```mermaid
erDiagram
    Organization {
        int id PK
    }
    AuditEvent {
        int id PK
    }
    BankImportBatch {
        int id PK
    }
    BankTransaction {
        int id PK
    }
    ReconciliationMatch {
        int id PK
    }
    Account {
        int id PK
    }
    FiscalPeriod {
        int id PK
    }
    JournalEntry {
        int id PK
    }
    JournalLine {
        int id PK
    }
```

## 4. Migrations & Seed Data
- Schema creation and seed data are executed during service startup or via project migration commands documented in `DEVELOPMENT_AND_SETUP.md`.

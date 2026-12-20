export type Role = "ADMIN" | "ACCOUNTANT" | "BOOKKEEPER" | "AUDITOR";

export interface Organization {
  id: string;
  name: string;
  slug: string;
  base_currency: string;
  fiscal_year_start_month: number;
  is_demo: boolean;
}

export interface UserProfile {
  id: string;
  email: string;
  username: string;
  first_name: string;
  last_name: string;
  role: Role;
  is_active: boolean;
  organization: Organization;
}

export type AccountType = "ASSET" | "LIABILITY" | "EQUITY" | "REVENUE" | "EXPENSE";

export interface Account {
  id: string;
  code: string;
  name: string;
  account_type: AccountType;
  normal_balance: "DEBIT" | "CREDIT";
  is_cash_account: boolean;
  is_active: boolean;
  description: string;
}

export interface JournalLine {
  id: string;
  account: string;
  account_code: string;
  account_name: string;
  debit: string;
  credit: string;
  memo: string;
  is_reconciled: boolean;
}

export interface JournalEntry {
  id: string;
  entry_number: string;
  entry_date: string;
  description: string;
  reference: string;
  status: "DRAFT" | "POSTED" | "REVERSED";
  created_by_email: string;
  posted_by_email: string | null;
  posted_at: string | null;
  reversal_of: string | null;
  total_debit: string;
  lines: JournalLine[];
}

export interface FiscalPeriod {
  id: string;
  name: string;
  start_date: string;
  end_date: string;
  status: "OPEN" | "CLOSED";
  closed_by_email: string | null;
  closed_at: string | null;
}

export interface BankTransaction {
  id: string;
  batch: string;
  cash_account: string;
  cash_account_code: string;
  tx_date: string;
  description: string;
  reference: string;
  amount: string;
  status: "UNMATCHED" | "SUGGESTED" | "MATCHED" | "EXCLUDED";
  suggested_line: string | null;
  suggestion_score: number | null;
  suggestion_reason: string;
}

export interface AuditEvent {
  id: string;
  actor_email: string;
  actor_role: string;
  action: string;
  entity_type: string;
  entity_id: string;
  summary: string;
  created_at: string;
}

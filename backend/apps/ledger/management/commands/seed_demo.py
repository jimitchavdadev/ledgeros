from datetime import date, timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db import transaction
from apps.accounts.models import Organization, RoleChoices, User
from apps.banking.services.csv_parser import ingest_bank_csv
from apps.banking.services.matcher import run_auto_matching_for_batch
from apps.ledger.models import Account, FiscalPeriod, PeriodStatus
from apps.ledger.services.coa_seed import seed_standard_coa
from apps.ledger.services.posting import create_journal_entry


DEMO_USERS = [
    ("admin@ledgeros.demo", "Maya", "Chen", RoleChoices.ADMIN),
    ("accountant@ledgeros.demo", "David", "Okafor", RoleChoices.ACCOUNTANT),
    ("bookkeeper@ledgeros.demo", "Elena", "Reyes", RoleChoices.BOOKKEEPER),
    ("auditor@ledgeros.demo", "Samir", "Patel", RoleChoices.AUDITOR),
]


class Command(BaseCommand):
    help = "Seed realistic demo bookkeeping data for LedgerOS."

    def add_arguments(self, parser):
        parser.add_argument("--if-empty", action="store_true")

    @transaction.atomic
    def handle(self, *args, **options):
        if options["if_empty"] and Organization.objects.filter(slug="northstar-demo").exists():
            self.stdout.write("Demo data already seeded; skipping.")
            return

        org, _ = Organization.objects.get_or_create(
            slug="northstar-demo",
            defaults={"name": "Northstar Civic Works (Demo)", "base_currency": "USD", "is_demo": True},
        )
        users = {}
        for email, first, last, role in DEMO_USERS:
            user, created = User.objects.get_or_create(
                email=email,
                defaults={
                    "username": email,
                    "first_name": first,
                    "last_name": last,
                    "organization": org,
                    "role": role,
                },
            )
            if created:
                user.set_password("DemoPass123!")
                user.save()
            users[role] = user

        seed_standard_coa(org)
        acct = {a.code: a for a in Account.objects.filter(organization=org)}
        today = date.today()
        prev_end = today.replace(day=1) - timedelta(days=1)
        prev_start = prev_end.replace(day=1)
        FiscalPeriod.objects.get_or_create(
            organization=org,
            name=prev_start.strftime("%Y-%m"),
            defaults={
                "start_date": prev_start,
                "end_date": prev_end,
                "status": PeriodStatus.CLOSED,
                "closed_by": users[RoleChoices.ADMIN],
            },
        )

        if not org.journal_entries.exists():
            d1 = today.replace(day=2)
            d2 = today.replace(day=min(5, today.day))
            d3 = today.replace(day=min(8, today.day))
            create_journal_entry(
                organization=org,
                actor=users[RoleChoices.ADMIN],
                entry_date=d1,
                description="Initial owner capital contribution",
                reference="CAP-001",
                lines_data=[
                    {"account_id": acct["1000"].id, "debit": Decimal("50000.00"), "credit": Decimal("0.00"), "memo": "Seed capital"},
                    {"account_id": acct["3000"].id, "debit": Decimal("0.00"), "credit": Decimal("50000.00"), "memo": "Equity issue"},
                ],
                auto_post=True,
            )
            create_journal_entry(
                organization=org,
                actor=users[RoleChoices.ACCOUNTANT],
                entry_date=d2,
                description="Municipal advisory retainer — Metro Transit",
                reference="INV-1042",
                lines_data=[
                    {"account_id": acct["1000"].id, "debit": Decimal("12400.00"), "credit": Decimal("0.00"), "memo": "ACH deposit"},
                    {"account_id": acct["4000"].id, "debit": Decimal("0.00"), "credit": Decimal("12400.00"), "memo": "Advisory fee"},
                ],
                auto_post=True,
            )
            create_journal_entry(
                organization=org,
                actor=users[RoleChoices.ACCOUNTANT],
                entry_date=d3,
                description="Monthly cloud infrastructure & database hosting",
                reference="AWS-8819",
                lines_data=[
                    {"account_id": acct["6100"].id, "debit": Decimal("1850.00"), "credit": Decimal("0.00"), "memo": "Hosting"},
                    {"account_id": acct["1000"].id, "debit": Decimal("0.00"), "credit": Decimal("1850.00"), "memo": "ACH debit"},
                ],
                auto_post=True,
            )
            create_journal_entry(
                organization=org,
                actor=users[RoleChoices.BOOKKEEPER],
                entry_date=today,
                description="Draft: Office workspace lease accrual",
                reference="LEASE-04",
                lines_data=[
                    {"account_id": acct["6200"].id, "debit": Decimal("3200.00"), "credit": Decimal("0.00"), "memo": "Monthly rent"},
                    {"account_id": acct["2000"].id, "debit": Decimal("0.00"), "credit": Decimal("3200.00"), "memo": "Payable"},
                ],
                auto_post=False,
            )

            csv_sample = (
                "date,description,amount,reference\n"
                f"{d2.isoformat()},METRO TRANSIT ACH DEPOSIT,12400.00,INV-1042\n"
                f"{d3.isoformat()},CLOUD INFRA HOSTING DEBIT,-1850.00,AWS-8819\n"
                f"{today.isoformat()},MERCHANT WIRE FEE,-45.00,FEE-991\n"
            ).encode("utf-8")
            batch = ingest_bank_csv(
                organization=org,
                cash_account=acct["1000"],
                actor=users[RoleChoices.BOOKKEEPER],
                filename="demo_checking_statement.csv",
                csv_bytes=csv_sample,
            )
            run_auto_matching_for_batch(batch.id)

        self.stdout.write(self.style.SUCCESS("LedgerOS demo dataset ready."))

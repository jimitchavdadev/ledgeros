import { expect, test } from "@playwright/test";

test("demo accountant signs in, views overview, creates & posts journal, and checks statements", async ({
  page,
}) => {
  await page.goto("/login");
  await page.getByRole("button", { name: "Accountant (Demo)" }).click();
  await expect(page.getByRole("heading", { name: "Financial Overview" })).toBeVisible();
  await expect(page.getByText("Assets = Liabilities + Equity Verified")).toBeVisible();

  await page.getByRole("link", { name: "Journal Ledger" }).click();
  await expect(page.getByRole("heading", { name: "Journal Ledger" })).toBeVisible();

  await page.getByRole("button", { name: "New Journal Entry" }).click();
  await page.getByLabel("Description").fill("E2E Advisory Filing Fee");
  await page.getByLabel("Reference").fill("E2E-101");
  await page.getByLabel("Line 1 debit").fill("250.00");
  await page.getByLabel("Line 2 credit").fill("250.00");
  await page.getByRole("button", { name: "Save Draft" }).click();

  const entryCard = page.locator("div.bg-white", { hasText: "E2E Advisory Filing Fee" });
  await expect(entryCard).toBeVisible();
  await entryCard.getByRole("button", { name: "Post", exact: true }).click();
  await expect(entryCard.getByText("POSTED", { exact: true })).toBeVisible();

  await page.getByRole("link", { name: "Statements" }).click();
  await expect(page.getByRole("button", { name: "Trial Balance", exact: true })).toBeVisible();
  await expect(page.getByText("Totals (Balanced)")).toBeVisible();

  await page.getByRole("link", { name: "Reconciliation" }).click();
  await expect(page.getByRole("heading", { name: "Bank Reconciliation" })).toBeVisible();
  await expect(page.getByText("METRO TRANSIT ACH DEPOSIT")).toBeVisible();
});

test("auditor role sees read-only views without journal creation", async ({ page }) => {
  await page.goto("/login");
  await page.getByRole("button", { name: "Auditor (Demo)" }).click();
  await expect(page.getByRole("heading", { name: "Financial Overview" })).toBeVisible();

  await page.getByRole("link", { name: "Journal Ledger" }).click();
  await expect(page.getByRole("button", { name: "New Journal Entry" })).toHaveCount(0);

  await page.getByRole("link", { name: "Audit Trail" }).click();
  await expect(page.getByRole("heading", { name: "Audit Trail" })).toBeVisible();
});

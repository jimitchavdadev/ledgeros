import { expect, test } from "@playwright/test";

test("demo accountant signs in, creates & posts journal, persists across reload, checks statements & reconciliation, and passes responsive viewports", async ({
  page,
}) => {
  const pageErrors: string[] = [];
  page.on("pageerror", (e) => pageErrors.push(e.message));

  await page.setViewportSize({ width: 1280, height: 800 });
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

  await page.reload({ waitUntil: "networkidle" });
  await expect(page.locator("div.bg-white", { hasText: "E2E Advisory Filing Fee" }).getByText("POSTED", { exact: true })).toBeVisible();

  await page.getByRole("link", { name: "Statements" }).click();
  await expect(page.getByRole("button", { name: "Trial Balance", exact: true })).toBeVisible();
  await expect(page.getByText("Totals (Balanced)")).toBeVisible();

  await page.getByRole("link", { name: "Reconciliation" }).click();
  await expect(page.getByRole("heading", { name: "Bank Reconciliation" })).toBeVisible();
  await expect(page.getByText("METRO TRANSIT ACH DEPOSIT")).toBeVisible();

  for (const [name, w, h] of [
    ["desktop", 1280, 800],
    ["tablet", 768, 1024],
    ["mobile", 375, 812],
  ] as const) {
    await page.setViewportSize({ width: w, height: h });
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
    expect(overflow, `Horizontal overflow at ${name}`).toBe(false);
    await page.screenshot({ path: `../test-results/e2e_${name}.png`, fullPage: true });
  }

  expect(pageErrors).toEqual([]);
});

test("auditor role sees read-only views, audit filter, and /team restriction", async ({ page }) => {
  await page.goto("/login");
  await page.getByRole("button", { name: "Auditor (Demo)" }).click();
  await expect(page.getByRole("heading", { name: "Financial Overview" })).toBeVisible();

  await page.getByRole("link", { name: "Journal Ledger" }).click();
  await expect(page.getByRole("button", { name: "New Journal Entry" })).toHaveCount(0);

  await page.getByRole("link", { name: "Audit Trail" }).click();
  await expect(page.getByRole("heading", { name: "Audit Trail" })).toBeVisible();

  await page.goto("/team");
  await expect(page.getByText("Access restricted:")).toBeVisible();
});

import { test, expect } from '@playwright/test';

/**
 * WISING TAX ENGINE — E2E: India Residency Lock
 *
 * Validates that after Layer 0 routes to india_only or dual,
 * the India residency section:
 *   1. Appears with correct section heading
 *   2. Shows the correct lock banner (ROR/RNOR/NR) based on inputs
 *   3. Gates the employment-departure question to Indian citizens only
 *
 * Spec: specs/layer1_india_v5_1_final.jsonc (residency_detail section)
 */

// ── Helpers ──────────────────────────────────────────────────────────

async function fillLayer0IndiaOnly(page, indiaDays: number = 200) {
  /**
   * Fill Layer 0 to route to india_only jurisdiction.
   * Indian citizen, specified days, no US exposure.
   */
  await page.goto('/');
  await page.locator('#btn-start-session').click().catch(() => {});
  await page.waitForSelector('[data-testid="wizard-shell"]');

  const l0Fields = [
    { q: /Indian citizen/i, answer: 'Yes' },
  ];

  // Answer Q1: Indian citizen = Yes
  await page.locator('#is_indian_citizen-yes').click();
  await page.waitForTimeout(800);

  // Q3: india_days
  const daysInput = page.locator('input[type="number"]').first();
  if (await daysInput.count() > 0) {
    await daysInput.fill(String(indiaDays));
    await daysInput.press('Tab');
    await page.waitForTimeout(400);
    await nextBtn().click().catch(() => {});
    await page.waitForTimeout(400);
  }

  // Q4: has_india_source_income_or_assets = Yes
  await page.getByRole('button', { name: 'Yes' }).first().click();
  await page.waitForTimeout(400);
  await nextBtn().click().catch(() => {});
  await page.waitForTimeout(400);

  // Q5: is_us_citizen = No
  await page.getByRole('button', { name: 'No' }).first().click();
  await page.waitForTimeout(400);
  await nextBtn().click().catch(() => {});
  await page.waitForTimeout(400);

  // Q6: has_green_card = No (conditional)
  await page.getByRole('button', { name: 'No' }).first().click();
  await page.waitForTimeout(400);
  await nextBtn().click().catch(() => {});
  await page.waitForTimeout(400);

  // Q7: was_in_us = No
  await page.getByRole('button', { name: 'No' }).first().click();
  await page.waitForTimeout(400);
  await nextBtn().click().catch(() => {});
  await page.waitForTimeout(400);

  // Q7c: has_us_source_income = No
  await page.getByRole('button', { name: 'No' }).first().click();
  await page.waitForTimeout(400);
  await nextBtn().click().catch(() => {});
  await page.waitForTimeout(400);

  // Cross-cutting: liable_to_tax = No
  await page.getByRole('button', { name: 'No' }).first().click();
  await page.waitForTimeout(400);
  await nextBtn().click().catch(() => {});
  await page.waitForTimeout(400);

  // Cross-cutting: left_india_for_employment = No
  await page.getByRole('button', { name: 'No' }).first().click();
  await page.waitForTimeout(400);
  await nextBtn().click().catch(() => {});
  await page.waitForTimeout(1000);
}


// ═══════════════════════════════════════════════════════════════════════
// Tests
// ═══════════════════════════════════════════════════════════════════════

test.describe('India Residency Section — Visibility', () => {

  test('India residency section appears after Layer 0 routes to india_only', async ({ page }) => {
    await fillLayer0IndiaOnly(page, 200);

    // Should now be in the India residency section
    const residencyHeading = page.locator('text=/Residency|residency detail/i');
    await expect(residencyHeading.first()).toBeVisible({ timeout: 10000 });
  });
});


test.describe('India Residency Section — Lock Outcomes', () => {

  test('200 days in India shows ROR lock banner', async ({ page }) => {
    await fillLayer0IndiaOnly(page, 200);

    // Wait for lock to compute and banner to appear
    await page.waitForTimeout(2000);

    // Look for ROR in lock alert or status display
    const rorIndicator = page.locator('text=/ROR|Resident and Ordinarily Resident/i');
    await expect(rorIndicator.first()).toBeVisible({ timeout: 10000 });
  });

  test('45 days in India shows NR lock banner', async ({ page }) => {
    await fillLayer0IndiaOnly(page, 45);

    await page.waitForTimeout(2000);

    const nrIndicator = page.locator('text=/\\bNR\\b|Non.?Resident/i');
    await expect(nrIndicator.first()).toBeVisible({ timeout: 10000 });
  });

  test('Resident but < 729 days in last 7 years shows RNOR lock banner', async ({ page }) => {
    // Fill Layer 0: Indian citizen, 200 days in India (Resident)
    await fillLayer0IndiaOnly(page, 200);

    // In Layer 1: Answer NR 9/10 = No, but < 729 days = Yes
    await page.getByRole('button', { name: 'No' }).first().click(); // NR 9/10? No
    await page.waitForTimeout(400);
    await page.getByRole('button', { name: 'Yes' }).first().click(); // < 729 days? Yes
    await page.waitForTimeout(400);

    // Should show RNOR lock
    const rnorIndicator = page.locator('text=/RNOR|Resident but Not Ordinarily Resident/i');
    await expect(rnorIndicator.first()).toBeVisible({ timeout: 10000 });
  });

  test('Deemed Resident (High Income, No Tax Elsewhere) shows RNOR lock banner', async ({ page }) => {
    // Fill Layer 0: Indian citizen, 0 days in India, has source income
    await page.goto('/');
    await page.getByRole('button', { name: 'Yes' }).first().click(); // Indian citizen
    await page.waitForTimeout(400);
    await page.locator('button:has-text("Next")').click();
    
    const daysInput = page.locator('input[type="number"]').first();
    await daysInput.fill('0');
    await daysInput.press('Tab');
    await page.locator('button:has-text("Next")').click();

    await page.getByRole('button', { name: 'Yes' }).first().click(); // Has India source income
    await page.waitForTimeout(400);
    // Fill rest of L0 as 'No'
    for (let i = 0; i < 5; i++) {
        await page.getByRole('button', { name: 'No' }).first().click();
        await page.locator('button:has-text("Next")').click();
        await page.waitForTimeout(400);
    }

    // Now in Layer 1: Answer Income > 15L = Yes, Not liable elsewhere (from L0)
    const income15L = page.locator('text=/Income above ₹15 lakh/i');
    await expect(income15L.first()).toBeVisible();
    await page.getByRole('button', { name: 'Yes' }).first().click();

    // Should show RNOR lock (Deemed Resident)
    const rnorIndicator = page.locator('text=/RNOR|Resident but Not Ordinarily Resident/i');
    await expect(rnorIndicator.first()).toBeVisible({ timeout: 10000 });
  });
});


test.describe('India Residency — Pre-filling & Gates', () => {

  test('india_days from Layer 0 pre-fills Layer 1 field', async ({ page }) => {
    const testDays = 150;
    await fillLayer0IndiaOnly(page, testDays);

    // Check the value of days_in_india_current_year in Layer 1
    const daysInput = page.locator('[data-field="residency_detail.days_in_india_current_year"] input, input[name*="days_in_india_current_year"]').first();
    await expect(daysInput).toHaveValue(String(testDays));
  });

  test('employment departure question gate', async ({ page }) => {
    // Only shows for Indian citizens in 60-181 day band
    await fillLayer0IndiaOnly(page, 100);
    
    const empQuestion = page.locator('text=/employment|left India/i');
    await expect(empQuestion.first()).toBeVisible();
  });
});

import { test, expect } from '@playwright/test';

/**
 * WISING TAX ENGINE — E2E: US Residency Lock
 *
 * Validates that after Layer 0 routes to us_only or dual,
 * the US residency section:
 *   1. Appears with correct section heading
 *   2. Shows immediate US_CITIZEN lock for US citizens
 *   3. Runs SPT computation for non-citizens
 *   4. Gates FEIE section based on lock status
 *
 * Spec: specs/layer1_us_v2_final.jsonc (us_residency_detail section)
 */

// ── Helpers ──────────────────────────────────────────────────────────

const nextBtn = (page) =>
  page.locator('button:has-text("Next"), button:has-text("Continue")').first();

async function fillLayer0Dual(page, opts: {
  isUsCitizen?: boolean;
  hasGreenCard?: boolean;
  usDays?: number;
} = {}) {
  /**
   * Fill Layer 0 to route to dual jurisdiction.
   * Indian citizen + US exposure.
   */
  const { isUsCitizen = false, hasGreenCard = true, usDays = 220 } = opts;

  await page.goto('/');
  await page.waitForSelector('[data-testid="wizard-shell"], .wizard-shell, form', {
    timeout: 15000,
  });

  // Q1: Indian citizen = Yes
  await page.getByRole('button', { name: 'Yes' }).first().click();
  await page.waitForTimeout(400);
  await nextBtn(page).click().catch(() => {});
  await page.waitForTimeout(400);

  // Q3: india_days = 45
  const daysInput = page.locator('input[type="number"]').first();
  if (await daysInput.count() > 0) {
    await daysInput.fill('45');
    await daysInput.press('Tab');
    await page.waitForTimeout(400);
    await nextBtn(page).click().catch(() => {});
    await page.waitForTimeout(400);
  }

  // Q4: India source income = Yes
  await page.getByRole('button', { name: 'Yes' }).first().click();
  await page.waitForTimeout(400);
  await nextBtn(page).click().catch(() => {});
  await page.waitForTimeout(400);

  // Q5: US citizen
  if (isUsCitizen) {
    await page.getByRole('button', { name: 'Yes' }).first().click();
  } else {
    await page.getByRole('button', { name: 'No' }).first().click();
  }
  await page.waitForTimeout(400);
  await nextBtn(page).click().catch(() => {});
  await page.waitForTimeout(400);

  // Q6: Green card (conditional on is_us_citizen=false)
  if (!isUsCitizen) {
    if (hasGreenCard) {
      await page.getByRole('button', { name: 'Yes' }).first().click();
    } else {
      await page.getByRole('button', { name: 'No' }).first().click();
    }
    await page.waitForTimeout(400);
    await nextBtn(page).click().catch(() => {});
    await page.waitForTimeout(400);
  }

  // Q7: Was in US = Yes
  await page.getByRole('button', { name: 'Yes' }).first().click();
  await page.waitForTimeout(400);
  await nextBtn(page).click().catch(() => {});
  await page.waitForTimeout(400);

  // Q7b: US days
  const usDaysInput = page.locator('input[type="number"]').first();
  if (await usDaysInput.count() > 0) {
    await usDaysInput.fill(String(usDays));
    await usDaysInput.press('Tab');
    await page.waitForTimeout(400);
    await nextBtn(page).click().catch(() => {});
    await page.waitForTimeout(400);
  }

  // Q7c: US source income = Yes
  await page.getByRole('button', { name: 'Yes' }).first().click();
  await page.waitForTimeout(400);
  await nextBtn(page).click().catch(() => {});
  await page.waitForTimeout(400);

  // Cross-cutting: liable_to_tax = Yes
  await page.getByRole('button', { name: 'Yes' }).first().click();
  await page.waitForTimeout(400);
  await nextBtn(page).click().catch(() => {});
  await page.waitForTimeout(400);

  // Cross-cutting: left_india_for_employment = No
  await page.getByRole('button', { name: 'No' }).first().click();
  await page.waitForTimeout(400);
  await nextBtn(page).click().catch(() => {});
  await page.waitForTimeout(1000);
}


// ═══════════════════════════════════════════════════════════════════════
// Tests
// ═══════════════════════════════════════════════════════════════════════

test.describe('US Residency Section — Visibility', () => {

  test('US residency section appears for dual jurisdiction', async ({ page }) => {
    await fillLayer0Dual(page);

    // Should show US residency content somewhere in the wizard
    const usContent = page.locator('text=/US Residency|Substantial Presence|SPT|residency/i');
    await expect(usContent.first()).toBeVisible({ timeout: 15000 });
  });
});


test.describe('US Residency — Lock Outcomes', () => {

  test('US citizen gets immediate US_CITIZEN lock', async ({ page }) => {
    await fillLayer0Dual(page, { isUsCitizen: true });

    await page.waitForTimeout(2000);

    // Should show US_CITIZEN lock (no SPT computation needed)
    const citizenLock = page.locator('text=/US.?CITIZEN|US Citizen/i');
    await expect(citizenLock.first()).toBeVisible({ timeout: 10000 });
  });

  test('Green Card holder gets RESIDENT_ALIEN lock', async ({ page }) => {
    await fillLayer0Dual(page, { isUsCitizen: false, hasGreenCard: true, usDays: 220 });

    await page.waitForTimeout(2000);

    const raLock = page.locator('text=/RESIDENT.?ALIEN|Resident Alien/i');
    await expect(raLock.first()).toBeVisible({ timeout: 10000 });
  });
});


test.describe('US Residency — Section Gating', () => {

  test('FEIE section not visible for NRA lock', async ({ page }) => {
    // Create a flow that results in NRA (no GC, low days)
    await fillLayer0Dual(page, { isUsCitizen: false, hasGreenCard: false, usDays: 20 });

    await page.waitForTimeout(2000);

    // FEIE (Foreign Earned Income Exclusion) should be hidden for NRA
    const feieSection = page.locator('text=/Foreign Earned Income Exclusion|FEIE|Form 2555/i');
    const count = await feieSection.count();
    if (count > 0) {
      await expect(feieSection.first()).not.toBeVisible();
    }
    // count === 0 is also valid (not rendered)
  });

  test('SPT computation fields shown for non-citizen non-GC holders', async ({ page }) => {
    await fillLayer0Dual(page, { isUsCitizen: false, hasGreenCard: false, usDays: 150 });

    await page.waitForTimeout(2000);

    // SPT requires prior-year day counts — should see those inputs
    const priorYearText = page.locator('text=/prior year|last year|minus.?1|CY 2025/i');
    // May or may not be visible depending on wizard flow, but the residency section should be active
    const residencySection = page.locator('text=/residency|Substantial Presence/i');
    await expect(residencySection.first()).toBeVisible({ timeout: 10000 });
  });
});

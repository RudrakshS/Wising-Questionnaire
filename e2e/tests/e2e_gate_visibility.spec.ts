import { test, expect } from '@playwright/test';

/**
 * WISING TAX ENGINE — E2E: Gate Visibility Validation
 *
 * The most spec-critical test file. Validates that:
 *   1. CONDITIONAL fields are hidden when their gate is closed
 *   2. CONDITIONAL fields become visible when their gate is opened
 *   3. DERIVED fields NEVER appear as user inputs in the wizard
 *
 * These tests are the bridge between the JSONC spec and what
 * the user actually sees in the browser.
 *
 * Spec sources:
 *   - specs/layer0_residency_final.jsonc
 *   - specs/layer1_india_v5_1_final.jsonc
 *   - specs/layer1_us_v2_final.jsonc
 */

// ═══════════════════════════════════════════════════════════════════════
// Layer 0 Gate Tests
// ═══════════════════════════════════════════════════════════════════════

test.describe('Layer 0 — Conditional Field Gates', () => {

  test('Q2 (is_pio_or_oci) hidden when is_indian_citizen=true', async ({ page }) => {
    await page.goto('/');
    await page.waitForSelector('[data-testid="wizard-shell"], .wizard-shell, form', {
      timeout: 15000,
    });

    // Answer Q1: Indian citizen = Yes
    await page.getByRole('button', { name: 'Yes' }).first().click();
    await page.waitForTimeout(800);

    // PIO/OCI question should NOT be in the DOM or should be hidden
    const pioText = page.locator('text=/PIO|OCI|Person of Indian Origin/i');
    const count = await pioText.count();
    if (count > 0) {
      // If present, it should be hidden (display:none or aria-hidden)
      await expect(pioText.first()).not.toBeVisible();
    }
    // count === 0 is also valid (not rendered at all)
  });

  test('Q2 (is_pio_or_oci) visible when is_indian_citizen=false', async ({ page }) => {
    await page.goto('/');
    await page.waitForSelector('[data-testid="wizard-shell"], .wizard-shell, form', {
      timeout: 15000,
    });

    // Answer Q1: Indian citizen = No
    await page.getByRole('button', { name: 'No' }).first().click();
    await page.waitForTimeout(800);

    // Navigate to next question
    const nextBtn = page.locator('button:has-text("Next"), button:has-text("Continue")').first();
    await nextBtn.click().catch(() => {});
    await page.waitForTimeout(800);

    // PIO/OCI question should now be visible
    const pioText = page.locator('text=/PIO|OCI|Person of Indian Origin/i');
    await expect(pioText.first()).toBeVisible({ timeout: 5000 });
  });

  test('Q6 (has_green_card) hidden when is_us_citizen=true', async ({ page }) => {
    await page.goto('/');
    await page.waitForSelector('[data-testid="wizard-shell"], .wizard-shell, form', {
      timeout: 15000,
    });

    // Fill India questions first to get to US section
    await page.getByRole('button', { name: 'Yes' }).first().click(); // Q1: citizen
    await page.waitForTimeout(400);
    const nextBtn = () => page.locator('button:has-text("Next"), button:has-text("Continue")').first();
    await nextBtn().click().catch(() => {});
    await page.waitForTimeout(400);

    // Q3: days
    const daysInput = page.locator('input[type="number"]').first();
    if (await daysInput.count() > 0) {
      await daysInput.fill('45');
      await daysInput.press('Tab');
      await page.waitForTimeout(400);
      await nextBtn().click().catch(() => {});
      await page.waitForTimeout(400);
    }

    // Q4: India income = Yes
    await page.getByRole('button', { name: 'Yes' }).first().click();
    await page.waitForTimeout(400);
    await nextBtn().click().catch(() => {});
    await page.waitForTimeout(400);

    // Q5: US citizen = Yes
    await page.getByRole('button', { name: 'Yes' }).first().click();
    await page.waitForTimeout(800);

    // Green Card question should NOT appear (gate: is_us_citizen=false)
    const gcText = page.locator('text=/Green Card|I-551/i');
    const count = await gcText.count();
    if (count > 0) {
      await expect(gcText.first()).not.toBeVisible();
    }
  });

  test('Q7b (us_days) hidden when was_in_us_this_year=false', async ({ page }) => {
    await page.goto('/');
    await page.waitForSelector('[data-testid="wizard-shell"], .wizard-shell, form', {
      timeout: 15000,
    });

    // Skip to US section by filling India fields
    await page.getByRole('button', { name: 'Yes' }).first().click(); // Q1
    await page.waitForTimeout(300);
    const nextBtn = () => page.locator('button:has-text("Next"), button:has-text("Continue")').first();
    await nextBtn().click().catch(() => {});

    const daysInput = page.locator('input[type="number"]').first();
    if (await daysInput.count() > 0) {
      await daysInput.fill('45');
      await daysInput.press('Tab');
      await page.waitForTimeout(300);
      await nextBtn().click().catch(() => {});
    }

    await page.getByRole('button', { name: 'Yes' }).first().click(); // Q4
    await page.waitForTimeout(300);
    await nextBtn().click().catch(() => {});

    await page.getByRole('button', { name: 'No' }).first().click(); // Q5: not US citizen
    await page.waitForTimeout(300);
    await nextBtn().click().catch(() => {});

    await page.getByRole('button', { name: 'No' }).first().click(); // Q6: no green card
    await page.waitForTimeout(300);
    await nextBtn().click().catch(() => {});

    // Q7: was_in_us = No
    await page.getByRole('button', { name: 'No' }).first().click();
    await page.waitForTimeout(800);

    // us_days input should NOT appear
    const usDaysText = page.locator('text=/how many days.*US|US days/i');
    const count = await usDaysText.count();
    if (count > 0) {
      await expect(usDaysText.first()).not.toBeVisible();
    }
  });
});


// ═══════════════════════════════════════════════════════════════════════
// DERIVED Fields — Must Never Be User Inputs
// ═══════════════════════════════════════════════════════════════════════

test.describe('DERIVED fields never shown as user inputs', () => {

  test('india_flag is not an input field in the wizard', async ({ page }) => {
    await page.goto('/');
    await page.waitForSelector('[data-testid="wizard-shell"], .wizard-shell, form', {
      timeout: 15000,
    });

    // DERIVED fields should never have an input element
    const indiaFlagInput = page.locator('input[name="india_flag"], [data-field="india_flag"] input');
    await expect(indiaFlagInput).toHaveCount(0);
  });

  test('us_flag is not an input field in the wizard', async ({ page }) => {
    await page.goto('/');
    await page.waitForSelector('[data-testid="wizard-shell"], .wizard-shell, form', {
      timeout: 15000,
    });

    const usFlagInput = page.locator('input[name="us_flag"], [data-field="us_flag"] input');
    await expect(usFlagInput).toHaveCount(0);
  });

  test('jurisdiction is not an input field in the wizard', async ({ page }) => {
    await page.goto('/');
    await page.waitForSelector('[data-testid="wizard-shell"], .wizard-shell, form', {
      timeout: 15000,
    });

    const jurisdictionInput = page.locator('input[name="jurisdiction"], [data-field="jurisdiction"] input');
    await expect(jurisdictionInput).toHaveCount(0);
  });
});

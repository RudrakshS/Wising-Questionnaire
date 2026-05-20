import { test, expect, Page } from '@playwright/test';

/**
 * WISING TAX ENGINE — E2E: Layer 0 Wizard Flow (EXHAUSTIVE)
 *
 * Validates the Jurisdiction Router logic against specs/layer0_residency_final.jsonc.
 * Covers:
 *   1. Forward/Backward state persistence
 *   2. Exhaustive Conditional Gating
 *   3. Jurisdiction Routing Cartesian Product
 */

// ── Helpers ──────────────────────────────────────────────────────────

async function openWizard(page: Page) {
  // Navigate and wait for full network idle (React hydrated, onClick attached)
  await page.goto('/', { waitUntil: 'networkidle' });
  
  // Wait for the button to be enabled (not 'Connecting…' state)
  await page.waitForSelector('#btn-start-session:not([disabled])', { timeout: 60000 });
  
  // Click — this triggers POST /api/session, which can take a few seconds
  await page.locator('#btn-start-session').click();
  
  try {
    // Wait for the wizard's first question to appear
    await page.waitForSelector('#is_indian_citizen-yes, #is_indian_citizen-no', { timeout: 15000 });
  } catch (err) {
    console.log("=== TIMEOUT PAGE CONTENT ===");
    console.log(await page.content());
    console.log("============================");
    throw err;
  }
}

async function answerBool(page: Page, fieldPath: string, value: boolean) {
  const id = `#${fieldPath}-${value ? 'yes' : 'no'}`;
  // Wait for the specific button to appear and be clickable
  await page.waitForSelector(id, { state: 'visible', timeout: 60000 });
  await page.locator(id).click();
  // Brief wait for auto-advance or state update
  await page.waitForTimeout(600);
}

async function answerInteger(page: Page, fieldPath: string, value: number) {
  const selector = `input#${fieldPath}`;
  await page.waitForSelector(selector, { state: 'visible', timeout: 60000 });
  const input = page.locator(selector).first();
  await input.fill(String(value));
  await input.press('Enter');
  await page.waitForTimeout(600);
}

async function clickNext(page: Page) {
  const nextBtn = page.locator(
    'button:has-text("Continue →"), button:has-text("Next"), button:has-text("Continue"), button:has-text("Submit")'
  ).first();
  const count = await nextBtn.count();
  if (count > 0 && await nextBtn.isVisible()) {
    await nextBtn.click().catch(() => {});
    await page.waitForTimeout(600);
  }
}

async function clickBack(page: Page) {
  const backBtn = page.locator('button:has-text("← Back"), button:has-text("Back")').first();
  await backBtn.waitFor({ state: 'visible', timeout: 10000 });
  await backBtn.click();
  await page.waitForTimeout(600);
}

// ═══════════════════════════════════════════════════════════════════════
// BLOCK A: Forward/Backward State Persistence & Input Types
// ═══════════════════════════════════════════════════════════════════════

test.describe('Block A: State Persistence & Input Types', () => {
  test.beforeEach(async ({ page }) => {
    page.on('console', msg => {
      console.log(`[BROWSER CONSOLE] ${msg.type()}: ${msg.text()}`);
    });
    page.on('pageerror', err => {
      console.log(`[BROWSER EXCEPTION] ${err.message}\n${err.stack}`);
    });
  });

  test('Boolean navigation and state persistence', async ({ page }) => {
    await openWizard(page);

    // Answer Q1: Yes -> skips PIO, goes to india_days
    await answerBool(page, 'is_indian_citizen', true);
    
    // Expect we are on Q3 (india_days)
    let daysInput = page.locator('input#india_days');
    await expect(daysInput).toBeVisible();

    // Go Back
    await clickBack(page);

    // Expect we are back on Q1 and it retains 'Yes' (selected class)
    const yesBtn = page.locator('#is_indian_citizen-yes');
    await expect(yesBtn).toHaveClass(/selected/);

    // Change answer to No -> goes to PIO
    await answerBool(page, 'is_indian_citizen', false);
    
    // Expect Q2 (is_pio_or_oci) to appear
    const pioYes = page.locator('#is_pio_or_oci-yes');
    await expect(pioYes).toBeVisible();
  });

  test('Integer navigation and state persistence', async ({ page }) => {
    await openWizard(page);

    await answerBool(page, 'is_indian_citizen', true);
    
    // Enter days = 45
    await answerInteger(page, 'india_days', 45);

    // We are now on Q4 (has_india_source_income)
    await expect(page.locator('#has_india_source_income_or_assets-yes')).toBeVisible();

    // Go Back
    await clickBack(page);

    // Expect days to still be 45
    const daysInput = page.locator('input#india_days');
    await expect(daysInput).toHaveValue('45');

    // Change to 0
    await answerInteger(page, 'india_days', 0);
    
    // Successfully moved forward again
    await expect(page.locator('#has_india_source_income_or_assets-yes')).toBeVisible();
  });
});

// ═══════════════════════════════════════════════════════════════════════
// BLOCK B: Exhaustive Conditional Gating
// ═══════════════════════════════════════════════════════════════════════

test.describe('Block B: Exhaustive Conditional Gating', () => {

  test('Gate 1: is_pio_or_oci only visible if is_indian_citizen=false', async ({ page }) => {
    await openWizard(page);
    
    // TRUE case -> Hidden
    await answerBool(page, 'is_indian_citizen', true);
    await expect(page.locator('#is_pio_or_oci-yes')).toHaveCount(0);
    await clickBack(page);

    // FALSE case -> Visible
    await answerBool(page, 'is_indian_citizen', false);
    await expect(page.locator('#is_pio_or_oci-yes')).toBeVisible();
  });

  test('Gate 4 & 5: liable_to_tax & left_india only visible if is_indian_citizen=true', async ({ page }) => {
    await openWizard(page);
    
    // FALSE case -> Hidden
    await answerBool(page, 'is_indian_citizen', false);
    await answerBool(page, 'is_pio_or_oci', false);
    await answerInteger(page, 'india_days', 0);
    await answerBool(page, 'has_india_source_income_or_assets', false);
    await answerBool(page, 'is_us_citizen', false);
    await answerBool(page, 'has_green_card', false);
    await answerBool(page, 'was_in_us_this_year', false);
    await answerBool(page, 'has_us_source_income_or_assets', false);
    
    // Ensure we reached the end without seeing Q8 or Q9
    await expect(page.locator('#liable_to_tax_in_another_country-yes')).toHaveCount(0);
    await expect(page.locator('#left_india_for_employment_this_year-yes')).toHaveCount(0);
    
    // Re-test with TRUE case -> Visible
    await openWizard(page);
    await answerBool(page, 'is_indian_citizen', true);
    await answerInteger(page, 'india_days', 0);
    await answerBool(page, 'has_india_source_income_or_assets', false);
    await answerBool(page, 'is_us_citizen', false);
    await answerBool(page, 'has_green_card', false);
    await answerBool(page, 'was_in_us_this_year', false);
    await answerBool(page, 'has_us_source_income_or_assets', false);

    // Now Q8 and Q9 should appear because is_indian_citizen=true
    await expect(page.locator('#liable_to_tax_in_another_country-yes')).toBeVisible();
    await answerBool(page, 'liable_to_tax_in_another_country', false);
    
    await expect(page.locator('#left_india_for_employment_this_year-yes')).toBeVisible();
  });

  test('Gate 2: has_green_card only visible if is_us_citizen=false', async ({ page }) => {
    await openWizard(page);
    // Skip India
    await answerBool(page, 'is_indian_citizen', true);
    await answerInteger(page, 'india_days', 0);
    await answerBool(page, 'has_india_source_income_or_assets', false);
    
    // TRUE case -> Hidden
    await answerBool(page, 'is_us_citizen', true);
    await expect(page.locator('#has_green_card-yes')).toHaveCount(0);
    await clickBack(page);

    // FALSE case -> Visible
    await answerBool(page, 'is_us_citizen', false);
    await expect(page.locator('#has_green_card-yes')).toBeVisible();
  });

  test('Gate 3: us_days only visible if was_in_us_this_year=true', async ({ page }) => {
    await openWizard(page);
    // Skip India & US Citizen/GC
    await answerBool(page, 'is_indian_citizen', true);
    await answerInteger(page, 'india_days', 0);
    await answerBool(page, 'has_india_source_income_or_assets', false);
    await answerBool(page, 'is_us_citizen', false);
    await answerBool(page, 'has_green_card', false);
    
    // FALSE case -> Hidden
    await answerBool(page, 'was_in_us_this_year', false);
    await expect(page.locator('input#us_days')).toHaveCount(0);
    await clickBack(page);

    // TRUE case -> Visible
    await answerBool(page, 'was_in_us_this_year', true);
    await expect(page.locator('input#us_days')).toBeVisible();
  });

  test('DERIVED fields never shown as user inputs', async ({ page }) => {
    await openWizard(page);
    await expect(page.locator('input#india_flag, [name="india_flag"]')).toHaveCount(0);
    await expect(page.locator('input#us_flag, [name="us_flag"]')).toHaveCount(0);
    await expect(page.locator('input#jurisdiction, [name="jurisdiction"]')).toHaveCount(0);
  });
});

// ═══════════════════════════════════════════════════════════════════════
// BLOCK C: Jurisdiction Routing Outcomes (Cartesian Product)
// ═══════════════════════════════════════════════════════════════════════

test.describe('Block C: Jurisdiction Routing Outcomes', () => {

  const routeTo = async (page: Page, fields: Record<string, any>) => {
    await openWizard(page);
    // Ordered sequence of execution
    if (fields.is_indian_citizen !== undefined) await answerBool(page, 'is_indian_citizen', fields.is_indian_citizen);
    if (fields.is_pio_or_oci !== undefined) await answerBool(page, 'is_pio_or_oci', fields.is_pio_or_oci);
    if (fields.india_days !== undefined) await answerInteger(page, 'india_days', fields.india_days);
    if (fields.has_india_source_income_or_assets !== undefined) await answerBool(page, 'has_india_source_income_or_assets', fields.has_india_source_income_or_assets);
    
    if (fields.is_us_citizen !== undefined) await answerBool(page, 'is_us_citizen', fields.is_us_citizen);
    if (fields.has_green_card !== undefined) await answerBool(page, 'has_green_card', fields.has_green_card);
    if (fields.was_in_us_this_year !== undefined) await answerBool(page, 'was_in_us_this_year', fields.was_in_us_this_year);
    if (fields.us_days !== undefined) await answerInteger(page, 'us_days', fields.us_days);
    if (fields.has_us_source_income_or_assets !== undefined) await answerBool(page, 'has_us_source_income_or_assets', fields.has_us_source_income_or_assets);
    
    if (fields.liable_to_tax_in_another_country !== undefined) await answerBool(page, 'liable_to_tax_in_another_country', fields.liable_to_tax_in_another_country);
    if (fields.left_india_for_employment_this_year !== undefined) await answerBool(page, 'left_india_for_employment_this_year', fields.left_india_for_employment_this_year);
  };

  test('Outcome: NONE (Foreign national with no ties)', async ({ page }) => {
    await routeTo(page, {
      is_indian_citizen: false, is_pio_or_oci: false, india_days: 0, has_india_source_income_or_assets: false,
      is_us_citizen: false, has_green_card: false, was_in_us_this_year: false, has_us_source_income_or_assets: false
    });
    const noneState = page.locator('text=/no jurisdiction|manual review|not applicable/i');
    await expect(noneState.first()).toBeVisible();
  });

  test('Outcome: INDIA_ONLY (Triggered by citizenship)', async ({ page }) => {
    await routeTo(page, {
      is_indian_citizen: true, india_days: 0, has_india_source_income_or_assets: false,
      is_us_citizen: false, has_green_card: false, was_in_us_this_year: false, has_us_source_income_or_assets: false,
      liable_to_tax_in_another_country: false, left_india_for_employment_this_year: false
    });
    // Layer 1 India should load (Residency Section)
    const residencySection = page.locator('text=/Residency Detail|Basic Residency/i');
    await expect(residencySection.first()).toBeVisible();
    const dualPill = page.locator('text=/🇮🇳 India/i');
    await expect(dualPill.first()).toBeVisible();
  });

  test('Outcome: INDIA_ONLY (Triggered by days > 0)', async ({ page }) => {
    await routeTo(page, {
      is_indian_citizen: false, is_pio_or_oci: false, india_days: 45, has_india_source_income_or_assets: false,
      is_us_citizen: false, has_green_card: false, was_in_us_this_year: false, has_us_source_income_or_assets: false
    });
    await expect(page.locator('text=/Residency Detail|Basic Residency/i').first()).toBeVisible();
  });

  test('Outcome: US_ONLY (Triggered by citizenship)', async ({ page }) => {
    await routeTo(page, {
      is_indian_citizen: false, is_pio_or_oci: false, india_days: 0, has_india_source_income_or_assets: false,
      is_us_citizen: true, was_in_us_this_year: false, has_us_source_income_or_assets: false
    });
    // Layer 1 US should load
    const usSection = page.locator('text=/US Residency|Substantial Presence/i');
    await expect(usSection.first()).toBeVisible();
  });

  test('Outcome: US_ONLY (Triggered by days > 0)', async ({ page }) => {
    await routeTo(page, {
      is_indian_citizen: false, is_pio_or_oci: false, india_days: 0, has_india_source_income_or_assets: false,
      is_us_citizen: false, has_green_card: false, was_in_us_this_year: true, us_days: 120, has_us_source_income_or_assets: false
    });
    await expect(page.locator('text=/US Residency|Substantial Presence/i').first()).toBeVisible();
  });

  test('Outcome: DUAL (Indian citizen + US Green Card)', async ({ page }) => {
    await routeTo(page, {
      is_indian_citizen: true, india_days: 0, has_india_source_income_or_assets: false,
      is_us_citizen: false, has_green_card: true, was_in_us_this_year: false, has_us_source_income_or_assets: false,
      liable_to_tax_in_another_country: false, left_india_for_employment_this_year: false
    });
    // Both Layer 1 sections should be active
    const dualPill = page.locator('text=/🇮🇳🇺🇸 Dual/i');
    await expect(dualPill.first()).toBeVisible();
  });

  test('Outcome: DUAL (PIO + US source income)', async ({ page }) => {
    await routeTo(page, {
      is_indian_citizen: false, is_pio_or_oci: true, india_days: 0, has_india_source_income_or_assets: false,
      is_us_citizen: false, has_green_card: false, was_in_us_this_year: false, has_us_source_income_or_assets: true
    });
    await expect(page.locator('text=/🇮🇳🇺🇸 Dual/i').first()).toBeVisible();
  });

});

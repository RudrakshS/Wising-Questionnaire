# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: e2e_layer0_wizard.spec.ts >> Block B: Exhaustive Conditional Gating >> Gate 4 & 5: liable_to_tax & left_india only visible if is_indian_citizen=true
- Location: tests\e2e_layer0_wizard.spec.ts:215:7

# Error details

```
Error: page.goto: net::ERR_CONNECTION_REFUSED at http://localhost:3000/
Call log:
  - navigating to "http://localhost:3000/", waiting until "networkidle"

```

# Test source

```ts
  1   | import { test, expect, Page } from '@playwright/test';
  2   | 
  3   | /**
  4   |  * WISING TAX ENGINE — E2E: Layer 0 Wizard Flow (EXHAUSTIVE)
  5   |  *
  6   |  * Validates the Jurisdiction Router logic against specs/layer0_residency_final.jsonc.
  7   |  * 
  8   |  * DESIGN SPECIFICATIONS:
  9   |  * 1. Fully parallel independent evaluation of india_flag and us_flag.
  10  |  * 2. Uses robust `[id="layer0.field_path-yes"]` attribute selectors to prevent CSS dot-escaping issues.
  11  |  * 3. Gracefully handles auto-advance, manual continue button clicks, and lock alert modal dismissals.
  12  |  */
  13  | 
  14  | function getFieldLocator(page: Page, fieldPath: string) {
  15  |   return page.locator(`input[id="layer0.${fieldPath}"], [id="layer0.${fieldPath}-yes"], [id="layer0.${fieldPath}-no"]`).first();
  16  | }
  17  | 
  18  | async function openWizard(page: Page) {
  19  |   // Navigate and wait for full network idle (React hydrated, onClick attached)
> 20  |   await page.goto('/', { waitUntil: 'networkidle' });
      |              ^ Error: page.goto: net::ERR_CONNECTION_REFUSED at http://localhost:3000/
  21  |   
  22  |   // Wait for the button to be enabled (not 'Connecting…' state)
  23  |   await page.waitForSelector('#btn-start-session:not([disabled])', { timeout: 60000 });
  24  |   
  25  |   // Click — this triggers POST /api/session, which can take a few seconds
  26  |   await page.locator('#btn-start-session').click();
  27  |   
  28  |   // Wait for the wizard's first question to appear
  29  |   await page.waitForSelector('[id="layer0.is_indian_citizen-yes"], [id="layer0.is_indian_citizen-no"]', { timeout: 90000 });
  30  | }
  31  | 
  32  | async function answerBool(page: Page, fieldPath: string, value: boolean, nextFieldPath?: string) {
  33  |   const fullFieldPath = `layer0.${fieldPath}`;
  34  |   const buttonSelector = `[id="${fullFieldPath}-${value ? 'yes' : 'no'}"]`;
  35  |   
  36  |   // Wait for the button to be visible
  37  |   await page.waitForSelector(buttonSelector, { state: 'visible', timeout: 30000 });
  38  |   
  39  |   // Set up PATCH response promise before click
  40  |   const responsePromise = page.waitForResponse(
  41  |     response => response.url().includes('/api/profile/') && response.request().method() === 'PATCH',
  42  |     { timeout: 30000 }
  43  |   ).catch(() => null);
  44  | 
  45  |   await page.locator(buttonSelector).click();
  46  |   
  47  |   // Wait for response and React paint
  48  |   await responsePromise;
  49  |   await page.waitForTimeout(400);
  50  |   
  51  |   // Dismiss any lock alert that might have popped up
  52  |   const dismissBtn = page.locator('#btn-dismiss-lock-alert');
  53  |   if (await dismissBtn.count() > 0 && await dismissBtn.isVisible()) {
  54  |     await dismissBtn.click();
  55  |     await page.waitForTimeout(400);
  56  |   }
  57  |   
  58  |   // Check next field navigation
  59  |   if (nextFieldPath) {
  60  |     const nextLocator = getFieldLocator(page, nextFieldPath);
  61  |     const isNextVisible = await nextLocator.isVisible();
  62  |     if (!isNextVisible) {
  63  |       const nextBtn = page.locator('.btn-nav.btn-continue').first();
  64  |       await expect(nextBtn).toBeEnabled({ timeout: 5000 });
  65  |       await nextBtn.click();
  66  |     }
  67  |     await expect(nextLocator).toBeVisible({ timeout: 15000 });
  68  |   } else {
  69  |     const isStillHere = await page.locator(buttonSelector).isVisible();
  70  |     if (isStillHere) {
  71  |       const nextBtn = page.locator('.btn-nav.btn-continue').first();
  72  |       await expect(nextBtn).toBeEnabled({ timeout: 5000 });
  73  |       await nextBtn.click();
  74  |     }
  75  |   }
  76  | }
  77  | 
  78  | async function answerInteger(page: Page, fieldPath: string, value: number, nextFieldPath?: string) {
  79  |   const fullFieldPath = `layer0.${fieldPath}`;
  80  |   const inputSelector = `input[id="${fullFieldPath}"]`;
  81  |   
  82  |   await page.waitForSelector(inputSelector, { state: 'visible', timeout: 30000 });
  83  |   
  84  |   // Set up PATCH response promise before Enter
  85  |   const responsePromise = page.waitForResponse(
  86  |     response => response.url().includes('/api/profile/') && response.request().method() === 'PATCH',
  87  |     { timeout: 30000 }
  88  |   ).catch(() => null);
  89  | 
  90  |   await page.locator(inputSelector).fill(value.toString());
  91  |   await page.locator(inputSelector).press('Enter');
  92  |   
  93  |   // Wait for response and React paint
  94  |   await responsePromise;
  95  |   await page.waitForTimeout(400);
  96  |   
  97  |   // Dismiss any lock alert that might have popped up
  98  |   const dismissBtn = page.locator('#btn-dismiss-lock-alert');
  99  |   if (await dismissBtn.count() > 0 && await dismissBtn.isVisible()) {
  100 |     await dismissBtn.click();
  101 |     await page.waitForTimeout(400);
  102 |   }
  103 | 
  104 |   // Check next field navigation
  105 |   if (nextFieldPath) {
  106 |     const nextLocator = getFieldLocator(page, nextFieldPath);
  107 |     const isNextVisible = await nextLocator.isVisible();
  108 |     if (!isNextVisible) {
  109 |       const nextBtn = page.locator('.btn-nav.btn-continue').first();
  110 |       await expect(nextBtn).toBeEnabled({ timeout: 5000 });
  111 |       await nextBtn.click();
  112 |     }
  113 |     await expect(nextLocator).toBeVisible({ timeout: 15000 });
  114 |   } else {
  115 |     const isStillHere = await page.locator(inputSelector).isVisible();
  116 |     if (isStillHere) {
  117 |       const nextBtn = page.locator('.btn-nav.btn-continue').first();
  118 |       await expect(nextBtn).toBeEnabled({ timeout: 5000 });
  119 |       await nextBtn.click();
  120 |     }
```
import { defineConfig, devices } from '@playwright/test';

/**
 * WISING TAX ENGINE — Playwright E2E Configuration
 *
 * Tests validate that the frontend wizard correctly renders
 * conditional fields, lock banners, and jurisdiction routing
 * as defined in the JSONC spec files.
 *
 * Prerequisites:
 *   docker-compose up (db + backend + frontend)
 *   npx playwright install chromium
 */
export default defineConfig({
  testDir: './tests',
  fullyParallel: false,  // Sequential — wizard state is stateful
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: 1,  // Single worker — tests share browser context
  timeout: 120000,  // 2 minutes global timeout
  expect: {
    timeout: 30000, // 30 seconds expect timeout
  },

  reporter: [
    ['html', { open: 'never' }],
    ['json', { outputFile: 'test-results/results.json' }],
    ['list'],
  ],

  use: {
    baseURL: 'http://localhost:3000',
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
  },

  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],

  /* Start the full stack before running tests */
  // Uncomment if you want Playwright to auto-start services:
  // webServer: {
  //   command: 'docker-compose up',
  //   url: 'http://localhost:3000',
  //   reuseExistingServer: true,
  //   timeout: 120 * 1000,
  // },
});

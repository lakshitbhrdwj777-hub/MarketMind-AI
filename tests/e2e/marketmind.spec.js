import { expect, test } from '@playwright/test';

const ADMIN_EMAIL = process.env.E2E_ADMIN_EMAIL || 'admin@marketmind.local';
const ADMIN_PASSWORD = process.env.E2E_ADMIN_PASSWORD || 'ChangeMeAdmin!123';

test.describe('MarketMind AI End-to-End Journeys', () => {
  test('login, navigate modules, search products, view gaps, chat advisor, generate report', async ({ page }) => {
    await page.goto('/login');
    await expect(page.getByText('MarketMind AI')).toBeVisible();

    await page.getByLabel(/work email/i).fill(ADMIN_EMAIL);
    await page.getByLabel(/password/i).fill(ADMIN_PASSWORD);
    await page.getByRole('button', { name: /sign in/i }).click();

    await expect(page.getByText('Products Analysed')).toBeVisible();

    // Product Explorer search
    await page.getByRole('link', { name: /product explorer/i }).click();
    await page.getByLabel(/search products/i).fill('NovaPhone');
    await page.getByRole('button', { name: /^search$/i }).click();
    await expect(page.getByText(/NovaPhone X1/i)).toBeVisible();

    // Competitor Analysis
    await page.getByRole('link', { name: /competitor analysis/i }).click();
    await expect(page.getByText('Product Feature Coverage Matrix')).toBeVisible();

    // Pricing Intelligence
    await page.getByRole('link', { name: /pricing intelligence/i }).click();
    await expect(page.getByText('Pricing Positioning & Opportunities')).toBeVisible();

    // Product Gaps
    await page.getByRole('link', { name: /product gaps/i }).click();
    await expect(page.getByText('Evidence-Scored Product Gap Register')).toBeVisible();

    // AI Market Advisor
    await page.getByRole('link', { name: /ai market advisor/i }).click();
    await page.getByLabel(/ask ai market advisor/i).fill('What features are customers requesting?');
    await page.getByRole('button', { name: /send/i }).click();
    await expect(page.getByText(/demo|requested|gap/i).first()).toBeVisible();

    // Reports
    await page.getByRole('link', { name: /reports/i }).click();
    await page.getByLabel(/report title/i).fill('E2E Smoke Report');
    await page.getByRole('button', { name: /generate report/i }).click();
    await expect(page.getByText('E2E Smoke Report')).toBeVisible();
  });

  test('admin CSV upload validation workflow', async ({ page }) => {
    await page.goto('/login');
    await page.getByLabel(/work email/i).fill(ADMIN_EMAIL);
    await page.getByLabel(/password/i).fill(ADMIN_PASSWORD);
    await page.getByRole('button', { name: /sign in/i }).click();

    await page.getByRole('link', { name: /admin panel/i }).click();
    await page.getByRole('button', { name: /csv \/ excel upload/i }).click();
    await expect(page.getByText('Manual CSV / Excel Dataset Upload')).toBeVisible();
  });
});

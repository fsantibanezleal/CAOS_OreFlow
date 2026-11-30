import { chromium } from 'playwright';

const base = process.env.OF_BASE || 'http://127.0.0.1:4914';
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
const errors = [];
page.on('pageerror', error => errors.push(String(error)));
page.on('console', message => { if (message.type() === 'error') errors.push(message.text()); });
try {
  await page.goto(`${base}/app?case=gold_free_milling&view=separation`, { waitUntil: 'networkidle', timeout: 90000 });
  await page.waitForSelector('.of-readout-item strong', { timeout: 90000 });
  await page.waitForSelector('.of-gravity-response', { timeout: 60000 });
  const recovery = page.locator('.of-readout-item').first().locator('strong');
  const authored = await recovery.textContent();
  await page.locator('.of-gravity-response > details > summary').click();
  await page.locator('.of-gravity-response textarea').fill('size_um,capture_fraction\n10,0.02\n25,0.04\n75,0.06\n150,0.08\n1000,0.10');
  await page.getByRole('button', { name: 'Apply measured response' }).click();
  await page.waitForFunction(previous => document.querySelector('.of-readout-item strong')?.textContent !== previous, authored, { timeout: 60000 });
  const measured = await recovery.textContent();
  const query = new URL(page.url()).searchParams.get('gravity');
  await page.waitForSelector('.of-gravity-response [data-plot]', { timeout: 30000 });
  const plotted = await page.locator('.of-gravity-response [data-plot]').count();
  const changed = measured !== authored && Boolean(query) && plotted === 1;
  if (!changed) throw new Error(JSON.stringify({ authored, measured, query, plotted }));
  await page.getByRole('button', { name: 'Use case response' }).click();
  await page.waitForFunction(previous => document.querySelector('.of-readout-item strong')?.textContent === previous, authored, { timeout: 60000 });
  await page.locator('.of-focus-open').click();
  await page.waitForSelector('.caos-focus-shell', { timeout: 60000 });
  await page.locator('.caos-focus-shell').getByRole('button', { name: 'Controls' }).click();
  const focusEditor = await page.locator('.caos-focus-shell .of-gravity-response').count();
  if (focusEditor !== 1 || errors.length) throw new Error(JSON.stringify({ focusEditor, errors }));
  console.log(JSON.stringify({ passed: true, authored, measured, reset: true, sharedCurve: query, focusEditor, consoleErrors: errors.length }));
} finally {
  await browser.close();
}

import { expect, test } from '@playwright/test'

const widths = [1440, 768, 390]
const screens = [
  ['ダッシュボード', 'ダッシュボード'],
  ['観測領域', '観測領域'],
  ['社会ロードマップ', '移行を見つめる'],
  ['マイルストーン', 'マイルストーン'],
  ['方法論・データ', '方法論・データ'],
] as const

for (const width of widths) {
  test(`公開サイト ${width}px`, async ({ page }) => {
    const consoleErrors: string[] = []
    const failedRequests: string[] = []
    page.on('console', (message) => { if (message.type() === 'error') consoleErrors.push(message.text()) })
    page.on('requestfailed', (request) => failedRequests.push(`${request.url()} ${request.failure()?.errorText ?? ''}`))
    page.on('response', (response) => { if (response.status() >= 400) failedRequests.push(`${response.status()} ${response.url()}`) })
    await page.setViewportSize({ width, height: 1000 })
    const started = Date.now()
    await page.goto('./', { waitUntil: 'networkidle' })
    await expect(page.locator('.breadcrumbs strong')).toHaveText('ダッシュボード')
    await expect(page.locator('.demo-pill').first()).toBeVisible()
    await expect(page.getByText('出典付きの実測値。')).toBeVisible()
    expect(await page.locator('svg.recharts-surface').count()).toBeGreaterThan(0)
    expect(await page.locator('body').evaluate((element) => Number.parseFloat(getComputedStyle(element).fontSize))).toBeGreaterThanOrEqual(12)
    await page.screenshot({ path: `browser-artifacts/${width}-overview.png`, fullPage: true })
    const initialMs = Date.now() - started
    const documentWidth = await page.evaluate(() => document.documentElement.scrollWidth)
    expect(documentWidth).toBeLessThanOrEqual(width)
    expect(await page.locator('.observed-card').count()).toBe(3)

    for (const [label, heading] of screens.slice(1)) {
      if (width <= 680) await page.getByRole('button', { name: 'メニューを開く' }).click()
      await page.getByRole('button', { name: new RegExp(label) }).click()
      await expect(page.locator('.breadcrumbs strong')).toHaveText(label)
      await expect(page.getByText(new RegExp(heading)).first()).toBeVisible()
      await page.screenshot({ path: `browser-artifacts/${width}-${label}.png`, fullPage: true })
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width)
    }
    if (width <= 680) await page.getByRole('button', { name: 'メニューを開く' }).click()
    await page.getByRole('button', { name: 'ダッシュボード' }).click()
    await page.getByLabel('対象地域').selectOption('EU')
    await expect(page.getByText('この地域の系列は未収録です').first()).toBeVisible()
    await page.getByRole('button', { name: 'ライトモードに切り替え' }).click()
    await expect(page.locator('.app')).toHaveClass(/theme-light/)
    await page.getByRole('button', { name: 'ダークモードに切り替え' }).click()
    await expect(page.locator('.app')).toHaveClass(/theme-dark/)
    await page.reload({ waitUntil: 'networkidle' })
    await expect(page.locator('.breadcrumbs strong')).toHaveText('ダッシュボード')
    expect(consoleErrors).toEqual([])
    expect(failedRequests).toEqual([])
    console.log(JSON.stringify({ width, initial_load_ms: initialMs, scroll_width: documentWidth, chart_count: await page.locator('svg.recharts-surface').count(), console_errors: consoleErrors, failed_requests: failedRequests }))
  })
}

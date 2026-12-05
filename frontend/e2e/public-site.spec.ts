import { expect, test } from '@playwright/test'

const widths = [1440, 768, 390]
const screens = [
  ['ダッシュボード', 'ダッシュボード'],
  ['観測領域', '観測領域'],
  ['社会ロードマップ', '移行を見つめる'],
  ['マイルストーン', 'マイルストーン'],
  ['移行仮説', '知的労働の供給制約'],
  ['Abundance Radar', '観測された変化'],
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
    await expect(page.getByRole('heading', { name: /METR time horizon/ })).toBeVisible()
    await expect(page.locator('.labor-grid').getByText('実質賃金の前年同月比', { exact: false }).first()).toBeVisible()
    await expect(page.locator('.labor-grid').getByText('実質賃金指数', { exact: false }).first()).toBeVisible()
    expect(await page.locator('svg.recharts-surface').count()).toBeGreaterThan(0)
    expect(await page.locator('body').evaluate((element) => Number.parseFloat(getComputedStyle(element).fontSize))).toBeGreaterThanOrEqual(12)
    await page.screenshot({ path: `browser-artifacts/${width}-overview.png`, fullPage: true })
    const initialMs = Date.now() - started
    const documentWidth = await page.evaluate(() => document.documentElement.scrollWidth)
    const overflow = await page.evaluate(() => [...document.querySelectorAll('body *')].map((element) => {
      const rect = element.getBoundingClientRect()
      return { tag: element.tagName, className: typeof element.className === 'string' ? element.className : '', right: Math.round(rect.right), width: Math.round(rect.width), scrollWidth: element.scrollWidth }
    }).filter((element) => element.right > window.innerWidth + 1).slice(0, 20))
    if (documentWidth > width) {
      const ancestors = await page.locator('.metr-table').evaluate((element) => {
        const rows = []
        let current: Element | null = element
        while (current) {
          const rect = current.getBoundingClientRect()
          const style = getComputedStyle(current)
          rows.push({ tag: current.tagName, className: typeof current.className === 'string' ? current.className : '', left: Math.round(rect.left), right: Math.round(rect.right), width: Math.round(rect.width), scrollWidth: current.scrollWidth, overflowX: style.overflowX, minWidth: style.minWidth })
          current = current.parentElement
        }
        return rows
      })
      console.log(JSON.stringify({ width, documentWidth, overflow, ancestors }))
    }
    expect(documentWidth).toBeLessThanOrEqual(width)
    expect(await page.locator('[aria-labelledby="observed-title"] .observed-card').count()).toBe(3)
    await expect(page.getByRole('img', { name: /METR-Horizon-v1\.1 p50 time horizon/ })).toBeVisible()
    await page.getByLabel('METRベンチマーク版').selectOption('1.0')
    await expect(page.getByRole('img', { name: /METR-Horizon-v1\.0 p50 time horizon/ })).toBeVisible()
    await page.getByLabel('成功確率').selectOption('0.8')
    await expect(page.getByRole('img', { name: /METR-Horizon-v1\.0 p80 time horizon/ })).toBeVisible()
    await page.getByLabel('METRベンチマーク版').selectOption('1.1')
    await page.getByLabel('成功確率').selectOption('0.5')

    for (const [label, heading] of screens.slice(1)) {
      if (width <= 680) await page.getByRole('button', { name: 'メニューを開く' }).click()
      await page.getByRole('button', { name: new RegExp(label) }).click()
      await expect(page.locator('.breadcrumbs strong')).toHaveText(label)
      await expect(page.getByText(new RegExp(heading)).first()).toBeVisible()
      if (label === 'Abundance Radar') {
        await expect(page.getByRole('heading', { name: '記録された観測シグナル。' })).toBeVisible()
        await expect(page.getByLabel('通知レベル')).toBeVisible()
        await expect(page.getByLabel('シグナルレビュー状態')).toBeVisible()
        await expect(page.getByText('自動生成記録は未レビューです。')).toBeVisible()
      }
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

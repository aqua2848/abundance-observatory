import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './e2e',
  retries: 0,
  reporter: 'list',
  use: {
    baseURL: 'https://aqua2848.github.io/abundance-observatory/',
    screenshot: 'off',
    trace: 'retain-on-failure',
  },
  outputDir: 'browser-artifacts',
})

import { homedir } from 'node:os'
import { join } from 'node:path'
import { defineConfig } from '@playwright/test'

// Test logins live outside the repo. Variables you set yourself win over this file.
try {
  process.loadEnvFile(process.env.E2E_ENV_FILE ?? join(homedir(), '.config', 'evergro', 'e2e.env'))
} catch {
  // No file: the tests that need a login are skipped
}

export default defineConfig({
  testDir: './e2e',
  use: {
    baseURL: process.env.E2E_BASE_URL ?? 'http://evergro.local:8000',
    // Scrollbars stay visible in headless Chromium, so a white scrollbar strip on a page can be seen and tested
    launchOptions: { ignoreDefaultArgs: ['--hide-scrollbars'] },
  },
})

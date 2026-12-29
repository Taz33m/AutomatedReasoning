import { defineConfig } from '@playwright/test'

const api = new URL(process.env.PROVER_URL ?? 'http://127.0.0.1:5000')
const baseURL = 'http://127.0.0.1:4250'

export default defineConfig({
  testDir: 'tests',
  workers: 1,
  use: {
    baseURL,
    channel: process.env.PLAYWRIGHT_CHROMIUM_CHANNEL ?? 'chromium',
    viewport: { width: 1380, height: 850 },
  },
  webServer: [
    {
      command: 'python ../backend/api.py',
      env: { PORT: api.port },
      url: new URL('/api/health', api).href,
    },
    {
      command: 'npm run start -- --port 4250',
      url: baseURL,
    },
  ],
})

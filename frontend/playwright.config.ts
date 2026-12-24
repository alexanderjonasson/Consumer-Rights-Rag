import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  testDir: './e2e',
  projects: [
    {
      name: 'app',
      testMatch: 'ask.spec.ts',
      use: { ...devices['Desktop Chrome'], baseURL: 'http://localhost:5173' },
    },
    {
      name: 'demo',
      testMatch: 'demo.spec.ts',
      use: { ...devices['Desktop Chrome'], baseURL: 'http://localhost:5183' },
    },
  ],
  // The tests mock /api, and the demo has none, so only Vite is needed
  webServer: [
    { command: 'npm run dev', url: 'http://localhost:5173', reuseExistingServer: !process.env.CI },
    {
      command: 'npm run dev -- --mode demo --port 5183 --strictPort',
      url: 'http://localhost:5183',
      reuseExistingServer: !process.env.CI,
    },
  ],
})

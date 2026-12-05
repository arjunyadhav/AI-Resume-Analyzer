import { defineConfig } from '@playwright/test'

const port = Number(process.env.RESUME_TEST_PORT || 8010)
const baseURL = 'http://127.0.0.1:' + port
const python = process.env.PYTHON_EXECUTABLE ? '"' + process.env.PYTHON_EXECUTABLE + '"' : 'python'

export default defineConfig({
  testDir: './e2e',
  use: {
    baseURL,
    launchOptions: process.env.BROWSER_EXECUTABLE ? { executablePath: process.env.BROWSER_EXECUTABLE } : {},
  },
  webServer: {
    command: python + ' -m uvicorn app.main:app --app-dir ../backend --port ' + port,
    url: baseURL + '/api/health',
    reuseExistingServer: false,
  },
})


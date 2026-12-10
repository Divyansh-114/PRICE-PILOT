import { existsSync } from 'node:fs'
import { resolve } from 'node:path'
import { defineConfig } from '@playwright/test'

const windowsPython = resolve('../.venv-price-pilot/Scripts/python.exe')
const interpreter = existsSync(windowsPython) ? '"' + windowsPython + '"' : 'python'
const localDatabase = resolve('../runtime/playwright-local.sqlite3').replaceAll('\\', '/')
const edge = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'
const apiOrigin = 'http://127.0.0.1:8014'
const webOrigin = 'http://127.0.0.1:5174'

export default defineConfig({
  testDir: './tests',
  testMatch: '**/*.e2e.test.ts',
  timeout: 75_000,
  workers: 1,
  fullyParallel: false,
  use: { baseURL: webOrigin, channel: !process.env.CI && existsSync(edge) ? 'msedge' : undefined,
    viewport: {width:1440,height:1000}, screenshot:'only-on-failure', trace:'retain-on-failure' },
  webServer: [
    {
      command: interpreter + ' -m uvicorn app.main:app --app-dir ../backend --host 127.0.0.1 --port 8014',
      url: apiOrigin + '/api/v1/health',
      timeout: 120_000,
      reuseExistingServer: false,
      env: { PILOT_DATABASE_URL: 'sqlite:///'+localDatabase, PILOT_ENVIRONMENT:'local', PILOT_RATE_LIMIT_ENABLED:'false',
        PILOT_ORIGINS: JSON.stringify([webOrigin]) },
    },
    { command: 'npm run dev -- --port 5174 --strictPort', url:webOrigin, timeout:75_000, reuseExistingServer:false,
      env:{PILOT_VITE_PROXY_TARGET:apiOrigin} },
  ],
})

import { existsSync } from 'node:fs'
import { resolve } from 'node:path'
import { defineConfig } from '@playwright/test'

const windowsPython = resolve('../.venv-price-pilot/Scripts/python.exe')
const interpreter = existsSync(windowsPython) ? '"' + windowsPython + '"' : 'python'
const edge = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'
const apiPort = process.env.PILOT_E2E_API_PORT || '8014'
const webPort = process.env.PILOT_E2E_WEB_PORT || '5174'
const apiOrigin = 'http://127.0.0.1:' + apiPort
const webOrigin = 'http://127.0.0.1:' + webPort
const localDatabase = resolve('../runtime/playwright-'+apiPort+'.sqlite3').replaceAll('\\', '/')
const deployedUrl = process.env.PILOT_E2E_URL
const viteScript = process.env.PILOT_E2E_BUILT === 'true' ? 'preview' : 'dev'

export default defineConfig({
  testDir: './tests',
  testMatch: '**/*.e2e.test.ts',
  timeout: 75_000,
  expect: { timeout: deployedUrl ? 15_000 : 5_000 },
  workers: 1,
  fullyParallel: false,
  use: { baseURL: deployedUrl || webOrigin, channel: !process.env.CI && existsSync(edge) ? 'msedge' : undefined,
    viewport: {width:1440,height:1000}, screenshot:'only-on-failure', trace:'retain-on-failure' },
  webServer: deployedUrl ? undefined : [
    {
      command: interpreter + ' -m uvicorn app.main:app --app-dir ../backend --host 127.0.0.1 --port ' + apiPort,
      url: apiOrigin + '/api/v1/health',
      timeout: 120_000,
      reuseExistingServer: false,
      env: { PILOT_DATABASE_URL: 'sqlite:///'+localDatabase, PILOT_ENVIRONMENT:'local', PILOT_RATE_LIMIT_ENABLED:'false',
        PILOT_ORIGINS: JSON.stringify([webOrigin]) },
    },
    { command: 'npm run ' + viteScript + ' -- --host 127.0.0.1 --port ' + webPort + ' --strictPort', url:webOrigin, timeout:75_000, reuseExistingServer:false,
      env:{PILOT_VITE_PROXY_TARGET:apiOrigin} },
  ],
})

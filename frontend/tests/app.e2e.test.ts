import { existsSync } from 'node:fs'
import { randomUUID } from 'node:crypto'
import { expect, test } from '@playwright/test'

const haveModel=existsSync('../original_ml/random_forest_model.pkl')&&existsSync('../original_ml/cardekho_imputated.csv')

test('landing, dashboard, tool search and 404 are reachable', async ({page},info) => {
  await page.goto('/')
  await expect(page.getByRole('heading',{name:/Know what a car is worth/})).toBeVisible()
  await page.screenshot({path:info.outputPath('landing.png')})
  await page.getByRole('link',{name:'Dashboard',exact:true}).click()
  await expect(page.getByRole('heading',{name:'Dashboard',exact:true})).toBeVisible()
  await expect(page.getByRole('heading',{name:'Your activity'})).toBeVisible()
  if(haveModel) {
    await expect(page.getByText('15,411 historical records')).toBeVisible()
    await expect(page.getByRole('combobox',{name:'Car model'})).toBeVisible()
    await expect(page.locator('.recharts-line').first()).toBeVisible()
    await page.screenshot({path:info.outputPath('dashboard.png')})
  }
  await page.getByRole('searchbox',{name:'Search tools'}).fill('EMI')
  await page.getByRole('searchbox',{name:'Search tools'}).press('Enter')
  await expect(page.getByRole('heading',{name:'EMI calculator',exact:true})).toBeVisible()
  await page.goto('/missing')
  await expect(page.getByRole('heading',{name:'Page not found'})).toBeVisible()
})

test('a mobile user can navigate to an unavailable provider', async ({page},info) => {
  await page.setViewportSize({width:390,height:844})
  await page.goto('/app')
  await page.getByRole('button',{name:'Open navigation'}).click()
  await page.getByRole('link',{name:'Depreciation',exact:true}).first().click()
  await expect(page.getByText('Depreciation forecasting model is not integrated yet.',{exact:true})).toBeVisible()
  await expect(page.getByRole('button',{name:'Generate forecast'})).toBeDisabled()
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
  await page.screenshot({path:info.outputPath('mobile.png')})
})

test('EMI handles zero interest and validation', async ({page}) => {
  await page.goto('/app/emi')
  await page.getByLabel('Annual interest rate (%)').fill('0')
  await page.getByRole('button',{name:'Calculate EMI'}).click()
  await expect(page.getByText('₹11,250',{exact:true}).first()).toBeVisible()
  await page.getByLabel('Down payment (₹)').fill('900000')
  await page.getByRole('button',{name:'Calculate EMI'}).click()
  await expect(page.getByRole('alert')).toContainText('Down payment cannot exceed')
})

test('a registered user values a car, saves it and downloads a PDF', async ({page}) => {
  test.skip(!haveModel,'Private original model and dataset are required')
  await page.goto('/register')
  await page.getByLabel('Name',{exact:true}).fill('QA Driver')
  await page.getByLabel('Email',{exact:true}).fill('driver-'+randomUUID()+'@example.test')
  await page.getByLabel('Password',{exact:true}).fill('local-test-password')
  await page.getByRole('button',{name:'Create account'}).click()
  await expect(page).toHaveURL(/\/app$/)
  await page.getByRole('button',{name:'Predict price',exact:true}).click()
  await expect(page.getByRole('heading',{name:'Valuation report'})).toBeVisible()
  await expect(page.getByText('₹9,30,180',{exact:true})).toBeVisible()
  await expect(page.getByText('Calibrated interval unavailable')).toBeVisible()
  await expect(page.getByText(/Tree SHAP baseline/)).toBeVisible({timeout:45_000})
  await page.getByRole('button',{name:'Save',exact:true}).click()
  await expect(page.getByText('Vehicle saved.',{exact:true})).toBeVisible()
  const [download] = await Promise.all([page.waitForEvent('download'),page.getByRole('button',{name:'Download PDF'}).click()])
  expect(download.suggestedFilename()).toBe('price-pilot-valuation.pdf')
  await page.getByRole('link',{name:'Saved vehicles',exact:true}).click()
  await expect(page.getByRole('table')).toContainText('Creta')
})

test('API errors have a working retry action', async ({page}) => {
  await page.route('**/api/v1/vehicles/options',route=>route.fulfill({status:503,contentType:'application/json',body:'{"detail":"Vehicle options are temporarily unavailable."}'}))
  await page.goto('/app/predict')
  await expect(page.getByRole('alert')).toContainText('Vehicle options are temporarily unavailable.')
  await expect(page.getByRole('button',{name:'Retry'})).toBeEnabled()
  if(haveModel) {
    await page.unroute('**/api/v1/vehicles/options')
    await page.getByRole('button',{name:'Retry'}).click()
    await expect(page.getByRole('combobox',{name:'Car model'})).toBeVisible()
  }
})

test('each primary route resolves to its own page', async ({page}) => {
  for (const [path, title] of [
    ['/login','Welcome back'], ['/register','Create your account'], ['/about','About PRICE-PILOT 2.0'],
    ['/privacy','Privacy'], ['/terms','Terms of use'], ['/app/deal','Fair deal analyzer'],
    ['/app/compare','Compare cars'], ['/app/recommendations','Car recommendations'],
    ['/app/damage','Car damage detection'], ['/app/market','Market insights'],
    ['/app/assistant','AI buying assistant'], ['/app/ownership','Ownership cost calculator'],
    ['/app/history','Prediction history'], ['/app/saved','Saved vehicles'], ['/app/settings','Profile & settings'],
  ]) {
    await page.goto(path)
    await expect(page.getByRole('heading',{name:title,level:1,exact:true})).toBeVisible()
  }
})

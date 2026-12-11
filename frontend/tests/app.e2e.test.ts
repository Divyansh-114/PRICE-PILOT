import { randomUUID } from 'node:crypto'
import { readFile } from 'node:fs/promises'
import { expect, test } from '@playwright/test'

const guestOnly = process.env.PILOT_E2E_GUEST_ONLY === 'true'
const liveProviders = process.env.PILOT_E2E_LIVE_PROVIDERS === 'true'

test('landing, dashboard, tool search and 404 are reachable', async ({page},info) => {
  await page.goto('/')
  await expect(page.getByRole('heading',{name:/Know what a car is worth/})).toBeVisible()
  await page.screenshot({path:info.outputPath('landing.png')})
  await page.getByRole('link',{name:'Dashboard',exact:true}).click()
  await expect(page.getByRole('heading',{name:'Dashboard',exact:true})).toBeVisible()
  await expect(page.getByRole('heading',{name:'Your activity'})).toBeVisible()
  await expect(page.getByText('15,411 historical records')).toBeVisible()
  await expect(page.getByRole('combobox',{name:'Car model'})).toBeVisible()
  await expect(page.locator('.recharts-line').first()).toBeVisible()
  await page.screenshot({path:info.outputPath('dashboard.png')})
  await page.getByRole('searchbox',{name:'Search tools'}).fill('EMI')
  await page.getByRole('searchbox',{name:'Search tools'}).press('Enter')
  await expect(page.getByRole('heading',{name:'EMI calculator',exact:true})).toBeVisible()
  await page.goto('/app/damage')
  await expect(page.getByRole('heading',{name:'Page not found'})).toBeVisible()
  await page.goto('/missing')
  await expect(page.getByRole('heading',{name:'Page not found'})).toBeVisible()
})

test('mobile navigation and tablet valuation layout fit the viewport', async ({page},info) => {
  await page.setViewportSize({width:390,height:844})
  await page.goto('/app')
  await page.getByRole('button',{name:'Open navigation'}).click()
  await page.getByRole('link',{name:'Depreciation',exact:true}).first().click()
  await expect(page.getByRole('heading',{name:/Depreciation (scenario|forecast)/,level:1})).toBeVisible()
  await expect(page.getByRole('button',{name:/Run scenario|Generate forecast/})).toBeDisabled()
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
  await page.screenshot({path:info.outputPath('mobile.png')})
  await page.setViewportSize({width:768,height:1024})
  await page.goto('/app/predict')
  await expect(page.getByRole('button',{name:'Run sample prediction'})).toBeVisible()
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(768)
  await page.setViewportSize({width:320,height:780})
  await page.goto('/app/models')
  await expect(page.getByRole('heading',{name:'Research candidate comparison'})).toBeVisible()
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(320)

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

test('registration, logout, login and saved research survive a new session', async ({page, context, playwright}) => {
  test.skip(guestOnly, 'Hosted account storage is disabled.')
  const email = 'pilot-release-qa-'+randomUUID()+'@example.test'
  const password = randomUUID()+'-QA'
  await page.goto('/register')
  await page.getByLabel('Name',{exact:true}).fill('QA Driver')
  await page.getByLabel('Email',{exact:true}).fill(email)
  await page.getByLabel('Password',{exact:true}).fill(password)
  await page.getByRole('button',{name:'Create account'}).click()
  await expect(page).toHaveURL(/\/app$/)
  await page.getByRole('button',{name:'Predict price',exact:true}).click()
  await expect(page.getByRole('heading',{name:'Valuation report'})).toBeVisible()
  await expect(page.getByText('₹9,30,180',{exact:true})).toBeVisible()
  await expect(page.getByText('Prediction interval',{exact:true})).toHaveCount(0)
  await expect(page.getByText(/Tree SHAP baseline/)).toBeVisible({timeout:45_000})
  await page.getByRole('button',{name:'Save',exact:true}).click()
  await expect(page.getByText('Vehicle saved.',{exact:true})).toBeVisible()
  const [download] = await Promise.all([page.waitForEvent('download'),page.getByRole('button',{name:'Download PDF'}).click()])
  expect(download.suggestedFilename()).toBe('price-pilot-valuation.pdf')
  await page.getByRole('link',{name:'Compare',exact:true}).click()
  await page.getByRole('button',{name:'Add car',exact:true}).click()
  await page.getByRole('button',{name:'Manual',exact:true}).click()
  await page.getByLabel('Vehicle age (years)').fill('5')
  await page.getByRole('button',{name:'Add specifications',exact:true}).click()
  await page.getByRole('button',{name:'Compare cars',exact:true}).click()
  await page.getByRole('button',{name:'Save comparison',exact:true}).click()
  await expect(page.getByText('Comparison saved.',{exact:true})).toBeVisible()
  if (process.env.PILOT_E2E_URL) {
    const session = (await context.cookies()).find(cookie => cookie.name === 'pilot_session')
    expect(session).toMatchObject({httpOnly:true,secure:true,sameSite:'Lax'})
  }
  await page.getByRole('button',{name:'Account menu',exact:true}).click()
  const [logout] = await Promise.all([
    page.waitForResponse(response=>response.url().endsWith('/api/v1/auth/logout')&&response.request().method()==='POST'),
    page.getByRole('button',{name:'Sign out',exact:true}).click(),
  ])
  expect(logout.status()).toBe(204)
  await expect(page).toHaveURL(/\/$/)
  expect((await context.cookies()).find(cookie=>cookie.name==='pilot_session')).toBeUndefined()
  expect((await context.request.get('/api/v1/auth/me')).status()).toBe(401)
  await page.goto('/login')
  await page.getByLabel('Email',{exact:true}).fill(email)
  await page.getByLabel('Password',{exact:true}).fill(password)
  await page.getByRole('button',{name:'Sign in',exact:true}).click()
  await expect(page).toHaveURL(/\/app$/)
  await page.getByRole('link',{name:'Saved vehicles',exact:true}).click()
  await expect(page.getByRole('table')).toContainText('Creta')
  await page.goto('/app/history')
  await expect(page.getByRole('table')).toContainText('₹9,30,180')
  await page.goto('/app/compare')
  await expect(page.getByRole('heading',{name:'Saved comparisons'})).toBeVisible()

  await page.goto('/app/settings')
  await page.getByRole('textbox',{name:'Name',exact:true}).fill('QA Driver Updated')
  await page.getByRole('button',{name:'Save settings'}).click()
  await expect(page.getByText('Settings saved.',{exact:true})).toBeVisible()
  await page.reload()
  await expect(page.getByRole('textbox',{name:'Name',exact:true})).toHaveValue('QA Driver Updated')

  const own = await (await context.request.get('/api/v1/predictions/history')).json()
  const predictionId = own[0].id
  const second = await playwright.request.newContext({baseURL:new URL(page.url()).origin})
  try {
    expect((await second.post('/api/v1/auth/register',{data:{
      name:'QA Driver',email:'pilot-release-qa-'+randomUUID()+'@example.test',password:randomUUID()+'-QA',
    }})).status()).toBe(201)
    for (const endpoint of ['/predictions/history','/vehicles/saved']) {
      expect(await (await second.get('/api/v1'+endpoint)).json()).toEqual([])
    }
    expect((await second.get('/api/v1/predictions/'+predictionId)).status()).toBe(404)
    expect((await second.get('/api/v1/reports/'+predictionId)).status()).toBe(404)
    expect((await second.post('/api/v1/vehicles/save',{data:{prediction_id:predictionId}})).status()).toBe(404)
    await second.post('/api/v1/auth/logout')
  } finally {
    await second.dispose()
    await context.request.delete('/api/v1/vehicles/saved/'+predictionId)
    await context.request.post('/api/v1/auth/logout')
  }
})

test('real guest valuation, SHAP, PDF and model status', async ({page,request}) => {
  const health = await request.get('/api/v1/health')
  expect(health.ok()).toBeTruthy()
  expect(await health.json()).toMatchObject({ status:'ok',database:'available',price:'available' })
  const status = await request.get('/api/v1/models/status')
  expect(status.ok()).toBeTruthy()
  expect(await status.json()).toMatchObject({
    price: { state:'available' }, explanation: { state:'available' },
  })

  await page.goto('/app/predict')
  const predictionResponse = page.waitForResponse(response=>response.url().endsWith('/api/v1/predict'))
  const explanationResponse = page.waitForResponse(response=>response.url().endsWith('/api/v1/explain'), {timeout:60_000})
  await page.getByRole('button',{name:'Run sample prediction'}).click()
  const prediction = await (await predictionResponse).json()
  expect(prediction).toMatchObject({price:930180,id:null})
  await expect(page.getByText('₹9,30,180',{exact:true})).toBeVisible()
  const { explanation } = await (await explanationResponse).json()
  expect(explanation.method).toBe('Tree SHAP')
  expect(explanation.baseline + explanation.factors.reduce((sum:number,factor:{value:number})=>sum+factor.value,0)).toBeCloseTo(prediction.price, 1)
  await expect(page.getByText(/Tree SHAP baseline/)).toBeVisible()
  const [download] = await Promise.all([page.waitForEvent('download'),page.getByRole('button',{name:'Download PDF'}).click()])
  expect(download.suggestedFilename()).toBe('price-pilot-valuation.pdf')
  const path = await download.path()
  expect((await readFile(path!)).subarray(0,5).toString()).toBe('%PDF-')
  await page.getByRole('button',{name:'Model details'}).click()
  await page.getByRole('link', {name:'View model evaluation evidence'}).click()
  await expect(page.getByRole('heading', {name:'Model intelligence'})).toBeVisible()
  await expect(page.getByRole('heading', {name:'Price prediction'})).toBeVisible()
  await expect(page.getByText('Historical advertised prices',{exact:true})).toBeVisible()
  await expect(page.getByRole('heading', {name:'Colab price experiment'})).toBeVisible()
  await expect(page.getByRole('heading', {name:'Research interval coverage'})).toBeVisible()
  await expect(page.getByRole('heading', {name:'Research candidate comparison'})).toBeVisible()
  const technical = await Promise.all([
    page.waitForEvent('download'), page.getByRole('link',{name:'Technical report'}).click(),
  ])
  expect((await readFile((await technical[0].path())!)).subarray(0,5).toString()).toBe('%PDF-')
  await expect(page.getByRole('img',{name:'Tree SHAP summary for the research forest'})).toBeAttached()
  await expect(page.getByText(/damage detection/i)).toHaveCount(0)
  const invalid = await request.post('/api/v1/predict',{data:{vehicle:{...prediction.vehicle,vehicle_age:-1}}})
  expect(invalid.status()).toBe(422)
  expect(await invalid.json()).toMatchObject({detail:'Check the submitted fields.'})
})

test('guest comparisons, recommendations, market charts, deal and ownership run', async ({page}) => {
  await page.goto('/app/compare')
  for (const model of ['Creta','Baleno']) {
    await page.getByRole('button',{name:'Add car',exact:true}).click()
    const filterResponse = page.waitForResponse(response=>response.url().includes('catalogue?q='+model))
    await page.getByLabel('Search historical vehicles').fill(model)
    const matches = await (await filterResponse).json()
    expect(matches.length).toBeGreaterThan(0)
    expect(matches.every((row:{label:string})=>row.label.includes(model))).toBeTruthy()
    await page.getByRole('button',{name:new RegExp(model)}).first().click()
  }
  await page.getByRole('button',{name:'Compare cars',exact:true}).click()
  await expect(page.getByRole('table')).toContainText('Creta')
  await expect(page.getByRole('table')).toContainText('Baleno')
  await expect(page.locator('.recharts-bar').first()).toBeVisible()
  await page.goto('/app/recommendations')
  await page.getByRole('button',{name:'Find matching cars'}).click()
  await expect(page.getByRole('link',{name:'Value this specification'}).first()).toBeVisible()
  await page.goto('/app/market')
  await expect(page.locator('.recharts-pie').first()).toBeVisible()
  await expect(page.getByRole('heading',{name:'Historical trends'})).toBeVisible()
  await page.goto('/app/deal')
  await page.getByRole('button',{name:'Analyze deal'}).click()
  await expect(page.getByText('Classification thresholds')).toBeVisible()
  await page.goto('/app/ownership')
  await page.getByRole('button',{name:'Estimate ownership cost'}).click()
  await expect(page.getByText('Total ownership cost')).toBeVisible()
})

test('the deployed age and mileage scenario shows a chart and yearly results', async ({page}) => {
  test.skip(!liveProviders, 'Run against a deployment with the age and mileage scenario enabled.')
  await page.goto('/app/depreciation')
  await expect(page.getByRole('heading',{name:'Depreciation scenario',exact:true})).toBeVisible()
  await page.getByRole('combobox',{name:'Vehicle',exact:true}).selectOption('0')
  await page.getByLabel('Forecast horizon (years)').fill('2')
  const response=page.waitForResponse(reply=>reply.url().endsWith('/api/v1/depreciation/predict'))
  await page.getByRole('button',{name:'Run scenario'}).click()
  const result=await(await response).json()
  expect(result.method).toBe('age_mileage_scenario')
  expect(result.points).toHaveLength(3)
  await expect(page.getByRole('table').getByRole('row')).toHaveCount(4)
  await expect(page.locator('.recharts-line').first()).toBeVisible()
})

test('the deployed buying assistant gives guidance and runs a verified loan calculation', async ({page}) => {
  test.skip(!liveProviders||guestOnly, 'Run against a deployment with signed-in hosted chat enabled.')
  test.setTimeout(230_000)
  await page.goto('/register')
  await page.getByLabel('Name',{exact:true}).fill('QA Driver')
  await page.getByLabel('Email',{exact:true}).fill('pilot-release-qa-'+randomUUID()+'@example.test')
  await page.getByLabel('Password',{exact:true}).fill(randomUUID()+'-QA')
  await page.getByRole('button',{name:'Create account'}).click()
  await expect(page).toHaveURL(/\/app$/)
  await page.goto('/app/assistant')
  const ask = async (prompt:string) => {
    await page.getByRole('textbox',{name:'Ask about a vehicle'}).fill(prompt)
    const capture = (button:string) => Promise.all([
      page.waitForResponse(response=>response.url().endsWith('/api/v1/chat')&&response.request().method()==='POST', {timeout:65_000}),
      page.getByRole('button',{name:button,exact:true}).click(),
    ])
    let [reply] = await capture('Send message')
    if ([502,504].includes(reply.status())) {
      await expect(page.getByRole('alert')).toBeVisible()
      console.info('Hosted assistant transient response; verifying retry.')
      const [retried] = await capture('Retry')
      reply = retried
    }
    expect(reply.ok(),await reply.text()).toBeTruthy()
    return await reply.json()
  }
  const guidance = await ask('What should I check before buying a used car? Give one brief qualitative sentence about service history. Use no digits and no tools.')
  expect(guidance).toMatchObject({ model_version:'gemma-4-31b-it',results:[] })
  expect(guidance.message).toMatch(/service|maintenance/i)
  await expect(page.getByText(guidance.message,{exact:true})).toBeVisible()
  const estimate = await ask('Calculate the EMI for a car costing 660000 INR, a down payment of 60000 INR, 0% annual interest, for 60 months.')
  expect(estimate).toMatchObject({
    model_version:'gemma-4-31b-it',
    session_id:guidance.session_id,
    results:expect.arrayContaining([expect.objectContaining({tool:'loan_emi',data:expect.objectContaining({ monthly:10000 })})]),
  })
  await expect(page.getByText('loan emi',{exact:true})).toBeVisible()
  const market = await ask('Use the historical_market tool to show the archived advertised car price data for Hyundai, with brand Hyundai and no other filters.')
  expect(market.results).toEqual(expect.arrayContaining([expect.objectContaining({
    tool:'historical_market',data:expect.objectContaining({count:expect.any(Number),average:expect.any(Number)}),
  })]))
  await page.request.post('/api/v1/auth/logout')
})

test('API errors have a working retry action', async ({page}) => {
  await page.route('**/api/v1/vehicles/options',route=>route.fulfill({status:503,contentType:'application/json',body:'{"detail":"Vehicle options are temporarily unavailable."}'}))
  await page.goto('/app/predict')
  await expect(page.getByRole('alert')).toContainText('Vehicle options are temporarily unavailable.')
  await expect(page.getByRole('button',{name:'Retry'})).toBeEnabled()
  await page.unroute('**/api/v1/vehicles/options')
  await page.getByRole('button',{name:'Retry'}).click()
  await expect(page.getByRole('combobox',{name:'Car model'})).toBeVisible()
})

test('each primary route resolves to its own page', async ({page}) => {
  for (const [path, title] of [
    ['/login','Welcome back'], ['/register','Create your account'], ['/about','About PRICE-PILOT 2.0'],
    ['/privacy','Privacy'], ['/terms','Terms of use'], ['/app/deal','Fair deal analyzer'],
    ['/app/compare','Compare cars'], ['/app/recommendations','Car recommendations'],
    ['/app/market','Market insights'],
    ['/app/assistant','AI buying assistant'], ['/app/ownership','Ownership cost calculator'],
    ['/app/history','Prediction history'], ['/app/saved','Saved vehicles'], ['/app/settings','Profile & settings'],
  ]) {
    await page.goto(path)
    await expect(page.getByRole('heading',{name:title,level:1,exact:true})).toBeVisible()
  }
})

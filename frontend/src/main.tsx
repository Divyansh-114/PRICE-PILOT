import { Component, lazy, StrictMode, Suspense, type ComponentType, type ReactNode } from 'react'
import { createRoot } from 'react-dom/client'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { PublicLayout, Shell } from './layout'
import { Auth, Information, Landing, NotFound } from './public'
import { Loading, Toasts } from './ui'
import './styles.css'

function page<Props extends object>(load: () => Promise<ComponentType<Props>>) {
  return lazy(async () => ({ default: await load() }))
}
const Dashboard = page(() => import('./valuation').then(module => module.Dashboard))
const Predict = page(() => import('./valuation').then(module => module.Predict))
const ValuationPage = page(() => import('./valuation').then(module => module.ValuationPage))
const ComparePage = page(() => import('./tools').then(module => module.ComparePage))
const DealPage = page(() => import('./tools').then(module => module.DealPage))
const EMIPage = page(() => import('./tools').then(module => module.EMIPage))
const MarketPage = page(() => import('./tools').then(module => module.MarketPage))
const ModelsPage = page(() => import('./models').then(module => module.ModelsPage))
const OwnershipPage = page(() => import('./tools').then(module => module.OwnershipPage))
const Recommendations = page(() => import('./tools').then(module => module.Recommendations))
const Assistant = page(() => import('./provider-pages').then(module => module.Assistant))
const Damage = page(() => import('./provider-pages').then(module => module.Damage))
const Depreciation = page(() => import('./provider-pages').then(module => module.Depreciation))
const Records = page(() => import('./account').then(module => module.Records))
const SettingsPage = page(() => import('./account').then(module => module.SettingsPage))

class ErrorBoundary extends Component<{children:ReactNode},{error:boolean}> {
  state={error:false}
  static getDerivedStateFromError(){return {error:true}}
  render() {
    return this.state.error?<main className="empty not-found"><h1>Something went wrong</h1><p>Reload PRICE-PILOT to continue.</p><button className="button primary" onClick={()=>window.location.reload()}>Reload</button></main>:this.props.children
  }
}
const client=new QueryClient({defaultOptions:{queries:{retry:1,refetchOnWindowFocus:false,staleTime:20_000}}})
createRoot(document.getElementById('root')!).render(<StrictMode><ErrorBoundary><QueryClientProvider client={client}><BrowserRouter><Toasts><Suspense fallback={<main className="public-frame"><Loading label="Loading page…"/></main>}><Routes>
  <Route element={<PublicLayout/>}>
    <Route index element={<Landing/>}/>
    <Route path="login" element={<Auth key="login"/>}/><Route path="register" element={<Auth key="register" register/>}/>
    <Route path="about" element={<Information kind="about"/>}/><Route path="privacy" element={<Information kind="privacy"/>}/><Route path="terms" element={<Information kind="terms"/>}/>
    <Route path="*" element={<NotFound/>}/>
  </Route>
  <Route path="app" element={<Shell/>}>
    <Route index element={<Dashboard/>}/>
    <Route path="predict" element={<Predict/>}/><Route path="valuation/:id?" element={<ValuationPage/>}/>
    <Route path="deal" element={<DealPage/>}/><Route path="compare" element={<ComparePage/>}/><Route path="recommendations" element={<Recommendations/>}/>
    <Route path="depreciation" element={<Depreciation/>}/><Route path="damage" element={<Damage/>}/><Route path="market" element={<MarketPage/>}/><Route path="assistant" element={<Assistant/>}/>
    <Route path="models" element={<ModelsPage/>}/>
    <Route path="emi" element={<EMIPage/>}/><Route path="ownership" element={<OwnershipPage/>}/>
    <Route path="history" element={<Records key="history"/>}/><Route path="saved" element={<Records key="saved" saved/>}/><Route path="settings" element={<SettingsPage/>}/>
  </Route>
</Routes></Suspense></Toasts></BrowserRouter></QueryClientProvider></ErrorBoundary></StrictMode>)

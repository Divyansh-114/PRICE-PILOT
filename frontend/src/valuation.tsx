import { useEffect, useId, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useForm, Controller } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { ArrowLeftRight, ArrowRight, BarChart3, Bookmark, Calculator, Camera, CarFront, Download, Gauge, Scale, Sparkles, TrendingDown } from 'lucide-react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import { api, date, inr, isRetryable, number, sample, specLabels, specValue, vehicleSchema, type DashboardData, type Explanation, type Market, type Options, type Valuation, type Vehicle } from './api'
import { Chart, DateTag, Empty, Failure, Loading, Num, Page, Panel, Pick, StatusPill, useMe, useOptions, useStatuses, useToast } from './ui'
import { FeatureLink } from './layout'

function ModelSelect({options,value,onChange}:{options:Options;value:string;onChange:(model:string)=>void}) {
  const id=useId()
  const [query,setQuery]=useState('')
  const filtered=options.models.filter(option=>option.label.toLowerCase().includes(query.toLowerCase()))
  const chosen=options.models.find(option=>option.value===value)
  const rows=chosen&&!filtered.includes(chosen)?[chosen,...filtered]:filtered
  return <div className="model-picker"><label className="field" htmlFor={id}><span>Car model</span><select required id={id} value={value} onChange={event=>{onChange(event.target.value);setQuery('')}}><option value="">Select a car model</option>{rows.map(option=><option key={option.value} value={option.value}>{option.label}</option>)}</select></label>
    <input aria-label="Filter car models" placeholder="Filter by model or brand" value={query} onChange={event=>setQuery(event.target.value)}/>
    {!rows.length&&<small className="quiet">No models match your search.</small>}</div>
}

export function VehicleForm({initial, onSubmit, button='Predict price', pending=false, asking=false, compact=false}:{
  initial?:Vehicle;onSubmit:(vehicle:Vehicle,askingPrice:number|null)=>void;button?:string;pending?:boolean;asking?:boolean;compact?:boolean
}) {
  const opts=useOptions()
  const [askingPrice,setAskingPrice]=useState('')
  const {register, control, handleSubmit, formState:{errors}, watch, reset}=useForm<Vehicle>({resolver:zodResolver(vehicleSchema),defaultValues:initial || sample})
  useEffect(()=>reset(initial || sample),[initial,reset])
  const fuel=watch('fuel_type')
  const mileage=fuel==='Electric'?'Mileage (dataset value)':['CNG','LPG'].includes(fuel)?'Mileage (km/kg)':'Mileage (km/l)'
  if(opts.isPending) return <Loading label="Loading supported vehicle models…"/>
  if(opts.isError) return <Failure error={opts.error} retry={()=>opts.refetch()}/>
  const options=opts.data
  return <form className={'vehicle-form '+(compact?'form-compact':'')} onSubmit={handleSubmit(vehicle=>onSubmit(vehicle,askingPrice===''?null:Number(askingPrice)))}>
    <Controller name="model" control={control} render={({field})=><ModelSelect options={options} value={field.value} onChange={field.onChange}/>}/>
    <div className="fields-grid">
      {([
        ['vehicle_age','Vehicle age (years)',1],['km_driven','Kilometres driven',1],['mileage',mileage,'any'],
        ['engine',fuel==='Electric'?'Engine (dataset value)':'Engine capacity (cc)','any'],['max_power','Maximum power (bhp)','any'],
      ] as const).map(([name,label,step])=><Num key={name} label={label} required {...register(name,{valueAsNumber:true})} min={options.bounds[name]?.min} max={options.bounds[name]?.max} step={step} error={errors[name]?.message}/>)}
      {(['seats','fuel_type','transmission_type','seller_type'] as const).map(name=><Controller key={name} name={name} control={control} render={({field})=><Pick label={specLabels[name]} choices={options[name]} value={field.value} onChange={value=>field.onChange(name==='seats'?Number(value):value)}/>}/>)}
      {asking&&<Num label="Seller asking price (₹, optional)" min={0} max={1e9} value={askingPrice} onChange={event=>setAskingPrice(event.target.value)}/>}
    </div>
    {fuel==='Electric'&&<p className="quiet">Electric records retain the original dataset’s engine and mileage fields. Use known dataset values for the selected model.</p>}
    {errors.model&&<p className="field-error">{errors.model.message}</p>}
    <button className="button primary full" disabled={pending}><Sparkles size={17}/>{pending?'Working…':button}<ArrowRight size={17}/></button>
  </form>
}

function usePredict() {
  const navigate=useNavigate(), client=useQueryClient()
  return useMutation({
    mutationFn:(body:{vehicle:Vehicle;asking_price:number|null})=>api<Valuation>('/predict','POST',body),
    onSuccess:(result)=>{
      client.invalidateQueries({queryKey:['dashboard']});client.invalidateQueries({queryKey:['history']})
      navigate(result.id?'/app/valuation/'+result.id:'/app/valuation',{state:{result}})
    },
  })
}

export function Predict() {
  const location=useLocation()
  const state=location.state as {vehicle?:Vehicle}|null
  const mutation=usePredict()
  const status=useStatuses()
  const priceStatus = status.isError ? {state:'error' as const,message:'Could not check pricing API availability.'} : status.data?.price
  const submitted = mutation.variables
  return <Page title="Predict car price" description="Enter the vehicle’s specifications to get an estimated selling price." action={<StatusPill status={priceStatus}/>}>
    <div className="predict-layout"><Panel title="Vehicle specifications" subtitle="Select a supported model and enter the details for this car.">
      {status.isError&&<Failure error={status.error} retry={()=>status.refetch()}/>}
      {mutation.isError&&<Failure error={mutation.error} retry={submitted&&isRetryable(mutation.error)?()=>mutation.mutate(submitted):undefined}/>}
      <VehicleForm initial={state?.vehicle} asking pending={mutation.isPending} onSubmit={(vehicle,asking_price)=>mutation.mutate({vehicle,asking_price})}/>
    </Panel><Panel className="predict-side"><div className="side-image"/><div className="side-copy">
      <span className="tool-icon"><Gauge size={22}/></span><h2>Try a sample</h2><p>Run the trained model on a four-year-old Hyundai Creta with 52,000 km.</p>
      <button className="button secondary" disabled={mutation.isPending} onClick={()=>mutation.mutate({vehicle:sample,asking_price:null})}><Sparkles size={16}/> Run sample prediction</button>
      <Link className="text-button" to="/about">Read the methodology <ArrowRight size={16}/></Link>
    </div></Panel></div>
  </Page>
}
export function Dashboard() {
  const user=useMe()
  const dashboard=useQuery({queryKey:['dashboard',user.data?.id],queryFn:()=>api<DashboardData>('/dashboard')})
  const market=useQuery({queryKey:['market','overview',''],queryFn:()=>api<Market>('/market/overview')})
  const status=useStatuses()
  const mutation=usePredict()
  const stats=[
    {name:'Valuations',key:'predictions',icon:<CarFront size={19}/>,color:'violet',to:'/app/history'},
    {name:'Deals analyzed',key:'deals',icon:<Scale size={19}/>,color:'green',to:'/app/deal'},
    {name:'Comparisons',key:'comparisons',icon:<ArrowLeftRight size={19}/>,color:'blue',to:'/app/compare'},
    {name:'Saved vehicles',key:'saved',icon:<Bookmark size={19}/>,color:'amber',to:'/app/saved'},
  ] as const
  return <Page title="Dashboard" description={user.data?'Welcome back, '+user.data.name.split(' ')[0]+'.':'Vehicle valuations, market insights, and buying tools.'} action={<StatusPill status={status.data?.price}/>}>
    <div className="dashboard-top"><section className="dashboard-hero"><div><p className="eyebrow"><span/> USED-CAR INTELLIGENCE</p><h2>Know what a car<br/>is <em>worth.</em></h2><p>Value a vehicle, check the asking price, and compare the cost of owning it.</p><Link className="button primary" to="/app/predict"><CarFront size={18}/> Predict car price <ArrowRight size={17}/></Link></div></section>
      <Panel title="Your activity" subtitle={user.data?'Since you joined':'Sign in to track your research'} className="activity">{dashboard.isError?<Failure error={dashboard.error} retry={()=>dashboard.refetch()}/>:<div className="activity-grid">{stats.map(item=><Link to={item.to} key={item.key} className={'stat '+item.color}><span className="tool-icon">{item.icon}</span><strong>{dashboard.isPending?'…':number(dashboard.data[item.key])}</strong><small>{item.name}</small></Link>)}</div>}</Panel></div>
    <div className="dashboard-body"><Panel title="Quick valuation" subtitle="Estimate a price from vehicle specifications.">{mutation.isError&&<Failure error={mutation.error}/>}<VehicleForm compact pending={mutation.isPending} onSubmit={(vehicle,asking_price)=>mutation.mutate({vehicle,asking_price})}/></Panel>
      <div className="dashboard-stack"><Panel title="Market snapshot" subtitle="Average listing price by vehicle age" action={<Link to="/app/market" className="text-button">View market <ArrowRight size={16}/></Link>}>{market.isError?<Failure error={market.error} retry={()=>market.refetch()}/>:market.isPending?<Loading/>:<><div className="market-summary"><strong>{market.data.average===null?'—':inr(market.data.average)}</strong><span>{number(market.data.observations)} historical records</span></div><Chart data={market.data.age} type="line" currency compact/></>}</Panel>
      <Panel title="Recent valuations" action={<Link to="/app/history" className="text-button">History <ArrowRight size={16}/></Link>}>{dashboard.data?.recent?.length?<div className="recent-list">{dashboard.data.recent.slice(0,3).map(item=><Link key={item.id} to={'/app/valuation/'+item.id}><span className="tool-icon"><CarFront size={18}/></span><span>{item.vehicle.model}<small>{date(item.created_at)}</small></span><strong>{inr(item.price)}</strong></Link>)}</div>:<Empty title="No valuations yet" message={user.data?'Run a price prediction to see it here.':'Sign in to save the valuations you run.'} action={user.data?undefined:<Link className="text-button" to="/login">Sign in <ArrowRight size={14}/></Link>}/>}</Panel></div></div>
    <div className="dashboard-links"><FeatureLink icon={<BarChart3 size={20}/>} title="Market insights" text="Explore historical price patterns" to="/app/market" color="blue"/><FeatureLink icon={<Calculator size={20}/>} title="EMI calculator" text="Estimate monthly payments" to="/app/emi" color="green"/><FeatureLink icon={<TrendingDown size={20}/>} title="Depreciation" text="Review forecast availability" to="/app/depreciation" color="amber"/><FeatureLink icon={<Camera size={20}/>} title="Damage detection" text="Prepare photos for analysis" to="/app/damage"/></div>
  </Page>
}
export function DealResult({deal}:{deal:NonNullable<Valuation['deal']>}) {
  return <div className={'deal-result '+deal.tone}><span className="status">{deal.verdict}</span><strong>{inr(deal.absolute_difference)} <small>({deal.percentage>0?'+':''}{number(deal.percentage)}%)</small></strong><p>{deal.difference===0?'Asking price matches the estimate.':deal.difference>0?'Above the estimated value':'Below the estimated value'}</p><dl><div><dt>Heuristic negotiation range</dt><dd>{inr(deal.negotiation[0])} to {inr(deal.negotiation[1])}</dd></div><div><dt>Classification thresholds</dt><dd>Fair within ±{deal.fair_threshold}%. Significantly overpriced above {deal.high_threshold}%.</dd></div>{deal.within_calibrated_interval!==undefined&&<div><dt>Calibrated interval</dt><dd>{deal.within_calibrated_interval?'Asking price is within the interval.':'Asking price is outside the interval.'}</dd></div>}</dl></div>
}
export function Factors({explanation}:{explanation:Explanation}) {
  const max=Math.max(1,...explanation.factors.map(factor=>Math.abs(factor.value)))
  return <div className="factors"><p className="quiet">{explanation.method} baseline <strong>{inr(explanation.baseline)}</strong>. Contributions add to the estimated price.</p>{explanation.factors.map(factor=><div className="factor" key={factor.name}><span>{factor.name}</span><div><i style={{width:Math.abs(factor.value)/max*100+'%'}} className={factor.value<0?'negative':''}/></div><strong className={factor.value<0?'negative':''}>{factor.value>0?'+':''}{inr(factor.value)}</strong></div>)}</div>
}
export function ValuationPage() {
  const {id}=useParams(), location=useLocation(), client=useQueryClient(), toast=useToast()
  const user=useMe()
  const fromState=(location.state as {result?:Valuation}|null)?.result
  const saved=useQuery({queryKey:['valuation',id,user.data?.id],queryFn:()=>api<Valuation>('/predictions/'+id),enabled:!!id,retry:false})
  const result=id ? (saved.data || (fromState?.id===Number(id)?fromState:undefined)) : fromState
  const [tab,setTab]=useState('Price breakdown')
  const req=result?{vehicle:result.vehicle,asking_price:result.asking_price}:undefined
  const explanation=useQuery({queryKey:['explain',req?.vehicle,result?.model_version],queryFn:()=>api<{explanation:Explanation|null}>('/explain','POST',req),enabled:!!req&&tab==='Price breakdown',retry:false,staleTime:300_000})
  const save=useMutation({mutationFn:(prediction_id:number)=>api('/vehicles/save','POST',{prediction_id}),onSuccess:()=>{client.invalidateQueries({queryKey:['saved']});client.invalidateQueries({queryKey:['dashboard']});toast('Vehicle saved.')}})
  const download=useMutation({mutationFn:()=>result?.id?api<Blob>('/reports/'+result.id):api<Blob>('/reports','POST',req),onSuccess:(blob)=>{
    const url=URL.createObjectURL(blob);const link=document.createElement('a');link.href=url;link.download='price-pilot-valuation.pdf';link.click();window.setTimeout(()=>URL.revokeObjectURL(url),1000);toast('Report downloaded.')
  }})
  useEffect(()=>setTab('Price breakdown'),[id])
  if(id&&saved.isError)return <Page title="Valuation report"><Failure error={saved.error}/><Link className="button primary" to="/app/predict">Start a valuation</Link></Page>
  if(!result)return <Page title="Valuation report">{id&&saved.isPending?<Loading/>:<Empty title="Start a valuation" message="The report appears after you submit vehicle specifications." action={<Link className="button primary" to="/app/predict">Predict price</Link>}/>}</Page>
  const reportFactor=explanation.data?.explanation || result.explanation
  const intervals=result.intervals?.length?result.intervals:result.interval?[result.interval]:[]
  return <Page title="Valuation report" description={result.vehicle.model+' · '+result.vehicle.fuel_type+' · '+result.vehicle.transmission_type} action={<DateTag>{date(result.created_at)}</DateTag>}>
    <div className="valuation-banner panel"><span className="tool-icon"><CarFront size={28}/></span><div><span>Estimated price from historical listings</span><strong>{inr(result.price)}</strong></div><div className="valuation-interval"><span>Prediction interval</span>{intervals.length?intervals.map(interval=><strong key={interval.coverage}>{Math.round(interval.coverage*100)}% · {inr(interval.lower)} to {inr(interval.upper)}</strong>):<strong>Calibrated interval unavailable</strong>}</div><div className="row-actions"><button className="button primary" disabled={download.isPending} onClick={()=>download.mutate()}><Download size={16}/>{download.isPending?'Preparing…':'Download PDF'}</button>{result.id ? <button className="button secondary" disabled={save.isPending} onClick={()=>save.mutate(result.id!)}><Bookmark size={16}/> Save</button>:<Link to="/login" className="button secondary"><Bookmark size={16}/> Sign in to save</Link>}</div></div>
    {save.isError&&<Failure error={save.error}/>} {download.isError&&<Failure error={download.error}/>}
    <div className="report-grid"><Panel title="Valuation details"><div className="tab-row" aria-label="Valuation sections">{['Price breakdown','Specifications','Model details'].map(item=><button key={item} aria-pressed={item===tab} className={item===tab?'active':''} onClick={()=>setTab(item)}>{item}</button>)}</div>
      {tab==='Price breakdown'&&(explanation.isFetching?<Loading label="Calculating price contributions…"/>:explanation.isError?<Failure error={explanation.error} retry={()=>explanation.refetch()}/>:reportFactor?<Factors explanation={reportFactor}/>:<Empty title="Explanation unavailable" message="There is no verified individual explanation for this valuation."/>)}
      {tab==='Specifications'&&<dl className="spec-list">{Object.entries(specLabels).map(([key,label])=><div key={key}><dt>{label}</dt><dd>{specValue(result.vehicle,key as keyof Vehicle)}</dd></div>)}</dl>}
      {tab==='Model details'&&<dl className="spec-list"><div><dt>Model version</dt><dd>{result.model_version}</dd></div><div><dt>Method</dt><dd>{result.model_version.startsWith('rf-')?'Original Random Forest regression':'Versioned price model'}</dd></div><div><dt>Independent evaluation</dt><dd><Link to="/app/models">View model evaluation evidence</Link></dd></div><div><dt>Prediction date</dt><dd>{date(result.created_at)}</dd></div></dl>}
    </Panel><Panel title="Fair deal assessment">{result.deal?<DealResult deal={result.deal}/>:<p className="quiet">Enter an asking price to assess this offer.</p>}<div className="row-actions"><Link className="button secondary" to="/app/deal" state={{estimate:result.price}}><Scale size={16}/> Analyze deal</Link><Link className="button secondary" to="/app/compare" state={{vehicle:result.vehicle}}><ArrowLeftRight size={16}/> Compare</Link></div></Panel></div>
  </Page>
}

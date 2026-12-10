import { useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowLeftRight, ArrowRight, Bookmark, CarFront, Plus, Scale, X } from 'lucide-react'
import { Link, useLocation } from 'react-router-dom'
import { api, date, inr, number, ownershipDefaults, specLabels, specValue, type CatalogueItem, type CompareRow, type Deal, type Market, type OwnershipInput, type OwnershipResult, type Valuation, type Vehicle } from './api'
import { Chart, Empty, Failure, Loading, Num, Page, Panel, Pick, useMe, useOptions, useToast } from './ui'
import { DealResult, VehicleForm } from './valuation'

function inputs(event:FormEvent<HTMLFormElement>) {
  event.preventDefault()
  return Object.fromEntries(Array.from(new FormData(event.currentTarget)).map(([key,value])=>[key,Number(value)]))
}

export function DealPage() {
  const location=useLocation(), estimate=(location.state as {estimate?:number}|null)?.estimate
  const client=useQueryClient()
  const mutation=useMutation({mutationFn:(values:Record<string,number>)=>api<Deal>('/deal/analyze','POST',values),onSuccess:()=>{client.invalidateQueries({queryKey:['dashboard']})}})
  return <Page title="Fair deal analyzer" description="Compare a seller’s asking price with an estimated value."><div className="report-grid"><Panel title="Pricing inputs"><form className="stack-form" onSubmit={event=>mutation.mutate(inputs(event))}><Num name="estimated_price" label="Estimated value (₹)" min={1} max={1e9} required defaultValue={estimate??825000}/><Num name="asking_price" label="Seller’s asking price (₹)" min={0} max={1e9} required defaultValue={950000}/>{mutation.isError&&<Failure error={mutation.error}/>}<button className="button primary" disabled={mutation.isPending}><Scale size={18}/> {mutation.isPending?'Analyzing…':'Analyze deal'}</button></form></Panel>
    <Panel title="Deal assessment">{mutation.data?<DealResult deal={mutation.data}/>:<Empty title="Add both prices" message="See the price difference, classification, and a suggested negotiation range."/>}</Panel></div></Page>
}

function VehicleSelector({add, onCancel, initialTab='Catalogue'}:{add:(vehicle:Vehicle)=>void;onCancel:()=>void;initialTab?:string}) {
  const [tab,setTab]=useState(initialTab), [term,setTerm]=useState('')
  const user=useMe()
  const catalogue=useQuery({queryKey:['catalogue',term], queryFn:()=>api<CatalogueItem[]>('/vehicles/catalogue?q='+encodeURIComponent(term)),enabled:tab==='Catalogue'})
  const records=useQuery({queryKey:[tab==='Saved'?'saved':'history',user.data?.id],queryFn:()=>api<Valuation[]>(tab==='Saved'?'/vehicles/saved':'/predictions/history'),enabled:!!user.data&&['Saved','History'].includes(tab)})
  return <Panel className="vehicle-select-panel" title="Add a vehicle" action={<button className="icon-button" aria-label="Close vehicle selection" onClick={onCancel}><X size={18}/></button>}>
    <div className="tab-row">{['Catalogue','Manual','History','Saved'].map(name=><button key={name} aria-pressed={tab===name} className={tab===name?'active':''} onClick={()=>setTab(name)}>{name}</button>)}</div>
    {tab==='Manual'?<VehicleForm button="Add specifications" onSubmit={add}/>:tab==='Catalogue'?<><label className="field"><span>Search historical vehicles</span><input value={term} onChange={e=>setTerm(e.target.value)} placeholder="Try Creta, Baleno or Automatic"/></label>
      {catalogue.isPending?<Loading/>:catalogue.isError?<Failure error={catalogue.error}/>:<div className="choice-list">{catalogue.data.length?catalogue.data.map((row,i)=><button key={i} onClick={()=>add(row.vehicle)}><span><strong>{row.label}</strong><small>{row.vehicle.fuel_type} · {row.vehicle.transmission_type} · {row.vehicle.vehicle_age} years</small></span><Plus size={18}/></button>):<p className="quiet">No matching vehicles.</p>}</div>}</>:!user.data?<p className="quiet"><Link className="text-button" to="/login">Sign in</Link> to access your vehicles.</p>:records.isPending?<Loading/>:records.isError?<Failure error={records.error}/>:<div className="choice-list">{records.data?.length?records.data.map(row=><button key={row.id} onClick={()=>add(row.vehicle)}><span><strong>{row.vehicle.model}</strong><small>{inr(row.price)} · {date(row.created_at)}</small></span><Plus size={18}/></button>):<p className="quiet">No vehicles in this collection.</p>}</div>}
  </Panel>
}

type Comparison = {vehicles:CompareRow[]; model_version:string; id:number|null}
export function ComparePage() {
  const location=useLocation(), client=useQueryClient(), user=useMe(), toast=useToast()
  const selected=(location.state as {vehicle?:Vehicle}|null)?.vehicle
  const [vehicles,setVehicles]=useState<Vehicle[]>(selected?[selected]:[]), [open,setOpen]=useState(false)
  const [rowResult,setRowResult]=useState<CompareRow[]>(), [cost,setCost]=useState(false)
  const [annualKm,setAnnualKm]=useState(15000), [fuelCost,setFuelCost]=useState(105)
  const costs=Boolean(cost&&rowResult)
  const saved=useQuery({queryKey:['comparisons',user.data?.id],queryFn:()=>api<(Comparison & {created_at:string})[]>('/comparisons'),enabled:!!user.data})
  const run=useMutation({mutationFn:(save:boolean)=>{
    const ownership=costs?rowResult!.map(row=>({...ownershipDefaults,purchase_price:row.price,mileage:row.vehicle.mileage,annual_km:annualKm,fuel_cost:fuelCost,insurance:0,maintenance:0,years:1})):undefined
    return api<Comparison>('/compare','POST',{vehicles,save,ownership})
  },onSuccess:(data)=>{setRowResult(data.vehicles);if(data.id){toast('Comparison saved.');client.invalidateQueries({queryKey:['dashboard']});client.invalidateQueries({queryKey:['comparisons']})}}})
  function append(vehicle:Vehicle) {setVehicles([...vehicles,vehicle]);setRowResult(undefined);setOpen(false)}
  return <Page title="Compare cars" description="Review the model-estimated price and specifications for up to four cars.">
    <Panel title="Vehicles" action={<button className="button secondary" disabled={vehicles.length===4||run.isPending} onClick={()=>setOpen(!open)}><Plus size={17}/> Add car</button>}>{vehicles.length?<div className="compare-cards">{vehicles.map((car,i)=><div key={i}><span className="tool-icon"><CarFront size={19}/></span><strong>{car.model}</strong><small>{car.fuel_type} · {car.transmission_type}</small><button className="icon-button" aria-label={'Remove '+car.model} disabled={run.isPending} onClick={()=>{setVehicles(vehicles.filter((_,j)=>j!==i));setRowResult(undefined)}}><X size={16}/></button></div>)}</div>:!open&&<Empty title="Choose at least two cars" message="Add vehicles from the catalogue, your history, saved vehicles, or enter specifications manually."/>}
      {rowResult&&<form className="calculator-inline" id="compare-costs" onSubmit={event=>{event.preventDefault();run.mutate(false)}}><label className="checkbox-label"><input type="checkbox" checked={cost} onChange={e=>setCost(e.target.checked)}/> Include estimated annual costs</label>{cost&&<><Num label="Annual distance (km)" value={annualKm} min={0} max={1e6} onChange={e=>setAnnualKm(Number(e.target.value))}/><Num label="Fuel cost (₹ per unit)" value={fuelCost} min={0} max={10000} onChange={e=>setFuelCost(Number(e.target.value))}/><small className="quiet">Includes fuel using these inputs. Enter insurance and maintenance separately in the ownership calculator.</small></>}</form>}
      {run.isError&&<Failure error={run.error}/>}<div className="row-actions"><button className="button primary" disabled={vehicles.length<2||run.isPending} onClick={()=>run.mutate(false)}><ArrowLeftRight size={16}/>{run.isPending?'Comparing…':'Compare cars'}</button>{rowResult&&user.data&&<button className="button secondary" disabled={run.isPending} onClick={()=>run.mutate(true)}><Bookmark size={16}/> Save comparison</button>}</div>
    </Panel>
    {open&&<VehicleSelector add={append} onCancel={()=>setOpen(false)}/>}
    {rowResult&&<Panel title="Side-by-side comparison"><div className="table-scroll"><table><thead><tr><th scope="col">Feature</th>{rowResult.map((row,i)=><th scope="col" key={i}>{row.vehicle.model}</th>)}</tr></thead><tbody>
      <tr><th scope="row">Estimated price</th>{rowResult.map((row,i)=><td className="positive" key={i}>{inr(row.price)}</td>)}</tr>
      {Object.keys(specLabels).filter(key=>key!=='model').map(key=><tr key={key}><th scope="row">{specLabels[key as keyof Vehicle]}</th>{rowResult.map((row,i)=><td key={i}>{specValue(row.vehicle,key as keyof Vehicle)}</td>)}</tr>)}
      {rowResult.some(row=>row.ownership)&&<tr><th scope="row">Annual cost estimate</th>{rowResult.map((row,i)=><td key={i}>{row.ownership?inr(row.ownership.annual):'—'}</td>)}</tr>}
      </tbody></table></div><Chart currency data={rowResult.map((row,i)=>({name:row.vehicle.model+' · '+(i+1),value:row.price}))}/></Panel>}
    {saved.data?.length? <Panel title="Saved comparisons"><div className="choice-list">{saved.data.map(row=><button key={row.id} onClick={()=>{setVehicles(row.vehicles.map(item=>item.vehicle));setRowResult(row.vehicles);setOpen(false)}}><span><strong>{row.vehicles.map(item=>item.vehicle.model).join(' / ')}</strong><small>{date(row.created_at)}</small></span><ArrowRight size={17}/></button>)}</div></Panel>:null}
  </Page>
}

export function Recommendations() {
  const options=useOptions()
  const [filters,setFilters]=useState({brand:'',fuel_type:'',transmission_type:'',usage:'any',seats:''})
  type Matches={method:string;version:string;matches:{name:string;historical_price:number;vehicle:Vehicle}[]}
  const result=useMutation({mutationFn:(data:object)=>api<Matches>('/recommend','POST',data)})
  const select=(key:keyof typeof filters)=>(value:string)=>setFilters({...filters,[key]:value})
  return <Page title="Car recommendations" description="Find historical vehicle examples that fit your budget and preferences."><Panel title="Your preferences">
    {options.isError&&<Failure error={options.error} retry={()=>options.refetch()}/>}
    <form onSubmit={event=>result.mutate({...inputs(event),...filters,brand:filters.brand||null,fuel_type:filters.fuel_type||null,transmission_type:filters.transmission_type||null,seats:filters.seats?Number(filters.seats):null})}><div className="fields-grid">
      <Num label="Minimum budget (₹)" name="minimum" defaultValue={300000} min={0} required/>
      <Num label="Maximum budget (₹)" name="maximum" defaultValue={900000} min={0} required/>
      <Pick label="Brand" value={filters.brand} onChange={select('brand')} choices={options.data?.brands||[]} optional="Any brand"/>
      <Pick label="Fuel" value={filters.fuel_type} onChange={select('fuel_type')} choices={options.data?.fuel_type||[]} optional="Any fuel"/>
      <Pick label="Transmission" value={filters.transmission_type} onChange={select('transmission_type')} choices={options.data?.transmission_type||[]} optional="Any transmission"/>
      <Pick label="Minimum seats" value={filters.seats} onChange={select('seats')} choices={options.data?.seats||[]} optional="Any seating"/>
      <Num label="Minimum mileage (dataset units)" name="minimum_mileage" defaultValue={0} min={0} max={500} required/>
      <Pick label="Usage" value={filters.usage} onChange={select('usage')} choices={['any','city','highway','family']}/>
      </div>{result.isError&&<Failure error={result.error}/>}<button className="button primary" disabled={result.isPending}>{result.isPending?'Finding matches…':'Find matching cars'} <ArrowRight size={16}/></button></form></Panel>
    {result.data&&<Panel title="Matching vehicles" subtitle={result.data.method}>{result.data.matches.length?<div className="recommend-grid">{result.data.matches.map(row=><div key={row.name} className="recommend"><span className="tool-icon"><CarFront size={22}/></span><h3>{row.name}</h3><p>{row.vehicle.fuel_type} · {row.vehicle.transmission_type} · {row.vehicle.seats} seats</p><strong>{inr(row.historical_price)}</strong><small>Recorded selling price</small><Link className="text-button" to="/app/predict" state={{vehicle:row.vehicle}}>Value this specification <ArrowRight size={15}/></Link></div>)}</div>:<Empty title="No matches" message="Adjust the budget or relax one of the filters."/>}</Panel>}
  </Page>
}

export function MarketPage() {
  const options=useOptions()
  const [filters,setFilters]=useState({brand:'',fuel:'',transmission:'',seller:''})
  const params=new URLSearchParams(Object.entries(filters).filter(([,v])=>v)).toString()
  const query=useQuery({queryKey:['market','overview',params],queryFn:()=>api<Market>('/market/overview'+(params?'?'+params:''))})
  const trends=useQuery({queryKey:['market','trends'],queryFn:()=>api<{available:boolean;message?:string;points:{name:string;value:number}[]}>('/market/trends')})
  const data=query.data
  return <Page title="Market insights" description="Descriptive analytics from the historical CarDekho training dataset."><Panel title="Filters"><div className="fields-grid four">{([
    ['brand','Brand',options.data?.brands],['fuel','Fuel',options.data?.fuel_type],['transmission','Transmission',options.data?.transmission_type],['seller','Seller type',options.data?.seller_type],
  ] as const).map(([key,label,choices])=><Pick key={key} label={label} value={filters[key]} onChange={value=>setFilters({...filters,[key]:value})} choices={choices||[]} optional="All"/>)}</div>{options.isError&&<Failure error={options.error}/>}</Panel>
    {query.isPending?<Loading/>:query.isError?<Failure error={query.error} retry={()=>query.refetch()}/>:data&&<>
      <div className="market-metrics"><Panel><span>Matching observations</span><strong>{number(data.count)}</strong></Panel><Panel><span>Average selling price</span><strong>{data.average===null?'—':inr(data.average)}</strong></Panel><Panel><span>Dataset last updated</span><strong>{data.last_updated||'Unknown'}</strong></Panel></div>
      <div className="chart-grid"><Panel title="Average price by brand"><Chart data={data.brands.slice(0,8)} currency horizontal/></Panel><Panel title="Fuel type distribution"><Chart data={data.fuel} type="pie"/></Panel><Panel title="Vehicle age vs. price"><Chart data={data.age} currency type="line"/></Panel><Panel title="Distance vs. price"><Chart data={data.distance} currency type="line"/></Panel><Panel title="Popular car models"><Chart data={data.models.slice(0,8)} horizontal/></Panel><Panel title="Price distribution"><Chart data={data.prices}/></Panel><Panel title="Transmission distribution"><Chart data={data.transmission} type="pie"/></Panel><Panel title="Seller distribution"><Chart data={data.sellers} type="pie"/></Panel></div>
      <Panel title="Historical trends" subtitle={data.source+' · '+data.version}>{trends.isPending?<Loading/>:trends.isError?<Failure error={trends.error}/>:trends.data.available?<Chart data={trends.data.points} type="line" currency/>:<p className="quiet">{trends.data.message}</p>}</Panel></>}
  </Page>
}

type EMIResult={monthly:number;principal:number;interest:number;repayment:number;schedule:{month:number;principal:number;interest:number;balance:number}[]}
export function EMIPage() {
  const mutation=useMutation({mutationFn:(data:Record<string,number>)=>api<EMIResult>('/calculators/emi','POST',data)})
  return <Page title="EMI calculator" description="Estimate a monthly payment from the vehicle price, interest rate, and loan term."><div className="report-grid"><Panel title="Loan details"><form className="stack-form" onSubmit={e=>mutation.mutate(inputs(e))}><Num label="Vehicle price (₹)" name="vehicle_price" defaultValue={825000} min={0} required/><Num label="Down payment (₹)" name="down_payment" defaultValue={150000} min={0} required/><Num label="Annual interest rate (%)" name="annual_rate" defaultValue={9.5} min={0} max={100} required/><Num label="Loan tenure (months)" name="months" defaultValue={60} min={1} max={360} step={1} required/>{mutation.isError&&<Failure error={mutation.error}/>}<button className="button primary" disabled={mutation.isPending}>Calculate EMI <ArrowRight size={17}/></button></form></Panel>
    <Panel title="Payment estimate">{mutation.data?<><div className="calculation"><span>Monthly EMI</span><strong>{inr(mutation.data.monthly)}</strong></div><dl className="spec-list"><div><dt>Loan amount</dt><dd>{inr(mutation.data.principal)}</dd></div><div><dt>Total interest</dt><dd>{inr(mutation.data.interest)}</dd></div><div><dt>Total repayment</dt><dd>{inr(mutation.data.repayment)}</dd></div></dl><Chart type="pie" compact currency data={[{name:'Principal',value:mutation.data.principal},{name:'Interest',value:mutation.data.interest}].filter(point=>point.value>0)}/></>:<Empty title="Payment breakdown" message="Calculate an estimate to see principal and total interest."/>}</Panel></div>
    {mutation.data&&<Panel title="Amortization schedule"><div className="table-scroll amortization"><table><thead><tr><th>Month</th><th>Principal</th><th>Interest</th><th>Remaining</th></tr></thead><tbody>{mutation.data.schedule.map(row=><tr key={row.month}><td>{row.month}</td><td>{inr(row.principal)}</td><td>{inr(row.interest)}</td><td>{inr(row.balance)}</td></tr>)}</tbody></table></div></Panel>}
  </Page>
}

const ownershipLabels:Record<keyof OwnershipInput,string> = {purchase_price:'Purchase price (₹)',annual_km:'Annual distance (km)',mileage:'Mileage (km per fuel unit)',fuel_cost:'Fuel price (₹ per unit)',insurance:'Annual insurance (₹)',maintenance:'Annual maintenance (₹)',registration:'Registration (₹)',other_expenses:'Other one-time expenses (₹)',years:'Ownership duration (years)',resale_value:'Expected resale value (₹)'}
export function OwnershipPage() {
  const [two,setTwo]=useState(false)
  const mutation=useMutation({mutationFn:(data:Record<string,number>)=>Promise.all((two?['A','B']:['A']).map(label=>{
    const values=Object.fromEntries(Object.entries(ownershipDefaults).map(([key])=>[key,data[label+key]]))
    return api<OwnershipResult>('/calculators/ownership','POST',values)
  }))})
  return <Page title="Ownership cost calculator" description="Estimate running expenses and net purchase cost using your own assumptions.">
    <Panel title="Cost assumptions" action={<button className="button secondary" onClick={()=>{setTwo(!two);mutation.reset()}}>{two?'Remove second vehicle':'Compare two vehicles'}</button>}><form onSubmit={e=>mutation.mutate(inputs(e))}><div className={two?'chart-grid':'single-cost'}>{(two?['A','B']:['A']).map(label=><div key={label}>{two&&<h3>Vehicle {label}</h3>}<div className="fields-grid">{Object.entries(ownershipDefaults).map(([key,value])=><Num key={key} label={ownershipLabels[key as keyof OwnershipInput]} name={label+key} defaultValue={label==='B'&&key==='purchase_price'?900000:value} min={key==='mileage'?.1:key==='years'?1:0} max={key==='years'?30:undefined} step={['annual_km','years'].includes(key)?1:'any'} required/>)}</div></div>)}</div>{mutation.isError&&<Failure error={mutation.error}/>}<button className="button primary" disabled={mutation.isPending}>Estimate ownership cost <ArrowRight size={17}/></button></form></Panel>
    {mutation.data&&<div className="chart-grid">{mutation.data.map((result,i)=><Panel key={i} title={two?'Vehicle '+(i===0?'A':'B'):'Ownership estimate'}><div className="calculation"><span>Total ownership cost</span><strong>{inr(result.total)}</strong></div><dl className="spec-list"><div><dt>Average monthly</dt><dd>{inr(result.monthly)}</dd></div><div><dt>Average annual</dt><dd>{inr(result.annual)}</dd></div>{Object.entries(result.expenses).map(([name,value])=><div key={name}><dt>{name}</dt><dd>{inr(value)}</dd></div>)}</dl><Chart currency horizontal data={Object.entries(result.expenses).map(([name,value])=>({name,value}))}/></Panel>)}</div>}
  </Page>
}

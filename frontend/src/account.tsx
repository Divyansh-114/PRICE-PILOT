import { useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowRight, BookmarkMinus, CarFront } from 'lucide-react'
import { Link } from 'react-router-dom'
import { api, date, inr, type Theme, type User, type Valuation } from './api'
import { Empty, Failure, Loading, Page, Panel, Pick, SignedOut, useMe, useToast } from './ui'

export function Records({saved=false}:{saved?:boolean}) {
  const user=useMe(), client=useQueryClient(), toast=useToast()
  const [before,setBefore]=useState<number>(),[previous,setPrevious]=useState<(number|undefined)[]>([])
  const key=saved?'saved':'history', pageSize=20
  const listing=useQuery({queryKey:[key,user.data?.id,saved?undefined:before],
    queryFn:()=>api<Valuation[]>(saved?'/vehicles/saved':'/predictions/history?limit='+pageSize+(before?'&before='+before:'')),
    enabled:!!user.data})
  const remove=useMutation({mutationFn:(id:number)=>api('/vehicles/saved/'+id,'DELETE'),onSuccess:()=>{client.invalidateQueries({queryKey:['saved']});client.invalidateQueries({queryKey:['dashboard']});toast('Vehicle removed.')}})
  return <Page title={saved?'Saved vehicles':'Prediction history'} description={saved?'Return to the vehicles you’ve saved.':'Revisit past valuations and download their reports.'}><Panel>
    {user.isPending?<Loading/>:!user.data?<SignedOut/>:listing.isPending?<Loading/>:listing.isError?<Failure error={listing.error} retry={()=>listing.refetch()}/>:listing.data.length?<><div className="table-scroll"><table><thead><tr><th>Vehicle</th><th>Valuation</th><th>Date</th><th>Actions</th></tr></thead><tbody>{listing.data.map(row=><tr key={row.id}><td><span className="table-car"><span className="tool-icon"><CarFront size={16}/></span><span><strong>{row.vehicle.model}</strong><small>{row.vehicle.fuel_type} · {row.vehicle.transmission_type}</small></span></span></td><td className="positive">{inr(row.price)}</td><td>{date(row.created_at)}</td><td><div className="row-actions"><Link className="text-button" to={'/app/valuation/'+row.id}>View <ArrowRight size={14}/></Link>{saved&&row.id&&<button className="icon-button" aria-label={'Unsave '+row.vehicle.model} disabled={remove.isPending} onClick={()=>remove.mutate(row.id!)}><BookmarkMinus size={17}/></button>}</div></td></tr>)}</tbody></table></div>
      {!saved&&<div className="row-actions">{previous.length>0&&<button className="button secondary" onClick={()=>{setBefore(previous.at(-1));setPrevious(previous.slice(0,-1))}}>Previous</button>}{listing.data.length===pageSize&&<button className="button secondary" onClick={()=>{setPrevious([...previous,before]);setBefore(listing.data.at(-1)?.id??undefined)}}>Next</button>}</div>}</>:<Empty title={saved?'No saved vehicles':'No valuations on this page'} message={saved?'Open a valuation report and select Save.':'Run a prediction to see your report here.'} action={previous.length>0?<button className="button secondary" onClick={()=>{setBefore(previous.at(-1));setPrevious(previous.slice(0,-1))}}>Previous</button>:<Link className="button primary" to="/app/predict">Predict price</Link>}/>}
    {remove.isError&&<Failure error={remove.error}/>}
  </Panel></Page>
}

function ProfileForm({user}:{user:User}) {
  const client=useQueryClient(),toast=useToast()
  const [theme,setTheme]=useState<Theme>(user.theme)
  const change=useMutation({mutationFn:(name:string)=>api<User>('/auth/me','PATCH',{name,theme}),onSuccess:user=>{
    client.setQueryData(['me'],user);localStorage.setItem('pilot-theme',user.theme)
    window.dispatchEvent(new CustomEvent('pilot-theme',{detail:user.theme}));toast('Settings saved.')
  }})
  function submit(e:FormEvent<HTMLFormElement>) {e.preventDefault();change.mutate(String(new FormData(e.currentTarget).get('name')||''))}
  return <Panel title="Profile"><form className="stack-form settings-form" onSubmit={submit}><label className="field"><span>Name</span><input defaultValue={user.name} name="name" required maxLength={100}/></label><label className="field"><span>Email</span><input value={user.email} readOnly/></label><Pick label="Appearance" value={theme} choices={['system','light','dark']} onChange={value=>setTheme(value as Theme)}/>{change.isError&&<Failure error={change.error}/>}<button type="submit" className="button primary" disabled={change.isPending}>Save settings</button></form></Panel>
}
export function SettingsPage() {
  const user=useMe()
  return <Page title="Profile & settings" description="Manage your name and display preferences.">{user.isPending?<Loading/>:user.data?<ProfileForm key={user.data.id} user={user.data}/>:<Panel><SignedOut/></Panel>}</Page>
}

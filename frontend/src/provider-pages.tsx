import { useEffect, useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Bot, CarFront, Plus, Send, TrendingDown } from 'lucide-react'
import { Link } from 'react-router-dom'
import { api, date, inr, type CatalogueItem, type Vehicle } from './api'
import { Chart, Empty, Failure, Loading, Num, Page, Panel, StatusPill, useMe, useStatuses } from './ui'

export function Depreciation() {
  const status=useStatuses()
  const provider=status.data?.forecast
  const scenario=provider?.method==='age_mileage_scenario'
  const [term,setTerm]=useState('Creta'),[selection,setSelection]=useState<CatalogueItem>()
  const [years,setYears]=useState(5),[distance,setDistance]=useState(15000)
  const catalogue=useQuery({queryKey:['catalogue',term],queryFn:()=>api<CatalogueItem[]>('/vehicles/catalogue?q='+encodeURIComponent(term))})
  const forecast=useMutation({mutationFn:(vehicle:Vehicle)=>api<{model_version:string;method?:'age_mileage_scenario';points:{year:number;value:number}[]}>('/depreciation/predict','POST',{vehicle,years,annual_km:distance})})
  return <Page title={scenario?'Depreciation scenario':'Depreciation forecast'} description={scenario?'Explore how age and distance affect the estimated resale value.':'Project future resale value for a vehicle when a forecasting model is connected.'} action={<StatusPill status={provider}/>}>
    {status.isError&&<Failure error={status.error} retry={()=>status.refetch()}/>}
    <div className="report-grid"><Panel title="Forecast inputs"><form className="stack-form" onSubmit={e=>{e.preventDefault();if(selection)forecast.mutate(selection.vehicle)}}><label className="field"><span>Search the vehicle catalogue</span><input value={term} onChange={e=>{setTerm(e.target.value);setSelection(undefined)}}/></label>
      {catalogue.isError?<Failure error={catalogue.error}/>:catalogue.isPending?<Loading/>:<label className="field"><span>Vehicle</span><select value={selection?catalogue.data.indexOf(selection):''} required onChange={e=>setSelection(e.target.value===''?undefined:catalogue.data[Number(e.target.value)])}><option value="">Choose a vehicle</option>{catalogue.data.map((item,i)=><option value={i} key={i}>{item.label} · {item.vehicle.fuel_type} · {item.vehicle.transmission_type}</option>)}</select></label>}
      <Num label="Forecast horizon (years)" min={1} max={10} step={1} required value={years} onChange={e=>setYears(e.target.valueAsNumber)}/><Num label="Annual distance (km)" min={0} max={1e6} step={1} required value={distance} onChange={e=>setDistance(e.target.valueAsNumber)}/>
      {forecast.isError&&<Failure error={forecast.error}/>}<button className="button primary" disabled={forecast.isPending||!selection||provider?.state!=='available'}><TrendingDown size={17}/>{forecast.isPending?'Calculating…':scenario?'Run scenario':'Generate forecast'}</button></form></Panel>
    <Panel title={scenario?'Estimated resale values':'Resale outlook'} subtitle={forecast.data?.model_version}>
      {scenario&&<p className="quiet">The price model compares historical sales at different ages and distances. Market conditions and vehicle condition are held constant.</p>}
      {forecast.data?<><Chart data={forecast.data.points.map(point=>({name:String(point.year),value:point.value}))} type="line" currency/><div className="table-scroll"><table><thead><tr><th>Year</th><th>Estimated value</th></tr></thead><tbody>{forecast.data.points.map(point=><tr key={point.year}><td>{point.year}</td><td>{inr(point.value)}</td></tr>)}</tbody></table></div></>:<Empty title={provider?.state==='available'?'Choose a vehicle':'No forecast available'} message={provider?.state==='available'?'Select a vehicle and enter how far you expect to drive each year.':provider?.message||'Checking model availability…'}/>}</Panel></div>
  </Page>
}

type Reply={message:string;session_id:number;results?:{tool:string;data:Record<string,unknown>}[]}

type ChatMessage={role:'assistant'|'user';content:string;results?:Reply['results']}
export function Assistant() {
  const status=useStatuses(), provider=status.data?.chat, user=useMe(), client=useQueryClient()
  const [messages,setMessages]=useState<ChatMessage[]>([]),[message,setMessage]=useState(''),[session,setSession]=useState<number>()
  const [savedSession,setSavedSession]=useState<number>()
  const sessions=useQuery({queryKey:['chat-sessions',user.data?.id],queryFn:()=>api<{id:number;created_at:string}[]>('/chat/sessions'),enabled:!!user.data})
  const history=useQuery({queryKey:['chat-messages',savedSession,user.data?.id],queryFn:()=>api<ChatMessage[]>('/chat/sessions/'+savedSession),enabled:!!savedSession&&!!user.data})
  useEffect(()=>{setMessages(history.data||[])},[history.data])
  const ask=useMutation({mutationFn:(text:string)=>api<Reply>('/chat','POST',{message:text,session_id:session||null}),onSuccess:(data,text)=>{setMessages(current=>[...current,{role:'user',content:text},{role:'assistant',content:data.message,results:data.results}]);setSession(data.session_id);setMessage('');client.invalidateQueries({queryKey:['chat-sessions']})}})
  function submit(e:FormEvent<HTMLFormElement>) {e.preventDefault();if(message.trim()&&!ask.isPending)ask.mutate(message.trim())}
  return <Page title="AI buying assistant" description="Ask about valuations, comparison, and what to budget for ownership." action={<StatusPill status={provider}/>}>
    <div className="assistant-grid"><Panel title="Conversations" action={<button className="icon-button" title="New conversation" disabled={ask.isPending} aria-label="New conversation" onClick={()=>{setMessages([]);setSession(undefined);setSavedSession(undefined);setMessage('');ask.reset()}}><Plus size={17}/></button>}>
      {sessions.isError&&<Failure error={sessions.error}/>}<div className="choice-list">{sessions.data?.map(row=><button key={row.id} disabled={ask.isPending} onClick={()=>{setSavedSession(row.id);setSession(row.id);ask.reset()}}><span>Conversation <small>{date(row.created_at)}</small></span></button>)}</div>
      {!sessions.data?.length&&<p className="quiet">Saved conversations appear here.</p>}</Panel>
    <Panel className="assistant-panel" title="Car buying chat" subtitle={provider?.version||undefined}>{status.isError&&<Failure error={status.error}/>} {history.isError&&<Failure error={history.error}/>}
      {provider?.state==='available'&&<p className="quiet">The language model provider processes chat messages. Keep personal or confidential details out of your messages.</p>}
      <div className="messages" aria-live="polite">{history.isFetching?<Loading label="Loading conversation…"/>:messages.length?messages.map((item,i)=><div key={i} className={'bubble '+item.role}>{item.role==='assistant'&&<Bot size={18}/>}<div><p>{item.content}</p>{item.results?.map((result,j)=><details key={j}><summary>{result.tool.replaceAll('_',' ')}</summary>{typeof result.data.price==='number'?<p>{String(result.data.model)} · {inr(result.data.price)}</p>:null}<pre>{JSON.stringify(result.data,null,2)}</pre></details>)}</div></div>):<Empty title={provider?.state==='available'?'Start a conversation':'Assistant unavailable'} message={provider?.state==='available'?'Ask about a vehicle or enter the numbers for an estimated cost.':provider?.message||'Checking provider availability…'} action={!user.data?<Link className="text-button" to="/login">Sign in to use the assistant</Link>:undefined}/>}</div>
      {ask.isError&&<><Failure error={ask.error} retry={()=>ask.mutate(message.trim())}/><p className="quiet">You can use <Link to="/app/predict">valuation</Link> and the <Link to="/app/emi">EMI calculator</Link> directly.</p></>}<form className="chat-form" onSubmit={submit}><input value={message} onChange={e=>setMessage(e.target.value)} maxLength={2000} required aria-label="Ask about a vehicle" placeholder="Ask about a vehicle or a budget…" disabled={!user.data||provider?.state!=='available'}/><button className="button primary" aria-label="Send message" disabled={!user.data||provider?.state!=='available'||ask.isPending||!message.trim()}>{ask.isPending?'Sending…':<Send size={18}/>}</button></form>
    </Panel></div>
  </Page>
}

import { useEffect, useRef, useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Bot, Camera, CarFront, ImagePlus, Plus, Send, TrendingDown, X } from 'lucide-react'
import { Link } from 'react-router-dom'
import { api, date, inr, prefix, type CatalogueItem, type Vehicle } from './api'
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

type Detection={label:string;box:[number,number,number,number];confidence:number;severity?:string}
type DamageResult={width:number;height:number;model_version:string;detections:Detection[]}
type Photo={file:File;url:string}
export function Damage() {
  const status=useStatuses(), provider=status.data?.damage
  const fileInput=useRef<HTMLInputElement>(null), urls=useRef(new Set<string>())
  const [photos,setPhotos]=useState<Photo[]>([]),[progress,setProgress]=useState(0),[drag,setDrag]=useState(false),[validation,setValidation]=useState('')
  const request=useRef<XMLHttpRequest | null>(null)
  useEffect(()=>{const registered=urls.current;return()=>{registered.forEach(url=>URL.revokeObjectURL(url));request.current?.abort()}},[])
  const detect=useMutation({mutationFn:()=>new Promise<DamageResult[]>((resolve,reject)=>{
    const xhr=new XMLHttpRequest(), body=new FormData()
    request.current=xhr
    for(const item of photos)body.append('files',item.file)
    xhr.open('POST',prefix+'/damage/detect')
    xhr.withCredentials=true
    xhr.timeout=90_000
    xhr.upload.onprogress=e=>{if(e.lengthComputable)setProgress(Math.floor(100*e.loaded/e.total))}
    xhr.onload=()=>{try{const data=JSON.parse(xhr.responseText);if(xhr.status>=200&&xhr.status<300)resolve(data);else reject(new Error(typeof data.detail==='string'?data.detail:'The photos could not be analyzed.'))}catch{reject(new Error('Invalid server response.'))}}
    xhr.onerror=()=>reject(new Error('The upload failed. Check your connection.'))
    xhr.ontimeout=()=>reject(new Error('Image analysis timed out.'))
    xhr.onabort=()=>reject(new Error('Upload cancelled.'))
    setProgress(0);xhr.send(body)
  })})
  function add(files:FileList|null) {
    if(!files||!files.length||detect.isPending)return
    const incoming=Array.from(files)
    if(incoming.length+photos.length>4){setValidation('Choose up to four photos.');return}
    if(incoming.some(file=>!['image/jpeg','image/png','image/webp'].includes(file.type)||!file.size||file.size>6*1024*1024)){
      setValidation('Choose JPEG, PNG or WebP files up to 6 MiB each.');return
    }
    detect.reset();setValidation('')
    setPhotos([...photos,...incoming.map(file=>{const url=URL.createObjectURL(file);urls.current.add(url);return {file,url}})])
  }
  function remove(photo:Photo) {
    URL.revokeObjectURL(photo.url);urls.current.delete(photo.url)
    detect.reset();setPhotos(photos.filter(item=>item!==photo))
  }
  return <Page title="Car damage detection" description="Upload vehicle photos and review any visible damage flagged by the configured model." action={<StatusPill status={provider}/>}>
    <Panel title="Vehicle photos" subtitle="JPEG, PNG or WebP · Up to four photos · 6 MiB per photo">
      <input className="sr-only" ref={fileInput} type="file" multiple accept="image/jpeg,image/png,image/webp" aria-label="Select vehicle photos" onChange={e=>{add(e.target.files);e.target.value=''}}/>
      <button type="button" className={'drop-zone '+(drag?'drag':'')} disabled={detect.isPending||photos.length>=4} onDragOver={e=>{e.preventDefault();setDrag(true)}} onDragLeave={()=>setDrag(false)} onDrop={e=>{e.preventDefault();setDrag(false);add(e.dataTransfer.files)}} onClick={()=>fileInput.current?.click()}><span className="tool-icon"><ImagePlus size={25}/></span><strong>Drop vehicle photos here</strong><span>or browse files</span></button>
      {validation&&<Failure error={new Error(validation)}/>} {detect.isError&&<Failure error={detect.error}/>} {status.isError&&<Failure error={status.error} retry={()=>status.refetch()}/>}
      {photos.length>0&&<div className="photos">{photos.map((photo,i)=><figure key={photo.url}><div className="photo"><img src={photo.url} alt={'Vehicle photo '+(i+1)}/>{detect.data?.[i]?.detections.map((item,index)=>{
        const {width,height}=detect.data![i], [x1,y1,x2,y2]=item.box
        return <span className="detection-box" key={index} style={{left:x1/width*100+'%',top:y1/height*100+'%',width:(x2-x1)/width*100+'%',height:(y2-y1)/height*100+'%'}}><span>{item.label} {Math.round(item.confidence*100)}%</span></span>
      })}</div><figcaption><span>{photo.file.name}</span><button className="icon-button" aria-label={'Remove '+photo.file.name} disabled={detect.isPending} onClick={()=>remove(photo)}><X size={16}/></button></figcaption>{detect.data&&<ul className="detection-results">{detect.data[i].detections.length?detect.data[i].detections.map((item,index)=><li key={index}>{item.label} · {Math.round(item.confidence*100)}%{item.severity?' · '+item.severity:''}</li>):<li>No detections returned.</li>}</ul>}</figure>)}</div>}
      {detect.isPending&&<div className="upload-status"><progress value={progress} max={100}/><span>{progress===100?'Processing photos…':progress+'% uploaded'}</span><button className="text-button" onClick={()=>request.current?.abort()}>Cancel upload</button></div>}
      <div className="row-actions"><button className="button primary" disabled={!photos.length||detect.isPending||provider?.state!=='available'} onClick={()=>detect.mutate()}><Camera size={17}/> Analyze photos</button>{provider?.state!=='available'&&<p className="quiet">{provider?.message||'Checking model availability…'}</p>}</div>
    </Panel>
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
      {ask.isError&&<Failure error={ask.error}/>}<form className="chat-form" onSubmit={submit}><input value={message} onChange={e=>setMessage(e.target.value)} maxLength={2000} required aria-label="Ask about a vehicle" placeholder="Ask about a vehicle or a budget…" disabled={!user.data||provider?.state!=='available'}/><button className="button primary" aria-label="Send message" disabled={!user.data||provider?.state!=='available'||ask.isPending||!message.trim()}>{ask.isPending?'Sending…':<Send size={18}/>}</button></form>
    </Panel></div>
  </Page>
}

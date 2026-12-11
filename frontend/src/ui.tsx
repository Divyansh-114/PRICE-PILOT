import { createContext, lazy, Suspense, useContext, useId, useState, type ReactNode, type InputHTMLAttributes } from 'react'
import { useQuery } from '@tanstack/react-query'
import { AlertCircle, ArrowRight, CarFront, Check, Clock3, Database, LoaderCircle } from 'lucide-react'
import { Link } from 'react-router-dom'
import { motion, useReducedMotion } from 'motion/react'
import { api, errorText, type Options, type Point, type Status, type User } from './api'

export const useOptions = () => useQuery({queryKey:['options'], queryFn:()=>api<Options>('/vehicles/options'), staleTime:60*60*1000})
export const useStatuses = () => useQuery({queryKey:['status'], queryFn:()=>api<Record<string,Status>>('/models/status'), staleTime:30_000})
export const useMe = () => useQuery({queryKey:['me'], queryFn:()=>api<User>('/auth/me'), retry:false, staleTime:60_000})

export function Brand() {
  return <Link className="brand" to="/" aria-label="PRICE-PILOT home"><span className="brand-icon"><CarFront size={22}/></span><span>PRICE<span className="brand-dash">-</span>PILOT <small>2.0</small></span></Link>
}
export function Panel({children, className='',title, subtitle, action}: {children:ReactNode; className?:string; title?:string; subtitle?:string; action?:ReactNode}) {
  return <section className={'panel '+className}>{title && <div className="panel-heading"><div><h2>{title}</h2>{subtitle && <p>{subtitle}</p>}</div>{action}</div>}{children}</section>
}
export function Page({title, description, children, action}: {title:string; description?:string; children:ReactNode; action?:ReactNode}) {
  const reduce=useReducedMotion()
  return <motion.div className="page" initial={reduce ? false : {opacity:0,y:5}} animate={{opacity:1,y:0}} transition={{duration:.19}}><header className="page-heading"><div><h1>{title}</h1>{description && <p>{description}</p>}</div>{action}</header>{children}</motion.div>
}
export function Loading({label='Loading…'}:{label?:string}) {
  return <div className="skeleton" role="status"><LoaderCircle size={17} className="spin"/><span>{label}</span></div>
}
export function Failure({error, retry}:{error:unknown; retry?:()=>void}) {
  return <div className="notice notice-error" role="alert"><AlertCircle size={17}/><span>{errorText(error)}</span>{retry&&<button className="text-button" onClick={retry}>Retry</button>}</div>
}
export function Empty({title, message, action}:{title:string; message:string; action?:ReactNode}) {
  return <div className="empty"><span className="tool-icon"><Database size={20}/></span><h3>{title}</h3><p>{message}</p>{action}</div>
}
export function StatusPill({status}:{status?:Status}) {
  const labels = {available:'Available', not_configured:'Awaiting provider', deferred:'Deferred', loading:'Loading',error:'Unavailable'}
  return <span role="status" className={'status '+(status?.state==='available'?'status-green':'status-muted')} title={status?.message || status?.version}><i aria-hidden="true"/>{status ? labels[status.state] : 'Checking'}</span>
}
export function Num({label,error,...input}: InputHTMLAttributes<HTMLInputElement> & {label:string;error?:string}) {
  const id=useId()
  return <label className="field" htmlFor={id}><span>{label}</span><input id={id} type="number" step="any" {...input} aria-invalid={error ? true : undefined} aria-describedby={error ? id+'-error' : input['aria-describedby']}/>{error&&<small id={id+'-error'} role="alert">{error}</small>}</label>
}
export function Pick({label,value,onChange,choices,optional,required,disabled}: {label:string;value:string|number;onChange:(value:string)=>void;choices:(string|number)[];optional?:string;required?:boolean;disabled?:boolean}) {
  const id=useId()
  return <label className="field" htmlFor={id}><span>{label}</span><select id={id} value={value} required={required} disabled={disabled} onChange={event=>onChange(event.target.value)}>{optional&&<option value="">{optional}</option>}{choices.map(option=><option key={option}>{option}</option>)}</select></label>
}
export function SignedOut() {
  return <Empty title="Sign in to continue" message="Your account keeps valuations, comparisons and preferences together." action={<Link className="button primary" to="/login">Sign in <ArrowRight size={16}/></Link>}/>
}
const toastContext = createContext<(text:string)=>void>(()=>undefined)
export function Toasts({children}:{children:ReactNode}) {
  const [notice, setNotice] = useState<{id:number;text:string}>()
  function show(text:string) {
    const id=Date.now()
    setNotice({id,text})
    window.setTimeout(()=>setNotice(current=>current?.id===id?undefined:current),3400)
  }
  return <toastContext.Provider value={show}>{children}{notice&&<div className="toast" role="status"><Check size={18}/>{notice.text}</div>}</toastContext.Provider>
}
export function useToast() { return useContext(toastContext) }

const VisualChart = lazy(() => import('./charts'))
export function Chart(props: {data:Point[]; type?:'bar'|'line'|'pie'; currency?:boolean; compact?:boolean; names?:boolean;horizontal?:boolean}) {
  return <Suspense fallback={<Loading label="Preparing chart…"/>}><VisualChart {...props}/></Suspense>
}
export function DateTag({children}:{children:ReactNode}) {
  return <span className="date-tag"><Clock3 size={14}/>{children}</span>
}

import { useEffect, useState, type FormEvent, type ReactNode } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import {
  ArrowLeftRight, ArrowUpRight, BarChart3, Bookmark, Calculator, Camera, CarFront, ChevronDown,
  CircleHelp, CircleUserRound, Clock3, Command, Gauge, House, LogOut, Menu, MessageCircle,
  Moon, PanelLeftClose, Search, Scale, Sparkles, Sun, TrendingDown, Wallet, X,
} from 'lucide-react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { api, type Theme } from './api'
import { Brand, useMe, useToast } from './ui'

export const nav = [
  {title:'Dashboard', path:'/app', icon:House, group:'Workspace'},
  {title:'Predict price', path:'/app/predict', icon:CarFront, group:'Vehicle tools'},
  {title:'Deal analyzer', path:'/app/deal', icon:Scale, group:'Vehicle tools'},
  {title:'Compare cars', path:'/app/compare', icon:ArrowLeftRight, group:'Vehicle tools'},
  {title:'Recommendations', path:'/app/recommendations', icon:Sparkles, group:'Vehicle tools'},
  {title:'Market insights', path:'/app/market', icon:BarChart3, group:'Intelligence'},
  {title:'Model intelligence', path:'/app/models', icon:Gauge, group:'Intelligence'},
  {title:'Depreciation', path:'/app/depreciation', icon:TrendingDown, group:'Intelligence'},
  {title:'Damage detection', path:'/app/damage', icon:Camera, group:'Intelligence'},
  {title:'Buying assistant', path:'/app/assistant', icon:MessageCircle, group:'Intelligence'},
  {title:'EMI calculator', path:'/app/emi', icon:Calculator, group:'Calculators'},
  {title:'Ownership cost', path:'/app/ownership', icon:Wallet, group:'Calculators'},
  {title:'History', path:'/app/history', icon:Clock3, group:'Your garage'},
  {title:'Saved vehicles', path:'/app/saved', icon:Bookmark, group:'Your garage'},
  {title:'Settings', path:'/app/settings', icon:CircleUserRound, group:'Your garage'},
]
const groups = ['Workspace','Vehicle tools','Intelligence','Calculators','Your garage']

export function PublicLayout() {
  return <div className="public-layout"><header className="public-header"><div className="public-frame"><Brand/><nav aria-label="Public navigation"><Link to="/#features">Features</Link><Link to="/about">Methodology</Link><Link to="/app">Dashboard</Link></nav><div className="public-actions"><Link className="button public-signin" to="/login">Sign in</Link><Link className="button primary" to="/app/predict">Predict price <ArrowUpRight size={16}/></Link></div></div></header>
    <Outlet/><footer className="public-footer"><div className="public-frame"><Brand/><span>Used-car intelligence for India</span><nav aria-label="Footer navigation"><Link to="/about">About</Link><Link to="/privacy">Privacy</Link><Link to="/terms">Terms</Link></nav></div></footer>
  </div>
}
function ThemeToggle({theme}:{theme:Theme}) {
  const [active,setActive]=useState<Theme>(() => (localStorage.getItem('pilot-theme') as Theme) || theme)
  useEffect(()=>{
    const saved=localStorage.getItem('pilot-theme') as Theme | null
    if (!saved) setActive(theme)
  },[theme])
  useEffect(()=>{
    const media=window.matchMedia('(prefers-color-scheme: dark)')
    const apply=()=>document.documentElement.dataset.theme=active==='system'?(media.matches?'dark':'light'):active
    apply()
    media.addEventListener('change',apply)
    const preference=(event:Event)=>setActive((event as CustomEvent<Theme>).detail)
    window.addEventListener('pilot-theme',preference)
    return ()=>{ media.removeEventListener('change',apply);window.removeEventListener('pilot-theme',preference) }
  },[active])
  const dark=active==='dark'||active==='system'&&window.matchMedia('(prefers-color-scheme: dark)').matches
  return <button className="icon-button" aria-label={dark?'Use light theme':'Use dark theme'} title={dark?'Use light theme':'Use dark theme'} onClick={()=>{const next=dark?'light':'dark';localStorage.setItem('pilot-theme',next);setActive(next)}}>{dark?<Sun size={18}/>:<Moon size={18}/>}</button>
}
export function Shell() {
  const [collapsed,setCollapsed]=useState(false)
  const [mobile,setMobile]=useState(false)
  const [search,setSearch]=useState('')
  const [searchOpen,setSearchOpen]=useState(false)
  const [account,setAccount]=useState(false)
  const user=useMe(), location=useLocation(), navigate=useNavigate(), client=useQueryClient(), toast=useToast()
  const pageTitle=nav.find(item=>item.path===location.pathname)?.title || 'Valuation report'
  const filtered=nav.filter(item=> search && item.title.toLowerCase().includes(search.toLowerCase()))
  useEffect(()=>{setMobile(false);setSearchOpen(false);setSearch('');setAccount(false)},[location.pathname])
  useEffect(()=>{
    const keyboard=(event:KeyboardEvent)=>{
      if(event.key==='Escape'){setSearchOpen(false);setAccount(false);setMobile(false)}
      if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==='k'){
        const input=document.getElementById('tool-search')
        if(input){event.preventDefault();input.focus();setSearchOpen(true)}
      }
    }
    window.addEventListener('keydown',keyboard)
    return ()=>window.removeEventListener('keydown',keyboard)
  },[])
  async function signOut() {
    try {
      await api('/auth/logout','POST')
      client.clear()
      navigate('/')
    } catch { toast('Sign out failed. Try again.') }
  }
  function submitSearch(event:FormEvent) {
    event.preventDefault()
    if(filtered[0]) navigate(filtered[0].path)
  }
  return <div className={`workspace ${collapsed?'collapsed':''} ${mobile?'mobile-open':''}`}>
    <a className="skip-link" href="#workspace-main">Skip to content</a>
    {mobile&&<button className="mobile-overlay" aria-label="Close navigation" onClick={()=>setMobile(false)}/>}
    <aside className="sidebar"><div className="sidebar-top"><Brand/><button className="sidebar-toggle" aria-label={collapsed?'Expand sidebar':'Collapse sidebar'} onClick={()=>setCollapsed(!collapsed)}><PanelLeftClose size={17}/></button><button className="sidebar-mobile-close" aria-label="Close navigation" onClick={()=>setMobile(false)}><X size={20}/></button></div>
      <nav aria-label="Workspace navigation" className="side-navigation">{groups.map(group=><div className="side-group" key={group}><span className="nav-label">{group}</span>{nav.filter(item=>item.group===group).map(item=><NavLink key={item.path} title={item.title} to={item.path} end={item.path==='/app'}><item.icon size={17}/><span>{item.title}</span></NavLink>)}</div>)}</nav>
      <div className="sidebar-bottom"><Link to="/about" title="About and methodology"><CircleHelp size={17}/><span>About & methodology</span></Link></div>
    </aside>
    <div className="workspace-right"><header className="topbar"><div className="breadcrumbs"><button className="icon-button mobile-menu" aria-label="Open navigation" onClick={()=>setMobile(true)}><Menu size={21}/></button><Gauge size={17}/><span>Workspace</span><b>/</b><strong>{pageTitle}</strong></div>
      <div className="top-actions"><form className="top-search" onSubmit={submitSearch}><Search size={17}/><input id="tool-search" type="search" placeholder="Search tools…" aria-label="Search tools" value={search} onFocus={()=>setSearchOpen(true)} onChange={event=>{setSearch(event.target.value);setSearchOpen(true)}}/><kbd><Command size={12}/> K</kbd>
        {searchOpen&&search&&<div className="dropdown search-menu">{filtered.length?filtered.map(item=><Link key={item.path} to={item.path}><item.icon size={16}/>{item.title}</Link>):<p>No tools found.</p>}</div>}
      </form><ThemeToggle theme={user.data?.theme||'system'}/>{user.data ? <div className="account"><button aria-label="Account menu" className="account-button" aria-expanded={account} onClick={()=>setAccount(!account)}><span className="avatar">{user.data.name.slice(0,1).toUpperCase()}</span><span>{user.data.name}</span><ChevronDown size={15}/></button>
      {account&&<div className="dropdown account-menu"><Link to="/app/settings"><CircleUserRound size={16}/> Settings</Link><button onClick={signOut}><LogOut size={16}/> Sign out</button></div>}</div> : <Link className="button compact-button" to="/login">Sign in</Link>}</div></header>
      <main className="work-content" id="workspace-main"><Outlet/></main>
    </div>
  </div>
}
export function FeatureLink({icon, title, text, to, color='violet'}:{icon:ReactNode;title:string;text:string;to:string;color?:string}) {
  return <Link to={to} className="feature-link"><span className={'tool-icon '+color}>{icon}</span><span><strong>{title}</strong><small>{text}</small></span><ArrowUpRight size={17} className="feature-arrow"/></Link>
}

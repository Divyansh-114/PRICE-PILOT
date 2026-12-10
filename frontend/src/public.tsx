import { useEffect, type FormEvent, useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { ArrowUpRight, BarChart3, Calculator, CarFront, ChartNoAxesCombined, ChevronDown, Fingerprint, GitCompareArrows, LineChart, Scale, ShieldCheck, Sparkles } from 'lucide-react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { z } from 'zod'
import { api, type User } from './api'
import { FeatureLink } from './layout'
import { Failure } from './ui'

const features=[
  {icon:<CarFront size={23}/>,title:'Price prediction',text:'Estimate value from the car’s actual specifications.',to:'/app/predict',color:'violet'},
  {icon:<Scale size={23}/>,title:'Fair deal analyzer',text:'Measure an asking price against an estimate.',to:'/app/deal',color:'green'},
  {icon:<GitCompareArrows size={23}/>,title:'Vehicle comparison',text:'Review up to four cars side by side.',to:'/app/compare',color:'blue'},
  {icon:<BarChart3 size={23}/>,title:'Market insights',text:'Explore patterns in the historical CarDekho dataset.',to:'/app/market',color:'blue'},
  {icon:<Sparkles size={23}/>,title:'Car recommendations',text:'Filter historical vehicles by budget and preferences.',to:'/app/recommendations',color:'violet'},
  {icon:<Calculator size={23}/>,title:'Cost calculators',text:'Work out monthly payments and ownership expenses.',to:'/app/emi',color:'amber'},
]
export function Landing() {
  const {hash}=useLocation()
  useEffect(()=>{ if(hash) document.getElementById(hash.slice(1))?.scrollIntoView({behavior:'smooth'}) },[hash])
  return <main className="landing">
    <section className="landing-hero"><div className="public-frame landing-hero-inner"><div className="landing-copy">
      <p className="eyebrow"><span/> USED-CAR INTELLIGENCE FOR INDIA</p>
      <h1>Know what a<br className="desktop-break"/> car is <em>worth.</em></h1>
      <p className="hero-description">Get an estimated used-car price, compare your options, and understand what you’ll spend before you buy.</p>
      <div className="hero-actions"><Link className="button primary" to="/app/predict"><CarFront size={19}/> Predict car price</Link><a className="button on-dark" href="#features">Explore features <ChevronDown size={17}/></a></div>
    </div></div></section>
    <div className="landing-strip"><div className="public-frame"><div><Fingerprint size={19}/> Original Random Forest model</div><div><ChartNoAxesCombined size={19}/> Historical CarDekho data</div><div><ShieldCheck size={19}/> Explore tools without an account</div></div></div>
    <section className="public-frame landing-section" id="features"><div className="section-intro"><div><p className="eyebrow ink-eyebrow">THE WORKSPACE</p><h2>From asking price to running cost</h2></div><Link className="text-button" to="/app">Open dashboard <ArrowUpRight size={16}/></Link></div><div className="landing-features">{features.map(feature=><FeatureLink key={feature.to} {...feature}/>)}</div></section>
    <section className="landing-method"><div className="public-frame method-grid"><div><LineChart size={34}/><h2>How a valuation works</h2><p>Enter the car’s age, mileage, engine and other specifications. The original Random Forest estimates its selling price using patterns learned from historical records. You can then check the asking price or download the valuation.</p><Link className="text-button" to="/about">Read the methodology <ArrowUpRight size={16}/></Link></div><div className="method-preview"><span className="tool-icon"><CarFront size={23}/></span><div><strong>Vehicle specifications</strong><p>Model, age, kilometres, fuel and more</p></div><div><strong>Estimated selling price</strong><p>Review the valuation and its available explanation</p></div><Link className="button primary" to="/app/predict">Enter your vehicle</Link></div></div></section>
    <section className="public-frame landing-section faq"><h2>Frequently asked questions</h2>{[
      ['What cars can I value?', 'The form lists vehicle models and categories present in the original training data. You can search for a model by name or brand.'],
      ['Does the estimate include condition or location?', 'The original model uses vehicle specifications. Physical condition, service history and location can affect an actual offer.'],
      ['Where do the market figures come from?', 'The dashboard summarizes the supplied historical CarDekho training dataset. The data has no listing timestamps.'],
      ['Do I need an account?', 'You can try valuations, comparisons and calculators as a guest. An account lets you keep your prediction history, save valuations and store comparisons.'],
    ].map(([question,answer])=><details key={question}><summary>{question}<ChevronDown size={17}/></summary><p>{answer}</p></details>)}</section>
  </main>
}
export function Auth({register=false}:{register?:boolean}) {
  const [validation,setValidation]=useState('')
  const navigate=useNavigate(), client=useQueryClient()
  const action=useMutation({mutationFn:(data:Record<string,string>)=>api<User>(register?'/auth/register':'/auth/login','POST',data),
    onSuccess:(user)=>{client.clear();client.setQueryData(['me'], user);navigate('/app',{replace:true})}})
  function submit(event:FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const values=Object.fromEntries(new FormData(event.currentTarget)) as Record<string,string>
    const test=z.object({email:z.string().email(),password:z.string().min(12).max(128)}).safeParse(values)
    if(!test.success){setValidation('Enter a valid email and a password of 12 to 128 characters.');return}
    setValidation('');action.mutate(values)
  }
  return <main className="auth-screen public-frame"><div className="auth-visual"><span className="eyebrow"><span/> PRICE-PILOT 2.0</span><h2>Find the right car<br/>at the right price.</h2></div><section className="auth-card panel"><div className="tab-row"><Link className={!register?'active':''} to="/login">Sign in</Link><Link className={register?'active':''} to="/register">Register</Link></div>
    <h1>{register?'Create your account':'Welcome back'}</h1><p>{register?'Save vehicles and keep track of your research.':'Sign in to your PRICE-PILOT workspace.'}</p>
    <form onSubmit={submit} key={String(register)}>{register&&<label className="field"><span>Name</span><input name="name" autoComplete="name" required maxLength={100}/></label>}<label className="field"><span>Email</span><input type="email" name="email" autoComplete="email" required maxLength={254}/></label><label className="field"><span>Password</span><input type="password" name="password" autoComplete={register?'new-password':'current-password'} required minLength={12} maxLength={128}/></label>{validation&&<Failure error={new Error(validation)}/>} {action.isError&&<Failure error={action.error}/>}<button className="button primary full" disabled={action.isPending}>{action.isPending?'Please wait…':register?'Create account':'Sign in'}</button></form><Link className="text-button" to="/app">Continue as a guest</Link></section></main>
}
export function Information({kind}:{kind:'about'|'privacy'|'terms'}) {
  return <main className="public-frame info-page">
    {kind==='about'?<><p className="eyebrow ink-eyebrow">MODEL & DATA</p><h1>About PRICE-PILOT 2.0</h1><p>PRICE-PILOT helps people research used cars in India using the original Random Forest regressor and the historical CarDekho training dataset.</p><h2>How prices are estimated</h2><p>The application reconstructs the notebook’s label encoding, one-hot encoding and scaling, then calls the preserved Random Forest. The model uses vehicle specifications and the notebook’s fixed internal row-index input.</p><h2>What the results cover</h2><p>Individual explanations use Tree SHAP when the contributions reconstruct the estimate. The original assets do not establish a calibrated interval. Market charts are descriptive summaries of historical records.</p>
      <h2>Dataset attribution</h2><p>Valuations and market charts use historical records from Manish Kumar’s CarDekho Used Car Dataset. <a className="text-button" href="https://www.kaggle.com/datasets/manishkr1754/cardekho-used-car-data">Dataset</a> · <a className="text-button" href="https://opendatacommons.org/licenses/odbl/1-0/">ODbL 1.0</a> · <a className="text-button" href="https://opendatacommons.org/licenses/dbcl/1-0/">DbCL 1.0</a></p>
      <h2>Technology</h2><p>React, TypeScript and Vite power the interface. FastAPI, SQLAlchemy and PostgreSQL support the API and account storage. Scikit-learn serves the original forest.</p></>
      :kind==='privacy'?<><h1>Privacy</h1><p>Accounts store your name, email, password hash and preferences. Signed-in activity may include valuation inputs, comparisons and saved vehicles. Sessions use an HTTP-only cookie.</p><h2>Photos and chat</h2><p>Photos are processed for the duration of an analysis request when a damage provider is enabled. When the assistant is configured, conversation content is sent to that provider to generate a response and chat messages are saved to your account.</p><h2>Local project</h2><p>Data is stored by the operator of this installation. Contact that operator to request access or deletion.</p></>
      :<><h1>Terms of use</h1><p>PRICE-PILOT provides informational estimates and research tools. Actual prices, loan terms, repair costs and ownership expenses may differ. Inspect a vehicle and confirm its records before committing to a purchase.</p><h2>Use of the service</h2><p>Only submit photos you are entitled to share. Keep your account credentials private. Do not upload personal or confidential information into vehicle photos or assistant messages.</p></>}
    <Link to="/app" className="button primary">Open dashboard</Link>
  </main>
}
export function NotFound() {
  return <main className="public-frame empty not-found"><span className="tool-icon"><CarFront size={24}/></span><h1>Page not found</h1><p>That address doesn’t match a PRICE-PILOT page.</p><Link className="button primary" to="/app">Back to dashboard</Link></main>
}

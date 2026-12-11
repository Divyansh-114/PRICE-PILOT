import { useQuery } from '@tanstack/react-query'
import { Download } from 'lucide-react'
import study from '../../reports/MODEL_METRICS.json'
import audit from '../../reports/COLAB_DATASET_AUDIT.json'
import manifest from '../../reports/COLAB_PRICE_MANIFEST.json'
import reportURL from '../../reports/PRICE_PILOT_COMPLETE_ML_REPORT.pdf?url'
import { api, inr, number, type Status } from './api'
import { Chart, Empty, Failure, Loading, Page, Panel, StatusPill } from './ui'

type Measure = { label: string; value: number; unit: string }
type Evaluation = {
  model_version: string; model_sha256: string; protocol: 'internal_grouped_holdout'|'independent_holdout'|'temporal_holdout';
  dataset: string; target: string; training_samples: number; evaluation_samples: number;
  metrics: Measure[]; charts: { title: string; points: Measure[] }[]; limitations: string[];
}
type Entry = {
  status: Status; evaluation: Evaluation | null;
  dataset?: { name: string; observations: number | null; target: string; algorithm: string; sha256: string };
}
const figures = import.meta.glob<string>('../../reports/figures/colab/*.png', {
  eager:true, query:'?url', import:'default',
})
const figureLabels:Record<string,string> = {
  model_comparison_and_cv:'Validation and grouped cross-validation MAE',
  heldout_predictions_and_residuals:'Held-out actual vs. predicted listings and residuals',
  segment_error_distributions:'Absolute error distributions by vehicle category and price',
  learning_curve_and_importance:'Grouped learning curve and permutation importance',
  shap_summary:'Tree SHAP summary for the research forest',
  shap_waterfall:'Tree SHAP waterfall for a held-out research listing',
  coverage_by_price:'Held-out interval coverage by actual advertised price',
}
const published = [...study.models].sort((left,right)=>left.validation.MAE-right.validation.MAE)
const winner = published.find(row=>row.model===study.selected)

const providers = [ ['price','Price prediction'], ['interval','Prediction intervals'],
  ['forecast','Depreciation'] ] as const
const protocols = {internal_grouped_holdout:'Internal grouped holdout',
  independent_holdout:'Independent holdout', temporal_holdout:'Temporal holdout'}

function ResearchDetails() {
  return <>
    <Panel title="Data and training" subtitle="CarDekho historic Indian-market listing snapshot">
      <dl className="spec-list">
        <div><dt>Source</dt><dd><a href={audit.source}>Kaggle dataset page</a></dd></div>
        <div><dt>License listed by publisher</dt><dd>ODbL 1.0 / DbCL 1.0</dd></div>
        <div><dt>Target</dt><dd>Advertised prices in INR</dd></div>
        <div><dt>Collection dates</dt><dd>Unavailable in the archive</dd></div>
        <div><dt>Groups after preprocessing</dt><dd>{number(audit.clean_groups)}</dd></div>
        {Object.entries(audit.split_sizes).map(([split,count])=><div key={split}><dt>{split==='train'?'Training':split[0].toUpperCase()+split.slice(1)} rows</dt><dd>{number(count)}</dd></div>)}
        <div><dt>Architecture</dt><dd>Numeric imputation and scaling, categorical imputation and one-hot encoding with a Random Forest regressor</dd></div>
        <div><dt>Training configuration</dt><dd>Grouped three-fold search, seed {study.seed}, Scikit-learn {manifest.sklearn_version}</dd></div>
        <div><dt>Candidate size</dt><dd>{winner&&number(winner.size_bytes/1048576)} MiB</dd></div>
        <div><dt>Candidate refit time</dt><dd>{winner&&number(winner.fit_seconds)} s</dd></div>
        <div><dt>Candidate p95 inference</dt><dd>{winner&&number(winner.latency_p95_ms)} ms on Colab CPU</dd></div>
        <div><dt>Candidate SHA-256</dt><dd><code className="evidence-hash">{manifest.model_sha256}</code></dd></div>
      </dl>
      <details><summary>Selected search parameters</summary><pre>{JSON.stringify(winner?.hyperparameters,null,2)}</pre></details>
    </Panel>
    <Panel title="Research candidate comparison" subtitle="Sorted by validation MAE. Held-out scores are shown for shortlisted candidates.">
      <div className="table-scroll" tabIndex={0} aria-label="Scrollable research model comparison"><table><thead><tr><th scope="col">Regressor</th><th scope="col">Validation MAE</th><th scope="col">Grouped CV MAE ± SD</th><th scope="col">Test MAE</th><th scope="col">Test R²</th></tr></thead>
        <tbody>{published.map(row=><tr key={row.model}><th scope="row">{row.model}</th><td>{inr(row.validation.MAE)}</td>
          <td>{inr(row.cv_mae_mean)} ± {inr(row.cv_mae_std)}</td><td>{row.test?inr(row.test.MAE):'—'}</td><td>{row.test?row.test['R²'].toFixed(3):'—'}</td></tr>)}</tbody></table></div>
    </Panel>
    <Panel title="Colab experiment figures" subtitle="The figures describe the research study. The valuation screen uses Tree SHAP for the original production forest.">
      <div className="chart-grid">{Object.entries(figureLabels).map(([key,label])=>{
        const url=figures['../../reports/figures/colab/'+key+'.png']
        return <figure className="evidence-figure" key={key}><a href={url} aria-label={label+' (full size)'}><img loading="lazy" decoding="async" src={url} alt={label}/></a><figcaption>{label}</figcaption></figure>
      })}</div>
    </Panel>
  </>
}

function Evidence({report}:{report:Evaluation}) {
  return <>
    <dl className="spec-list"><div><dt>Evaluation protocol</dt><dd>{protocols[report.protocol]}</dd></div>
      <div><dt>Evaluation dataset</dt><dd>{report.dataset}</dd></div><div><dt>Target</dt><dd>{report.target}</dd></div>
      <div><dt>Training samples</dt><dd>{number(report.training_samples)}</dd></div>
      <div><dt>Evaluation samples</dt><dd>{number(report.evaluation_samples)}</dd></div>
      {report.metrics.map(metric=><div key={metric.label}><dt>{metric.label}</dt><dd>{metric.unit==='INR'?inr(metric.value):`${number(metric.value)}${metric.unit==='score'||metric.unit==='count'?'':` ${metric.unit}`}`}</dd></div>)}
    </dl>
    {report.charts.map(series=><section key={series.title}><h3>{series.title}</h3><Chart horizontal currency={series.points.every(point=>point.unit==='INR')} data={series.points.map(point=>({name:point.label,value:point.value}))}/></section>)}
    <ul>{report.limitations.map(limit=><li key={limit}>{limit}</li>)}</ul>
  </>
}

export function ModelsPage() {
  const query = useQuery({queryKey:['model-intelligence'],
    queryFn:()=>api<Record<typeof providers[number][0],Entry>&{research?:{algorithm:string;price:Evaluation;interval:Evaluation}|null}>('/models/intelligence')})
  const research=query.data?.research
  return <Page title="Model intelligence" description="Production models, evaluation evidence, and data limitations." action={<a className="button secondary" href={reportURL} download="PRICE_PILOT_COMPLETE_ML_REPORT.pdf"><Download size={16}/> Technical report</a>}>
    {query.isPending?<Loading/>:query.isError?<Failure error={query.error} retry={()=>query.refetch()}/>:<><div className="report-grid">
      {providers.map(([key,title])=>{
        const entry=query.data[key], report=entry.evaluation
        return <Panel key={key} title={title} subtitle={entry.status.version || undefined} action={<StatusPill status={entry.status}/> }>
          {entry.status.message&&<p className="quiet">{entry.status.message}</p>}
          {entry.dataset&&<dl className="spec-list"><div><dt>Active model</dt><dd>{entry.dataset.algorithm}</dd></div><div><dt>Dataset</dt><dd>{entry.dataset.name}</dd></div>
            {entry.dataset.observations!=null&&<div><dt>Archived observations</dt><dd>{number(entry.dataset.observations)}</dd></div>}
            <div><dt>Price basis</dt><dd>{entry.dataset.target}</dd></div><div><dt>Model SHA-256</dt><dd><code className="evidence-hash">{entry.status.checksum}</code></dd></div><div><dt>Dataset SHA-256</dt><dd><code className="evidence-hash">{entry.dataset.sha256}</code></dd></div></dl>}
          {report?<Evidence report={report}/>:<Empty title="Evaluation evidence unavailable" message={key==='forecast'&&entry.status.method==='age_mileage_scenario'?'The available tool varies age and mileage using historical prices. Market forecast accuracy has yet to be established.':key==='price'?'Independent results for this exact archive are unavailable. The archived notebook scores cannot be tied to this artifact.':'No interval has passed the accuracy review for production.' }/>}
        </Panel>
      })}
    </div>{research&&<section aria-labelledby="study-heading"><h2 id="study-heading">Colab price experiment</h2>
      <p className="quiet">This study evaluated archived listings. Production valuations use the original Random Forest.</p>
      <div className="report-grid"><Panel title={`${research.algorithm} research candidate`} subtitle={research.price.model_version}><Evidence report={research.price}/></Panel>
        <Panel title="Research interval coverage" subtitle={research.interval.model_version}><Evidence report={research.interval}/></Panel></div>
      <ResearchDetails/>
    </section>}</>}
  </Page>
}

import { useQuery } from '@tanstack/react-query'
import { api, inr, number, type Status } from './api'
import { Chart, Empty, Failure, Loading, Page, Panel, StatusPill } from './ui'

type Measure = { label: string; value: number; unit: string }
type Evaluation = {
  model_version: string; protocol: 'internal_grouped_holdout'|'independent_holdout'|'temporal_holdout';
  dataset: string; target: string; training_samples: number; evaluation_samples: number;
  metrics: Measure[]; charts: { title: string; points: Measure[] }[]; limitations: string[];
}
type Entry = {
  status: Status; evaluation: Evaluation | null;
  dataset?: { name: string; observations: number | null; target: string; algorithm: string };
}
const providers = [ ['price','Price prediction'], ['interval','Prediction intervals'],
  ['damage','Damage detection'], ['forecast','Depreciation'] ] as const
const protocols = {internal_grouped_holdout:'Internal grouped holdout',
  independent_holdout:'Independent holdout', temporal_holdout:'Temporal holdout'}

export function ModelsPage() {
  const query = useQuery({queryKey:['model-intelligence'],
    queryFn:()=>api<Record<typeof providers[number][0],Entry>>('/models/intelligence')})
  return <Page title="Model intelligence" description="Production models, evaluation evidence, and data limitations.">
    {query.isPending?<Loading/>:query.isError?<Failure error={query.error} retry={()=>query.refetch()}/>:<div className="report-grid">
      {providers.map(([key,title])=>{
        const entry=query.data[key], report=entry.evaluation
        return <Panel key={key} title={title} subtitle={entry.status.version || undefined} action={<StatusPill status={entry.status}/> }>
          {entry.status.message&&<p className="quiet">{entry.status.message}</p>}
          {entry.dataset&&<dl className="spec-list"><div><dt>Active model</dt><dd>{entry.dataset.algorithm}</dd></div><div><dt>Dataset</dt><dd>{entry.dataset.name}</dd></div>
            {entry.dataset.observations!=null&&<div><dt>Archived observations</dt><dd>{number(entry.dataset.observations)}</dd></div>}
            <div><dt>Price basis</dt><dd>{entry.dataset.target}</dd></div></dl>}
          {report?<>
            <dl className="spec-list"><div><dt>Evaluation protocol</dt><dd>{protocols[report.protocol]}</dd></div>
              <div><dt>Evaluation dataset</dt><dd>{report.dataset}</dd></div><div><dt>Target</dt><dd>{report.target}</dd></div>
              <div><dt>Training samples</dt><dd>{number(report.training_samples)}</dd></div>
              <div><dt>Evaluation samples</dt><dd>{number(report.evaluation_samples)}</dd></div>
              {report.metrics.map((metric,index)=><div key={index}><dt>{metric.label}</dt><dd>{metric.unit==='INR'?inr(metric.value):`${number(metric.value)}${metric.unit==='score'||metric.unit==='count'?'':` ${metric.unit}`}`}</dd></div>)}
            </dl>
            {report.charts.map((series,index)=><section key={index}><h3>{series.title}</h3><Chart horizontal currency={series.points.every(point=>point.unit==='INR')} data={series.points.map(point=>({name:point.label,value:point.value}))}/></section>)}
            <ul>{report.limitations.map(limit=><li key={limit}>{limit}</li>)}</ul>
          </>:<Empty title="Evaluation evidence unavailable" message={key==='forecast'&&entry.status.method==='age_mileage_scenario'?'The available tool varies age and mileage using historical prices. Market forecast accuracy has yet to be established.':'Metrics appear after an evaluation report has been reviewed for the active model version.'}/>}
        </Panel>
      })}
    </div>}
  </Page>
}

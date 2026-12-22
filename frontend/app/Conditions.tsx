'use client'
import {useState} from 'react'
import {ScanSearch} from 'lucide-react'

type Result = {review:string[],withheld:string[],reason:string}
type Measured = {
    positive:number,total:number,ap:number|null,precision:number,recall:number,
    f1:number,enabled?:boolean
}
type Rows = Record<string,Measured>
export type Report = {
    hold:string[],train_size:number,epoch:number,validation:Rows,test:Rows,external:Rows,
    validation_history:number[]
}

export function ConditionReview({image}:{image:string}){
    const [result,setResult]=useState<Result>()
    const [busy,setBusy]=useState(false)
    const [error,setError]=useState('')
    async function run(){
        setBusy(true)
        setError('')
        setResult(undefined)
        try {
            const res=await fetch('/api/v1/conditions/'+encodeURIComponent(image),{
                method:'POST',headers:{'x-dental':'1'}
            })
            if(!res.ok) throw Error('Could not run the model. Check your session and local model files.')
            setResult(await res.json())
        } catch(e) {
            setError(e instanceof Error?e.message:'Inference failed')
        } finally {setBusy(false)}
    }
    return <section className="conditions">
        <div className="row">
            <h3>Dental findings</h3>
            <button className="primary" onClick={run} disabled={busy}><ScanSearch/>{busy?'Analyzing…':'Check conditions'}</button>
        </div>
        <p>Research only · Adult panoramics · Whole-image review</p>
        {error&&<p role="alert">{error}</p>}
        {result&&<div aria-live="polite">
            <strong>{result.review.length?'Review these model flags':'No review flags returned'}</strong>
            <div className="row">{result.review.map(k=><em key={k}>{k}</em>)}</div>
            <p>{result.reason} Missing flags cannot rule out a finding. The model does not assign tooth numbers.</p>
            {result.withheld.length>0&&<details><summary>Withheld categories ({result.withheld.length})</summary>
                <p>{result.withheld.join(' · ')}</p>
            </details>}
        </div>}
    </section>
}
function pct(x:number|null){return x===null?'—':(100*x).toFixed(1)+'%'}
export function Results({report}:{report:Report}){
    const [split,setSplit]=useState<'test'|'external'>('test')
    const rows=Object.entries(report[split])
    return <section className="conditions">
        <h3>Panoramic condition classifier</h3>
        <p>{report.train_size.toLocaleString('en-US')} training images · {rows.length} labels · checkpoint from epoch {report.epoch}</p>
        <div className="row">
            <button className={split==='test'?'active':''} onClick={()=>setSplit('test')}>Internal test</button>
            <button className={split==='external'?'active':''} onClick={()=>setSplit('external')}>External centers</button>
        </div>
        <p>{rows[0][1].total} radiographs · Whole-image metrics · Patient separation unverified</p>
        <div className="scroll"><table>
            <thead><tr>{['Label','Positive','Average precision','Precision','Recall','F1','Workstation'].map(k=><th key={k}>{k}</th>)}</tr></thead>
            <tbody>{rows.map(([k,v])=><tr key={k}>
                <td>{k}</td><td>{v.positive}</td><td>{pct(v.ap)}</td><td>{pct(v.precision)}</td>
                <td>{pct(v.recall)}</td><td>{pct(v.f1)}</td>
                <td>{!report.hold.includes(k)&&report.validation[k].enabled?'Review':'Withheld'}</td>
            </tr>)}</tbody>
        </table></div>
        <small>Validation sets thresholds. Caries and surgical device prompts are also withheld after external evaluation. Caries flagged 174 of 177 external images. The sole surgical device was missed. An empty AP indicates no positive examples. Precision and recall use zero for empty denominators.</small>
        <details><summary>Validation average precision by epoch</summary>
            {report.validation_history.map((ap,i)=><div key={i}>Epoch {i+1} · {pct(ap)}<div className="bar"><div style={{width:pct(ap)}}/></div></div>)}
        </details>
    </section>
}


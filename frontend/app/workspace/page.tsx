'use client'
import {ConditionReview,Results} from '../Conditions'
import {useState as state,useEffect,useRef} from 'react'
import {LayoutDashboard,Users,ScanLine,GitCompare,BookOpen,MessagesSquare,Network,Activity,ListChecks,Files,Settings,Plus,Moon,ArrowUpRight,ShieldCheck,Maximize,RotateCcw,ChevronRight,Clock,TriangleAlert,CircleCheck,Layers} from 'lucide-react'
const sections=['Dashboard','Patients','New case','Workstation','Verification','Policies','Assistant','Evidence graph','Model lab','Review queue','Reports','Settings']
const icons=[LayoutDashboard,Users,Plus,ScanLine,GitCompare,BookOpen,MessagesSquare,Network,Activity,ListChecks,Files,Settings]
const base='/api/v1/'
async function api(path:string,data?:any){
 const form=data instanceof FormData
 const res=await fetch(base+path,{method:data?'POST':'GET',headers:form?{'x-dental':'1'}:{'x-dental':'1','Content-Type':'application/json'},body:form?data:JSON.stringify(data)})
 const v=await res.json()
 if(!res.ok)throw Error(typeof v.detail==='string'?v.detail:JSON.stringify(v.detail))
 return v
}
const blank={patient:'DG-001',date:new Date().toISOString().slice(0,10),notes:'',claim:null,annotation:null,procedure:'',plan:'',reference:'',policy:1,system:'Universal',image:'',x:.42,y:.48}
export default function Home(){
 const [overlay,O]=state(false)
 const [detection,setDetection]=state<any>(null)
 const [focusBox,setFocusBox]=state(-1)
 const [locating,setLocating]=state(false)
 const [page,P]=state(0),[all,A]=state<any[]>([]),[people,B]=state<any[]>([]),[c,C]=state<any>(blank),[docs,D]=state<any[]>([]),[logs,L]=state<any[]>([]),[model,M]=state<any>({}),[error,E]=state(''),[query,Q]=state(''),[chat,H]=state<string[]>([]),[note,N]=state(''),[zoom,Z]=state(1),[bright,Y]=state(100),[contrast,T]=state(100),[invert,I]=state(false),[pan,U]=state([0,0]),[locked,K]=state(false),[dark,F]=state(false),[mark,G]=state(false),[quality,V]=state<any>(null),[selected,S]=state(''),drag=useRef<any>(null)
 function attempt(fn:()=>Promise<any>){E('');fn().catch(e=>E(e.message))}
 async function load(id=1){
 const [a,b,d,l,m]=await Promise.all(['cases','patients','documents','reviews','models'].map(k=>api(k)))
 A(a);B(b);D(d);L(l);M(m);C(a.find((v:any)=>v.id===id)||a[0]);K(false)
 }
 useEffect(()=>{F(localStorage.theme==='dark');attempt(async()=>{if((await api('health')).locked){try{await load()}catch{K(true)}}else{await api('auth/login',{});await load()}})},[])
 const name=(id:string)=>people.find(p=>p.id===id)?.name
 const issues=all.flatMap(v=>v.issues),pending=all.filter(v=>v.status!=='Reviewed'),history=all.filter(a=>a.patient===c.patient).sort((a,b)=>b.date.localeCompare(a.date))
 const located=detection?.key===c.image?detection:null
 function clearBoxes(){setDetection(null);setFocusBox(-1)}
 function locate(){
    if(located){clearBoxes();return}
    const key=c.image
    attempt(async()=>{
      setLocating(true)
      try{
        const data=await api('detections/'+key,{})
        setDetection({...data,key});setFocusBox(-1);O(false);G(false)
      }finally{setLocating(false)}
    })
 }
 function reset(){clearBoxes();O(false);Z(1);Y(100);T(100);I(false);U([0,0]);G(false)}
 function go(i:number,v?:any){
 if(i===2)C({...blank,patient:v?.patient||c.patient})
 else if(v||!c.id)C(v||all.find(a=>a.id===1))
 if(v||i===2){H([]);N('');V(null);reset()}
 P(i);Q('');S('');E('');window.scrollTo(0,0)
 }
 function update(k:string,v:any){C({...c,[k]:v})}
 function field(k:string,label:string,type='text'){return <label>{label}<input type={type} value={c[k]??''} onChange={e=>update(k,type==='number'?Number(e.target.value)||null:e.target.value)}/></label>}
 function upload(file:File,policy=false){if(!file)return;attempt(async()=>{let data=new FormData();data.append('file',file);let key=await api(policy?'documents/ingest':'radiographs/upload',data);if(policy){D(await api('documents'));update('policy',key)}else{C({...c,image:key,annotation:null,x:.5,y:.5});V(await api('radiographs/analyze?key='+key,{}))}})}
 function decide(status:string,issue=''){attempt(async()=>{await api('reviews?id='+c.id,{status,issue,comment:note});await load(c.id);N('')})}
 const edit=<section><h3>Source evidence</h3>
 {page===2&&<><label>Patient<select value={c.patient} onChange={e=>update('patient',e.target.value)}>{people.map(p=><option value={p.id} key={p.id}>{p.name}</option>)}</select></label><button onClick={()=>{let name=prompt('Synthetic patient name');if(name)attempt(async()=>{let p=await api('patients',{name});B([...people,p]);update('patient',p.id)})}}>+ Create patient</button></>}
 {field('date','Exam date','date')}
 <label className="drop" onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault();upload(e.dataTransfer.files[0])}}>Drop PNG or JPEG<input type="file" accept="image/png,image/jpeg" onChange={e=>upload(e.target.files![0])}/></label>
 {quality&&<small>Mean gray {quality.mean_gray.toFixed(1)} · Laplacian variance {quality.laplacian_variance.toFixed(1)}</small>}
 {field('annotation','Image tooth · Universal','number')}
 <label>Note & plan numbering<select value={c.system} onChange={e=>update('system',e.target.value)}><option>Universal</option><option>FDI</option></select></label>
 <label>Clinical notes<textarea value={c.notes} onChange={e=>update('notes',e.target.value)}/></label>
 {field('plan','Treatment plan')}{field('claim','Claim tooth · Universal','number')}{field('procedure','Procedure')}{field('reference','Claim reference')}
 <label>Policy<select value={c.policy} onChange={e=>update('policy',+e.target.value)}>{docs.map(d=><option key={d.id} value={d.id}>{d.name}</option>)}</select></label>
 <button className="primary" onClick={()=>attempt(async()=>{let v=await api(c.id?'verification/run?id='+c.id:'cases',c);await load(v.id);go(4,v)})}>Save & run verification <ChevronRight/></button></section>
 const review=<section><h3>Reviewer decision</h3><textarea placeholder="Reviewer comment" value={note} onChange={e=>N(e.target.value)}/>{c.issues?.map((a:any)=><article key={a.id}><strong>{a.title}</strong> · {a.status}<p>{a.detail}</p><small>{a.action}</small><div className="row">{['Confirmed','Rejected','Evidence requested'].map(s=><button key={s} onClick={()=>decide(s,a.id)}>{s}</button>)}</div></article>)}<button className="primary" onClick={()=>decide('Reviewed')}>Mark reviewed</button> <button onClick={()=>go(10)}>Report</button>{logs.filter(v=>v.case===c.id).map((v,i)=><p key={i}>{v.time} · {v.status||'Evidence revised'} {v.comment}</p>)}</section>
 const table=(rows:any[])=><section><h3>Examinations <small> / {rows.length}</small></h3><div className="scroll"><table><thead><tr>{['Patient','Exam date','Verification','Status',''].map(k=><th key={k}>{k}</th>)}</tr></thead><tbody>{rows.map(a=><tr key={a.id} onClick={()=>go(4,a)}><td><b>{name(a.patient)}</b><small>{a.patient} · EX-{a.id}</small></td><td>{a.date}</td><td>{a.issues[0]?.title||'No rule flags'}</td><td><em className={a.status==='Reviewed'?'green':''}>{a.status}</em></td><td><ChevronRight/></td></tr>)}</tbody></table></div></section>
 const viewer=<><div className="viewer"><div className="row"><b>{located?'MODEL PREDICTIONS':c.image==='demo'?'STS PANORAMA · FICTIONAL MARKER':'MANUAL ANNOTATION'}</b><button onClick={()=>Z(zoom*1.2)}>+</button><button onClick={()=>Z(zoom/1.2)}>−</button><button onClick={()=>I(!invert)}>Invert</button>{c.image&&model.vision?.includes('U-Net')&&<button onClick={()=>{clearBoxes();O(!overlay)}}>{overlay?'Hide mask':'Segment teeth'}</button>}{c.image&&model.detector&&<button disabled={locating} onClick={locate}>{locating?'Locating…':located?'Hide regions':'Locate findings'}</button>}<button onClick={reset}><RotateCcw/></button><button onClick={e=>e.currentTarget.parentElement!.parentElement!.requestFullscreen()}><Maximize/></button></div>
 <div className="stage" onPointerDown={e=>{drag.current=[e.clientX-pan[0],e.clientY-pan[1]];e.currentTarget.setPointerCapture(e.pointerId)}} onPointerMove={e=>{if(drag.current&&!mark)U([e.clientX-drag.current[0],e.clientY-drag.current[1]])}} onPointerUp={()=>drag.current=null}>
 {c.image?<div style={{position:'relative',transform:'translate('+pan[0]+'px,'+pan[1]+'px) scale('+zoom+')'}} onPointerDown={e=>{if(mark){let r=e.currentTarget.getBoundingClientRect();C({...c,x:(e.clientX-r.left)/r.width,y:(e.clientY-r.top)/r.height});G(false)}}}><img draggable={false} src={base+'images/'+c.image} style={{filter:'brightness('+bright+'%) contrast('+contrast+'%) invert('+Number(invert)+')'}}/>{overlay&&<img alt="Predicted tooth region" draggable={false} src={base+'masks/'+c.image} style={{position:'absolute',inset:0,width:'100%',height:'100%',opacity:.42,pointerEvents:'none'}} onError={()=>{O(false);E('Segmentation failed')}}/>}{located?.boxes.map((b:any,i:number)=><div className="det-region" key={i} style={{left:b.x*100+'%',top:b.y*100+'%',width:b.w*100+'%',height:b.h*100+'%',opacity:focusBox<0||focusBox===i?1:.12}}><span>{i+1}</span></div>)}
{c.annotation&&!overlay&&!located&&<div className="box" style={{left:c.x*100+'%',top:c.y*100+'%'}}><b>#{c.annotation}</b></div>}</div>:'No image attached'}</div>
 {c.image==='demo'&&<p>Real X-ray · STS A_L_070 · Wang et al. · CC BY 4.0</p>}{overlay&&<p>Cyan · predicted tooth regions only. No numbering or disease detection.</p>}<div className="row">Brightness<input type="range" max="200" value={bright} onChange={e=>Y(+e.target.value)}/>Contrast<input type="range" max="200" value={contrast} onChange={e=>T(+e.target.value)}/><button onClick={()=>{clearBoxes();O(false);G(!mark)}}>{mark?'Click image':'Move box'}</button></div></div>
 {located&&<section className="regions"><h3>Predicted regions · {located.boxes.length}</h3>
<p>Adult panoramic research model. Select a region to highlight it. Scores are uncalibrated. Missing boxes cannot rule out disease.</p>
{located.boxes.map((b:any,i:number)=><button className={focusBox===i?'active':''} key={i} onClick={()=>setFocusBox(i===focusBox?-1:i)}>{i+1} · {b.label} · {b.score.toFixed(2)}</button>)}
<details><summary>Enabled categories</summary>{located.enabled.join(' · ')||'No categories met validation criteria'}</details></section>}
{c.image&&model.conditions&&<ConditionReview image={c.image} key={c.image}/>}
 <section><h3>Universal tooth chart</h3><div className="chart">{Array.from({length:32},(_,i)=>i<16?i+1:48-i).map(n=><button key={n} className={c.annotation===n?'primary':c.claim===n?'warn':''} onClick={()=>update('annotation',n)}>{n}</button>)}</div><p>Blue · annotation / Amber · claim. Save with verification.</p>{history.map(v=><button key={v.id} onClick={()=>go(3,v)}>{v.date}</button>)}</section></>
 const ask=(q:string)=>attempt(async()=>H([...chat,q,...await api('assistant/chat',{query:q,id:c.id})]))
 const search=<input placeholder="Search…" value={query} onChange={e=>Q(e.target.value)}/>
 const counts=Array.from(new Set(issues.map(a=>a.title))).map(k=>[k,issues.filter(a=>a.title===k).length]).sort((a,b)=>b[1]-a[1])
 if(locked)return <section><h2>DentalGuard AI</h2><input type="password" onChange={e=>Q(e.target.value)}/><button onClick={()=>attempt(async()=>{await api('auth/login',{password:query});await load()})}>Sign in</button>{error}</section>
 if(!all.length)return <section>{error||'Opening workspace…'}</section>
 return <div className={dark?'dark shell':'shell'}><aside><h2><ShieldCheck/>DentalGuard <span>AI</span></h2><a className="backscan" href="/">← Scan an X-ray</a>{sections.map((s,i)=>{let Icon=icons[i];return <div key={s}>{[0,3,8].includes(i)&&<small>{i===0?'WORKSPACE':i===3?'INTELLIGENCE':'OPERATIONS'}</small>}<button className={page===i?'active':''} onClick={()=>go(i)}><Icon/>{s}</button></div>})}<footer>Muhammad Umer<small>Local research workspace</small></footer></aside>
 <main><header><span>Workspace　 /　 {sections[page]}</span><div className="row"><small>Research only · De-identified data</small><button onClick={()=>{localStorage.theme=dark?'light':'dark';F(!dark)}}><Moon/></button><button className="primary" onClick={()=>go(2)}><Plus/>New case</button></div></header>
 <div className="content"><h1>{page===0?'Review overview':sections[page]}</h1>
 {error&&<article className="warn">{error}</article>}
 {[3,4,5,6,7,10].includes(page)&&<div className="row"><select value={c.id} onChange={e=>go(page,all.find(v=>v.id===+e.target.value))}>{all.map(v=><option key={v.id} value={v.id}>{name(v.patient)} · {v.date} · EX-{v.id}</option>)}</select>{[3,4,10].map(i=><button key={i} onClick={()=>go(i)}>{sections[i]}</button>)}</div>}
 {page===0&&<><p>Clinical documentation and evidence across {people.length} patients</p><div className="stats">{[all.length,pending.length,issues.length,all.length-pending.length].map((v,i)=>{let Icon=[Layers,Clock,TriangleAlert,CircleCheck][i];return <section key={i}><Icon/>{['Examinations','Awaiting review','Inconsistencies','Reviewed'][i]}<h1>{v}</h1></section>})}</div>
 <div className="grid"><div><div className="hero"><div><small>FICTIONAL CASE　 /　 REAL STS X-RAY</small><h2>Alex Morgan　·　DG-001</h2><p>{all.at(-1).issues[0]?.title||'No rule flags'}</p><button onClick={()=>go(4,all.at(-1))}>Inspect evidence <ArrowUpRight/></button></div><img src={base+'images/demo'}/></div>{table([...all].sort((a,b)=>b.date.localeCompare(a.date)).slice(0,6))}</div>
 <div><section><h3>Findings distribution</h3>{counts.slice(0,6).map(([k,n])=><article key={k}>{k}<b style={{float:'right'}}>{n}</b><div className="bar"><div style={{width:n/counts[0][1]*100+'%'}}/></div></article>)}</section><section><h3>Processing</h3>Mean rule latency · {(all.reduce((s,a)=>s+a.ms,0)/all.length).toFixed(2)} ms<p>{model.vision}</p></section><section><h3>Recent reviews & edits</h3>{logs.slice(0,5).map((v,i)=><p key={i}>EX-{v.case} · {v.status||'Revised'} · {v.time}</p>)}{!logs.length&&'No review activity yet'}</section></div></div></>}
 {page===1&&<>{search}{table(all.filter(v=>(name(v.patient)+v.patient).toLowerCase().includes(query.toLowerCase())))}</>}
 {[2,3].includes(page)&&<div className="grid"><div>{viewer}{page===3&&review}</div>{edit}</div>}
 {page===4&&<div className="grid"><div><section><h3>Evidence comparison · saved run</h3>{Object.entries(c.refs||{}).map(([k,v]:any)=><article key={k}><b>{k}　{v.map((n:number)=>'#'+n).join(', ')||'—'}</b><p>{k==='Notes'?c.notes:k==='Claim'?c.procedure:k==='Plan'?c.plan:c.image==='demo'?'Fictional annotation on STS panorama':'Manual source'}</p></article>)}<details><summary>Structured extraction</summary><pre>{JSON.stringify(c.entities,null,2)}</pre></details></section>{review}{viewer}</div>{edit}</div>}
 {page===5&&<section><h3>Policy library</h3><input type="file" onChange={e=>upload(e.target.files![0],true)}/>{search}{docs.filter(d=>(d.name+d.body).toLowerCase().includes(query.toLowerCase())).map(d=><article key={d.id}><b>{d.name} · v{d.id}</b><pre>{d.body}</pre><button onClick={()=>{update('policy',d.id);go(4)}}>Select for verification</button></article>)}</section>}
 {page===6&&<section><h3>Case and policy excerpts</h3>{['Which teeth conflict?','Missing evidence?','Restoration requirements'].map(s=><button key={s} onClick={()=>ask(s)}>{s}</button>)}{chat.map((s,i)=><article key={i}>{s}</article>)}{search}<button onClick={()=>ask(query)}>Ask</button></section>}
 {page===7&&<section>{search}<h3>{name(c.patient)} → EX-{c.id}</h3>{Object.entries({...c.refs,Policy:c.policy_excerpt,Review:c.status}).filter(([k])=>k.toLowerCase().includes(query.toLowerCase())).map(([k,v]:any)=><article key={k}>└── <button onClick={()=>S(k)}>{k}</button> → {JSON.stringify(v)}{selected===k&&<pre>{JSON.stringify(k==='Notes'?c.entities:c.issues,null,2)}</pre>}</article>)}</section>}
 {page===8&&model.conditions&&<Results report={model.conditions}/>}{page===8&&<section><h3>Local runtime</h3><p>STS adult panoramics · mean metrics on 59 held-out images at 192 × 96. Patient separation unverified.</p><pre>{JSON.stringify({...model,conditions:undefined},null,2)}</pre>{all.map(v=><article key={v.id}>EX-{v.id} · Rules {v.ms} ms {v.score&&' · Synthetic score '+v.score}</article>)}</section>}
 {page===9&&table([...pending].sort((a,b)=>Number(b.issues.some((i:any)=>i.priority==='High'))-Number(a.issues.some((i:any)=>i.priority==='High'))||b.issues.length-a.issues.length))}
 {page===10&&<section>{['pdf','json','csv','html'].map(f=><a key={f} onClick={e=>{e.preventDefault();const {href,download}=e.currentTarget;attempt(async()=>{const res=await fetch(href);if(!res.ok)throw Error('Report unavailable');const a=document.createElement('a');a.href=URL.createObjectURL(await res.blob());a.download=download;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000)})}} download={'DG-'+c.id+'.'+f} href={base+'reports/'+c.id+(f==='pdf'?'/pdf':'?fmt='+f)}>Download {f.toUpperCase()}</a>)}<pre>{JSON.stringify(c,null,2)}</pre></section>}
 {page===11&&<section><h3>Local session</h3><button onClick={()=>attempt(async()=>{await api('auth/logout',{});K(true);Q('')})}>Sign out</button><h3>Revision log</h3><pre>{JSON.stringify(logs,null,2)}</pre></section>}
 </div></main></div>
}








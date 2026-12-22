'use client'
import {useEffect,useRef,useState} from 'react'
import {ArrowUpRight,ChevronDown,ChevronRight,ImagePlus,LockKeyhole,ScanLine,ZoomIn,ZoomOut,RotateCcw,Maximize,Minimize,Layers,Focus,Eye,ShieldCheck,Info,Upload,SunMedium,LoaderCircle,Check,ArrowLeft,X} from 'lucide-react'
type Box={label:string,x:number,y:number,w:number,h:number,score:number}
type Scan={image:string,mask:string,boxes:Box[],flags:string[],enabled:string[],width:number,height:number}
const url='/api/v1/'
async function request(path:string,body?:Blob|string){
 const r=await fetch(url+path,{method:body?'POST':'GET',headers:{'x-dental':'1','Content-Type':typeof body==='string'?'application/json':'application/octet-stream'},body,cache:'no-store'})
 if(!r.ok){
   const msg=await r.json().catch(()=>({}))
   throw Error(typeof msg.detail==='string'?msg.detail:'Local analysis failed. Check the API and try again.')
 }
 return r
}
function Brand(){return <div className="word"><svg width="41" height="44" viewBox="0 0 44 46" fill="none" aria-hidden="true"><path d="M22 2 41 9v11c0 11-9 19-19 24C12 39 3 31 3 20V9Z" fill="#10483e"/><path d="M22 13c-4-2-10-3-10 3 0 3 2 5 3 10 1 6 4 6 5 0s4-6 5 0 4 6 5 0c1-5 3-7 3-10 0-6-7-5-11-3Z" fill="#c9f988"/><path d="m21 17 3 3 7-8" stroke="#10483e" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round"/></svg>DentalGuard<span>AI</span></div>}
const modes=['Original','Regions','Tooth mask']
export default function Studio(){
 const [scan,set]=useState<Scan>(),[demo,D]=useState(true),[busy,B]=useState(true),[error,E]=useState(''),[mode,M]=useState(1),[active,A]=useState(-1),[zoom,Z]=useState(1),[pan,P]=useState([0,0]),[light,L]=useState(100),[hover,H]=useState(false),[help,J]=useState(false),[full,F]=useState(false),[locked,K]=useState(false)
 const picker=useRef<HTMLInputElement>(null),drag=useRef<number[]>(null),start=useRef(false),serial=useRef(0)
 function reset(){P([0,0]);Z(1);L(100);A(-1)}
 function select(i:number){M(i);A(-1)}
 async function analyze(file?:File){
   const id=++serial.current
   B(true);E('');set(undefined);D(!file);reset();M(1)
   try{
     if(file&&(!['image/jpeg','image/png'].includes(file.type)||file.size>10000000))throw Error('Select a JPEG or PNG up to 10 MB.')
     const body=file||await (await request('preview/example')).blob()
     const v=await (await request('preview',body)).json()
     if(id===serial.current)set(v)
   }catch(e){if(id===serial.current)E((e as Error).message)}
   finally{if(id===serial.current)B(false)}
 }
 async function login(password?:string){
   try{
     if(password===undefined&&(await (await request('health')).json()).locked){
        try{await request('models')}catch{K(true);B(false);return}
     }else await request('auth/login',JSON.stringify({password:password||''}))
     K(false);await analyze()
   }catch(e){E((e as Error).message);B(false)}
 }
 useEffect(()=>{
   if(!start.current){start.current=true;login()}
   const change=()=>F(!!document.fullscreenElement)
   document.addEventListener('fullscreenchange',change)
   return ()=>document.removeEventListener('fullscreenchange',change)
 },[])
 function scale(v:number){Z(Math.max(1,Math.min(4,v)));if(v<=1)P([0,0])}
 function inspect(i:number){
   if(!scan)return
   M(1);reset()
   A(active===i?-1:i)
 }
 const groups=Array.from(new Set(scan?.boxes.map(b=>b.label)))
 return <div className="studio">
 <nav><div className="wrap barline"><Brand/><div className="links">
 <button onClick={()=>J(true)}><Info/>How it works</button>
 <a href="/workspace">Workspace <ArrowUpRight/></a></div></div></nav>
 {locked?<form className="signin" onSubmit={e=>{e.preventDefault();login(String(new FormData(e.currentTarget).get('pw')))}}><h2>Unlock your local studio</h2><input placeholder="Password" name="pw" type="password"/><button>Sign in</button><p>{error}</p></form>:
 <div className="wrap">
 <div className="mast"><div><div className="eyebrow"><span/> IMAGING WORKSPACE</div><h1>X-ray studio<span>.</span></h1></div>
 <div className="secure"><LockKeyhole/> Local processing <i/> Research only</div></div>
 <div className="desk">
 <div className="leftdesk">
 <div className="lightbox">
 <div className="filmbar"><div><ScanLine/><strong>{demo?'Sample panorama':'Your panorama'}</strong>{scan&&<code>{scan.width} × {scan.height}</code>}</div>
 <div className="icons"><button title="Zoom out" onClick={()=>scale(zoom-.25)}><ZoomOut/></button><code>{Math.round(zoom*100)}%</code><button title="Zoom in" onClick={()=>scale(zoom+.25)}><ZoomIn/></button><button title="Reset view" onClick={reset}><RotateCcw/></button><button title="Fullscreen" onClick={e=>{if(full)document.exitFullscreen();else e.currentTarget.closest('.lightbox')?.requestFullscreen()}}>{full?<Minimize/>:<Maximize/>}</button></div></div>
 <div className="film" style={{cursor:zoom>1?'grab':'default'}} onPointerDown={e=>{drag.current=[e.clientX-pan[0],e.clientY-pan[1]];e.currentTarget.setPointerCapture(e.pointerId)}} onPointerUp={()=>drag.current=null} onPointerCancel={()=>drag.current=null} onPointerMove={e=>{if(!drag.current||zoom<=1)return
 const dx=e.currentTarget.clientWidth*(zoom-1)/2,dy=e.currentTarget.clientHeight*(zoom-1)/2
 P([Math.min(dx,Math.max(-dx,e.clientX-drag.current[0])),Math.min(dy,Math.max(-dy,e.clientY-drag.current[1]))])}}>
 {scan?<div className="plate" style={{transform:'translate('+pan[0]+'px,'+pan[1]+'px) scale('+zoom+')',aspectRatio:scan.width+'/'+scan.height,width:'min(100%, '+(scan.width/scan.height*(full?74:54))+'vh)'}}>
 <img alt="Panoramic radiograph" draggable={false} src={scan.image} style={{filter:'brightness('+light+'%)'}}/>
 {mode===2&&<img className="mask" alt="Predicted tooth mask" src={scan.mask}/>}
 {mode===1&&scan.boxes.map((b,i)=><div className={'roi '+(b.label==='Impacted tooth'?'mint':'gold')+(active===i?' chosen':'')} key={i} style={{opacity:active===-1||active===i?1:.15,left:b.x*100+'%',top:b.y*100+'%',width:b.w*100+'%',height:b.h*100+'%'}}><b>{i+1}</b></div>)}</div>:<div className="empty">{busy?<><LoaderCircle className="spin"/>Running local models…</>:<><ImagePlus/>Choose a panoramic image</>}</div>}
 </div>
 <div className="tools"><div className="switcher">{modes.map((m,i)=>{const Icon=[Eye,Focus,Layers][i];return <button key={m} aria-pressed={i===mode} onClick={()=>select(i)}><Icon/>{m}</button>})}</div>
 <div className="exposure"><SunMedium/><input aria-label="Brightness" type="range" min="30" max="180" value={light} onChange={e=>L(+e.target.value)}/></div></div>
 </div>
 <div className="caption">{demo?<span>Sample · STS A_L_004 · Wang et al. · CC BY 4.0</span>:<button onClick={()=>analyze()}><ArrowLeft/>Clear & return to sample</button>}
 <span>{mode===1?groups.map(k=><span key={k}><i className={k==='Impacted tooth'?'mint':'gold'}/>{k}</span>):mode===2?'Teal · estimated tooth area':'Source image · grayscale'}</span></div>
 </div>
 <div className="rail">
 <input ref={picker} hidden type="file" accept="image/jpeg,image/png" onChange={e=>{const f=e.target.files?.[0];if(f)analyze(f);e.target.value=''}}/>
 <button className={'pick '+(hover?'over':'')} disabled={locked} onClick={()=>picker.current?.click()} onDragOver={e=>{e.preventDefault();H(true)}} onDragLeave={()=>H(false)} onDrop={e=>{e.preventDefault();H(false);if(e.dataTransfer.files.length)analyze(e.dataTransfer.files[0])}}>
 <span className="up"><Upload/></span><span><strong>{demo?'Upload your X-ray':'Replace X-ray'}</strong><small>Drop or browse · JPG / PNG · 10 MB</small></span><ArrowUpRight/></button>
 {error&&<div className="problem" role="alert">{error}<button onClick={()=>login()}>Reload sample</button></div>}
 <div className="findings"><div className="findhead"><h2>Review regions</h2><span>{scan?.boxes.length??'–'}</span></div>
 <p>{busy?'Checking the panorama locally…':scan?.boxes.length?'Select a region to highlight it on the X-ray.':scan?'No regions passed the display thresholds. This cannot rule out disease.':'Results appear here after analysis.'}</p>
 {scan?.boxes.map((b,i)=><button className={'finding '+(active===i?'picked':'')} key={i} onClick={()=>inspect(i)} aria-pressed={active===i}><b className={b.label==='Impacted tooth'?'mint':'gold'}>{i+1}</b><strong>{b.label}</strong><code>{b.score.toFixed(2)}</code><ChevronRight/></button>)}
 {scan&&<details><summary>Whole-image flags <ChevronDown/></summary><p>{scan.flags.join(' · ')||'No flags returned'}</p><p>These separate classifier results have no location or tooth number.</p></details>}
 </div></div></div>
 <div className="caution"><ShieldCheck/><p><strong>For research use only.</strong> Use a de-identified adult panoramic X-ray. Scores are uncalibrated. These models can miss findings and flag healthy areas. Ask a dentist to interpret your X-ray.</p></div>
 <div className="foot"><span>DentalGuard AI　 /　 Muhammad Umer</span><span>Local studio　·　Detector 081</span></div>
 </div>}
 {help&&<div className="veil" onClick={()=>J(false)}><div role="dialog" aria-label="How it works" onClick={e=>e.stopPropagation()}><button className="close" onClick={()=>J(false)} aria-label="Close"><X/></button><h2>How it works</h2><h3>01　Choose a panorama</h3><p>Use a de-identified adult panoramic X-ray, up to 16 megapixels. Crop out names and identifiers first. This studio sends pixels to your local API and does not save the upload to a patient record. Workspace uploads are saved separately.</p><h3>02　Inspect the overlays</h3><p>Regions highlights possible impacted teeth and endodontic treatments only. The mask estimates tooth areas. Zoom in and drag to pan. Numbers identify regions, not teeth.</p><h3>03　Check the limitations</h3><p>Scores rank model responses. They are not probabilities. This tool cannot diagnose cavities, bone loss or other conditions. The sample was chosen because the model returned regions.</p></div></div>}
 </div>
}

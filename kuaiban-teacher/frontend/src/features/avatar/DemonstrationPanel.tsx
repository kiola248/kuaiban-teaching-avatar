import {forwardRef,useImperativeHandle,useRef,useState} from 'react';
import {Play,Pause,RotateCcw} from 'lucide-react';
import TeacherStage,{type StageHandle} from './TeacherStage';
import type {Action} from '../../shared/contracts';
export interface DemonstrationHandle {pause():void;show(actionId:string):void;}
const DemonstrationPanel=forwardRef<DemonstrationHandle,{actions:Action[];onStart:()=>void}>(function DemonstrationPanel({actions,onStart},ref){
 const [actionId,setActionId]=useState('hands_demo');const [rate,setRate]=useState(1);const [playing,setPlaying]=useState(false);const [error,setError]=useState('');
 const container=useRef<HTMLElement>(null);const stage=useRef<StageHandle>(null);const selected=actions.find(action=>action.id===actionId)||actions[0];
 function show(id:string){stage.current?.pause();setActionId(id);setError('');}
 useImperativeHandle(ref,()=>({pause(){stage.current?.pause();},show(id){show(id);container.current?.scrollIntoView({behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'});}}),[]);
 async function play(replay=false){try{setError('');onStart();if(playing&&!replay)stage.current?.pause();else if(replay)await stage.current?.replay();else await stage.current?.play();}catch{setError('播放未开始，请使用视频内的播放按钮。');}}
 return <section className="demonstration-panel" id="demonstrations" ref={container} aria-labelledby="demo-title"><div className="panel-heading"><div><span className="small-label">看动作，找节奏</span><h2 id="demo-title">{selected?.title||'数字人示范'}</h2></div><span className="video-tag">动作对照</span></div>
 {selected?<TeacherStage ref={stage} action={selected} rate={rate} onPlaying={value=>{setPlaying(value);if(value)onStart();}}/>:<div className="video-loading">正在等待动作目录</div>}
 <div className="stage-controls"><button className="primary small" onClick={()=>void play()} disabled={!selected}>{playing?<Pause size={17}/>:<Play size={17}/>} {playing?'暂停示范':'播放示范'}</button><button className="icon-button" onClick={()=>void play(true)} disabled={!selected} aria-label="重播动作"><RotateCcw size={18}/></button><label className="speed">速度<select aria-label="播放速度" value={rate} onChange={event=>setRate(Number(event.target.value))}><option value={.5}>0.5×</option><option value={.75}>0.75×</option><option value={1}>1×</option></select></label></div>
 {error&&<p className="error" role="alert">{error}</p>}
 <p className="stage-caption">{selected?.description}<span>可暂停、拖动进度或慢放。现有视频不对应新回答的实时口型。</span></p>
 <div className="action-tabs" aria-label="动作资源">{actions.map(action=><button key={action.id} aria-pressed={selected?.id===action.id} className={selected?.id===action.id?'action-tab selected':'action-tab'} onClick={()=>{onStart();show(action.id);}}><Play size={15}/><span>{action.title}</span><span className="action-kind">{action.id==='slow_demo'?'慢放':'对照'}</span></button>)}</div>
 </section>;
});
export default DemonstrationPanel;

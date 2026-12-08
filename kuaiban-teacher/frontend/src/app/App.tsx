import {useRef} from 'react';
import {BookOpen,GraduationCap,Headphones,History,Leaf,Play,RotateCcw,Trash2} from 'lucide-react';
import DemonstrationPanel,{type DemonstrationHandle} from '../features/avatar/DemonstrationPanel';
import ConversationPanel from '../features/teaching/ConversationPanel';
import {useTeachingSession} from '../features/teaching/useTeachingSession';
import {useSpeechPlayback} from '../features/speech/useSpeechPlayback';
import {useClassroomResources} from './useClassroomResources';
import {audiences,questions} from '../features/teaching/content';
import type {Audience} from '../shared/contracts';

export default function App(){
 const resources=useClassroomResources();const session=useTeachingSession();
 const demonstration=useRef<DemonstrationHandle>(null);const sample=useRef<HTMLAudioElement>(null);
 const speech=useSpeechPlayback(()=>{demonstration.current?.pause();sample.current?.pause();});
 function stopAudio(){speech.stop();sample.current?.pause();}
 function ask(question:string){stopAudio();void session.ask(question);}
 function changeMode(mode:Audience){stopAudio();session.changeAudience(mode);}
 function showDemo(id:string){stopAudio();demonstration.current?.show(id);}
 return <div className="app-shell"><a href="#conversation" className="skip-link">跳到教学问答</a>
 <aside className="sidebar"><a href="#classroom" className="brand"><span className="brand-mark">板</span><span>板上有声<small>快板数字人课堂</small></span></a><nav aria-label="课堂导航"><a className="nav-item active" href="#conversation"><GraduationCap size={20}/>互动课堂</a><a className="nav-item" href="#demonstrations"><Play size={19}/>动作示范</a><a className="nav-item" href="#sources"><BookOpen size={19}/>资料来源</a><a className="nav-item" href="#study-history"><History size={19}/>本次学习</a></nav><div className="sidebar-bottom"><div className="bamboo" aria-hidden="true"><i/><i/><i/></div><p>一副竹板，一段传承。</p><small>听讲解，也看门道。</small></div></aside>
 <main id="classroom"><header className="topbar"><span className="breadcrumb"><Leaf size={16}/>非遗学习 / 互动课堂</span><div className="connection-status" aria-live="polite"><span className={resources.connected?'dot':'dot offline'}/><span>{resources.connected?'项目知识库已接入':resources.checking?'正在连接课堂':'课堂连接中断'}</span><button aria-label="重新连接课堂" className="icon-button" disabled={resources.checking} onClick={()=>void resources.reload()}><RotateCcw size={16}/></button></div></header>
 <div className="page-heading"><div><h1>听一段板声，学一点门道。</h1><p className="intro">选一种讲解方式，把不懂的问清楚，把动作看仔细。</p></div><div className="lesson-note"><BookOpen size={18}/><span>资料可查，动作可回看<small>{resources.health?.knowledge_status?.approved??'—'} 条项目已审核资料</small></span></div></div>
 {resources.error&&<div className="connection-error" role="alert"><span>{resources.error}</span><button onClick={()=>void resources.reload()} disabled={resources.checking}>重新连接</button></div>}
 <div className="classroom-grid"><DemonstrationPanel ref={demonstration} actions={resources.actions} onStart={stopAudio}/><ConversationPanel session={session} speech={speech} connected={resources.connected} onAsk={ask} onMode={changeMode} onDemo={showDemo}/></div>
 <section className="explore" aria-labelledby="explore-title"><div><h2 id="explore-title">从这些问题开始</h2><p>先认识结构，再观察动作。</p></div><div className="question-chips">{questions.map(question=><button key={question} disabled={session.loading||!resources.connected} onClick={()=>ask(question)}>{question}</button>)}</div></section>
 <section className="study-history" id="study-history" aria-labelledby="history-title"><div className="section-title"><h2 id="history-title"><History size={18}/>本次学习</h2>{session.history.length>0&&<button className="text-button" onClick={()=>{stopAudio();session.reset();}}><Trash2 size={15}/>清空本次记录</button>}</div>{session.history.length?<div className="history-items">{session.history.map(item=><button key={item.message_id} className={session.answer.message_id===item.message_id?'history-item current':'history-item'} aria-pressed={session.answer.message_id===item.message_id} onClick={()=>{stopAudio();session.restore(item);}}><span>{item.question}</span><small>{audiences.find(mode=>mode.id===item.audience)?.name}讲解</small></button>)}</div>:<p className="empty-history">提问后，最近的讲解会保留在这里，方便随时回看。关闭或刷新页面后清除。</p>}</section>
 <section className="voice-sample"><div className="sample-copy"><Headphones size={25}/><div><h2>听一段角色声音</h2><p>这是已有的音色克隆试听。当前回答{resources.health?.speech==='voxcpm2'?'使用角色音色播报。':'使用普通朗读。'}</p></div></div><audio ref={sample} controls preload="metadata" src="/media/voice.wav" aria-label="已有语音克隆试听" onPlay={()=>{speech.stop();demonstration.current?.pause();}}/></section>
 <footer><span>板上有声 · 快板教学数字人</span><span>项目研究与辅助学习</span></footer></main></div>;
}

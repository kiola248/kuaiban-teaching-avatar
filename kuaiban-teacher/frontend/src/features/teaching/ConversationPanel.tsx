import {useEffect,useState} from 'react';
import {MessageCircle,Volume2,Pause,Send,RotateCcw,Square,Copy,Check} from 'lucide-react';
import type {TeachingSession} from './useTeachingSession';
import type {SpeechPlayback} from '../speech/useSpeechPlayback';
import SourceList from './SourceList';
import {audiences} from './content';
import type {Audience} from '../../shared/contracts';
interface Props {session:TeachingSession;speech:SpeechPlayback;connected:boolean;onAsk:(question:string)=>void;onMode:(mode:Audience)=>void;onDemo:(id:string)=>void;}
export default function ConversationPanel({session,speech,connected,onAsk,onMode,onDemo}:Props){
 const {answer,audience,input,setInput,loading,error}=session;const [copied,setCopied]=useState(false);const [copyError,setCopyError]=useState('');
 useEffect(()=>{setCopied(false);setCopyError('');},[answer.message_id]);
 async function copy(){try{await navigator.clipboard.writeText(answer.answer);setCopied(true);}catch{setCopyError('复制未完成，可直接选择答案文字复制。');}}
 return <section className="conversation-panel" id="conversation" aria-labelledby="conversation-title">
 <div className="conversation-header"><span className="teacher-icon"><MessageCircle size={24}/></span><div><h2 id="conversation-title">和快板老师聊一聊</h2><p>有依据的讲解，适合你的表达。</p></div></div>
 <fieldset className="audience"><legend>选择讲解方式</legend><div className="audience-options">{audiences.map(mode=><button type="button" disabled={loading||!connected} aria-pressed={mode.id===audience} key={mode.id} className={mode.id===audience?'audience-button selected':'audience-button'} onClick={()=>onMode(mode.id)}>{mode.name}<small>{mode.hint}</small></button>)}</div></fieldset>
 <div className="answer-area" aria-live="polite" aria-busy={loading}>
 <div className="answer-meta"><span>{loading?'正在查找资料':answer.message_id==='welcome'?'课堂导览':answer.boundary?'资料不足':answer.mode==='model'?'知识库讲解':'已审核资料摘录'}</span><span>{audiences.find(mode=>mode.id===answer.audience)?.name}模式</span></div>
 <h3>{loading?'正在整理讲解…':answer.question}</h3>
 <p>{loading?'正在查找已审核资料，准备讲解与来源。':answer.answer}</p>
 {loading?<div className="answer-actions"><button className="text-button" onClick={session.cancel}><Square size={15}/>停止等待</button></div>:answer.message_id!=='welcome'&&<div className="answer-actions"><button className="text-button" onClick={()=>speech.busy?speech.stop():void speech.speak(answer.answer)}>{speech.busy?<Pause size={17}/>:<Volume2 size={17}/>} {speech.busy?'停止朗读':'听讲解'}</button><button className="text-button" onClick={()=>void copy()}>{copied?<Check size={16}/>:<Copy size={16}/>} {copied?'已复制':'复制答案'}</button>{answer.action_ids.map(id=><button key={id} className="text-button" onClick={()=>onDemo(id)}>查看相关示范</button>)}</div>}
 {answer.notice&&!loading&&<p className="speech-status" role="status">{answer.notice}</p>}{speech.status&&<p className="speech-status" role="status">{speech.status}</p>}{copyError&&<p className="speech-status">{copyError}</p>}
 </div>
 {!loading&&<SourceList key={answer.message_id} sources={answer.sources} started={answer.message_id!=='welcome'}/>}
 {error&&<div className="error" role="alert"><span>{error}</span><button type="button" onClick={session.retry}><RotateCcw size={15}/>重试提问</button></div>}
 <form className="question-form" onSubmit={event=>{event.preventDefault();onAsk(input);}}><label htmlFor="question">你想了解什么？</label><div className="question-input"><textarea id="question" maxLength={500} rows={2} value={input} onChange={event=>setInput(event.target.value)} placeholder="例如：小板由哪些部分组成？" onKeyDown={event=>{if(event.key==='Enter'&&!event.shiftKey&&!event.nativeEvent.isComposing){event.preventDefault();if(!loading&&connected)onAsk(input);}}}/><button type="submit" className="send-button" disabled={loading||!connected||!input.trim()} aria-label="发送问题"><Send size={21}/></button></div><small>Enter 提问，Shift + Enter 换行<span>{input.length}/500</span></small></form>
 </section>;
}

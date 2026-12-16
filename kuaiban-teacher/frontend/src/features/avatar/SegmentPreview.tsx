import {useEffect,useRef,useState} from 'react';
import FaceFramePreview from './FaceFramePreview';
import {api} from '../../shared/api';
import type {Answer} from '../../shared/contracts';

type Segment={audio_url:string;frames_url:string;index:number;start_sample:number};

export default function SegmentPreview(){
 const [question,setQuestion]=useState('');
 const [answer,setAnswer]=useState<Answer|null>(null);
 const [segment,setSegment]=useState<Segment|null>(null);
 const [status,setStatus]=useState('');
 const active=useRef<AbortController|null>(null);
 const ended=useRef<(()=>void)|null>(null);
 function stop(){
  active.current?.abort();
  ended.current=null;
  setSegment(null);
  setStatus('');
 }
 useEffect(()=>()=>active.current?.abort(),[]);
 async function ask(){
  stop();
  setAnswer(null);
  const request=new AbortController();
  active.current=request;
  const pending:Segment[]=[];
  let playing=false,done=false,error='';
  function advance(){
   if(request.signal.aborted||playing)return;
   const next=pending.shift();
   if(next){
    playing=true;
    setSegment(next);
    setStatus(`第 ${next.index+1} 句已就绪`);
   }else setStatus(error||(done?'播报结束':'正在等待音频和口型…'));
  }
  ended.current=()=>{playing=false;advance();};
  setStatus('正在检索知识库…');
  try{
   const reply=await api<Answer>('/api/teaching/ask',{question,audience:'general'},{signal:request.signal});
   if(request.signal.aborted)return;
   setAnswer(reply);
   setStatus('正在生成第一句…');
   const response=await fetch('/api/avatar/segments',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({text:reply.answer}),signal:request.signal});
   if(!response.ok||!response.body)throw Error('逐句服务不可用。');
   const reader=response.body.pipeThrough(new TextDecoderStream()).getReader();
   let buffer='';
   try{
    for(;;){
     const chunk=await reader.read();
     if(chunk.done)break;
     buffer+=chunk.value;
     const lines=buffer.split('\n');
     buffer=lines.pop()??'';
     for(const line of lines){
      const event=JSON.parse(line);
      if(event.type==='segment'){pending.push(event);advance();}
      if(event.type==='error')error=event.message;
     }
    }
   }finally{reader.releaseLock();}
  }catch(cause){error=cause instanceof Error?cause.message:'生成失败。';}
  finally{done=true;advance();}
 }
 return <main>
  <h1>逐句语音与口型参数验证</h1>
  <form onSubmit={event=>{event.preventDefault();void ask();}}>
   <label>问题 <input value={question} onChange={event=>setQuestion(event.target.value)} required maxLength={500}/></label>
   <button>提交</button><button type="button" onClick={stop}>停止</button>
  </form>
  {answer&&<div><p>{answer.answer}</p><ul>{answer.sources.map((source,index)=><li key={index}>{source.title}</li>)}</ul></div>}
  <p role="status">{status}</p>
  {segment&&<FaceFramePreview key={segment.audio_url} audioUrl={segment.audio_url}
   framesUrl={segment.frames_url} onEnded={()=>ended.current?.()}/>}
 </main>;
}

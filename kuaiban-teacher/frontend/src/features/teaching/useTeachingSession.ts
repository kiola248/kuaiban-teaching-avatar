import {useCallback,useEffect,useRef,useState} from 'react';
import {api} from '../../shared/api';
import type {Answer,Audience} from '../../shared/contracts';
import {welcome} from './content';
const historyKey='kuaiban.classroom.history.v1';
function loadHistory():Answer[]{
 try{
  const rows=JSON.parse(localStorage.getItem(historyKey)??'[]');
  return Array.isArray(rows)?rows.filter(row=>row&&typeof row.question==='string'&&typeof row.answer==='string'&&Array.isArray(row.sources)&&Array.isArray(row.action_ids)&&typeof row.message_id==='string'&&['child','general','professional'].includes(row.audience)).slice(0,100):[];
 }catch{return [];}
}
export function useTeachingSession(onAnswer?:(answer:Answer)=>void){
 const [audience,setAudience]=useState<Audience>('general');
 const [input,setInput]=useState('');
 const [answer,setAnswer]=useState<Answer>(welcome);
 const [history,setHistory]=useState<Answer[]>(loadHistory);
 const [storageError,setStorageError]=useState(false);
 function saveHistory(rows:Answer[]){
  setHistory(rows);
  try{
   if(rows.length)localStorage.setItem(historyKey,JSON.stringify(rows));
   else localStorage.removeItem(historyKey);
   setStorageError(false);
  }catch{setStorageError(true);}
 }
 const [loading,setLoading]=useState(false);
 const [error,setError]=useState('');
 const controller=useRef<AbortController|null>(null);
 const generation=useRef(0);
 const lastRequest=useRef<{question:string;audience:Audience}|null>(null);
 useEffect(()=>()=>{generation.current++;controller.current?.abort();},[]);
 const cancel=useCallback(()=>{generation.current++;controller.current?.abort();controller.current=null;setLoading(false);},[]);
 async function ask(question:string,mode:Audience=audience){
  const text=question.trim();
  if(!text)return;
  cancel();const id=generation.current;const request=new AbortController();controller.current=request;
  lastRequest.current={question:text,audience:mode};setLoading(true);setError('');
  const active=answer.message_id==='welcome'?history.find(x=>!x.boundary):answer;
  const anchor=active?.contextQuestion||active?.question;
  const context=anchor&&!active?.boundary?[anchor]:[];
  try {
   const result=await api<Answer>('/api/teaching/ask',{question:text,audience:mode,conversation_id:answer.conversation_id,history:context.slice(-5)},{signal:request.signal});
   if(generation.current!==id)return;
   if(result.inherited){
    const board=result.sources[0]?.entry_id.match(/^kb_(xiaoban|daban)_/);
    result.contextQuestion=board?(board[1]==='xiaoban'?'小板':'大板')+(/一共[五两]片/.test(result.answer)?'有几片':result.sources[0].title):anchor;
   }
   setAnswer(result);setAudience(result.audience);
   saveHistory([result,...history].slice(0,100));
   setInput(current=>current.trim()===text?'':current);
   onAnswer?.(result);
  } catch(cause){
   if(generation.current===id&&!request.signal.aborted)setError(cause instanceof Error?cause.message:'提问失败，请重试。');
  } finally {if(generation.current===id){setLoading(false);controller.current=null;}}
 }
 function changeAudience(mode:Audience){setAudience(mode);if(answer.message_id!=='welcome')void ask(answer.question,mode);}
 function restore(item:Answer){cancel();setError('');setAnswer(item);setAudience(item.audience);onAnswer?.(item);}
 function retry(){if(lastRequest.current)void ask(lastRequest.current.question,lastRequest.current.audience);}
 function reset(){cancel();setError('');setAnswer(welcome);setInput('');saveHistory([]);setAudience('general');lastRequest.current=null;}
 function favorite(id:string){saveHistory(history.map(h=>h.message_id===id?{...h,favorite:!h.favorite}:h));}
 function remove(id:string){
  saveHistory(history.filter(h=>h.message_id!==id));
  if(answer.message_id===id){setAnswer(welcome);lastRequest.current=null;}
 }
 return {favorite,remove,storageError,audience,input,setInput,answer,history,loading,error,ask,changeAudience,cancel,retry,restore,reset};
}
export type TeachingSession = ReturnType<typeof useTeachingSession>;

import {useCallback,useEffect,useRef,useState} from 'react';
import {api} from '../../shared/api';
import type {Answer,Audience} from '../../shared/contracts';
import {welcome} from './content';
export function useTeachingSession(){
 const [audience,setAudience]=useState<Audience>('general');
 const [input,setInput]=useState('');
 const [answer,setAnswer]=useState<Answer>(welcome);
 const [history,setHistory]=useState<Answer[]>([]);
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
  const context=history.filter(item=>!item.boundary&&!item.inherited).map(item=>item.question).reverse();
  try {
   const result=await api<Answer>('/api/teaching/ask',{question:text,audience:mode,conversation_id:answer.conversation_id,history:context.slice(-5)},{signal:request.signal});
   if(generation.current!==id)return;
   setAnswer(result);setAudience(result.audience);
   setHistory(previous=>[result,...previous.filter(item=>!(item.question===result.question&&item.audience===result.audience))].slice(0,6));
   setInput(current=>current.trim()===text?'':current);
  } catch(cause){
   if(generation.current===id&&!request.signal.aborted)setError(cause instanceof Error?cause.message:'提问失败，请重试。');
  } finally {if(generation.current===id){setLoading(false);controller.current=null;}}
 }
 function changeAudience(mode:Audience){setAudience(mode);if(answer.message_id!=='welcome')void ask(answer.question,mode);}
 function restore(item:Answer){cancel();setError('');setAnswer(item);setAudience(item.audience);}
 function retry(){if(lastRequest.current)void ask(lastRequest.current.question,lastRequest.current.audience);}
 function reset(){cancel();setError('');setAnswer(welcome);setInput('');setHistory([]);setAudience('general');lastRequest.current=null;}
 return {audience,input,setInput,answer,history,loading,error,ask,changeAudience,cancel,retry,restore,reset};
}
export type TeachingSession = ReturnType<typeof useTeachingSession>;

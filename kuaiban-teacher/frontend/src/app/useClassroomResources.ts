import {useCallback,useEffect,useRef,useState} from 'react';
import {api} from '../shared/api';
import type {Action,Health} from '../shared/contracts';
export function useClassroomResources(){
 const [actions,setActions]=useState<Action[]>([]);const [health,setHealth]=useState<Health|null>(null);
 const [error,setError]=useState('');const [checking,setChecking]=useState(true);
 const controller=useRef<AbortController|null>(null);
 const reload=useCallback(async()=>{
  controller.current?.abort();const request=new AbortController();controller.current=request;setChecking(true);setError('');
  const [media,service]=await Promise.allSettled([
   api<{actions:Action[]}>('/api/actions',undefined,{signal:request.signal,timeoutMs:10000}),
   api<Health>('/api/health',undefined,{signal:request.signal,timeoutMs:10000}),
  ]);
  if(request.signal.aborted)return;
  if(media.status==='fulfilled')setActions(media.value.actions);
  if(service.status==='fulfilled'){setHealth(service.value);}else setHealth(null);
  if(service.status==='rejected')setError('问答服务暂不可用，仍可查看已加载的动作示范。');
  else if(media.status==='rejected')setError('动作目录加载失败，请重新连接。');
  setChecking(false);
 },[]);
 useEffect(()=>{void reload();return()=>controller.current?.abort();},[reload]);
 return {actions,health,error,checking,reload,connected:!!health?.ok};
}

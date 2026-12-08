import {useCallback,useEffect,useRef,useState} from 'react';
import {api} from '../../shared/api';
export function useSpeechPlayback(onStart:()=>void){
 const [status,setStatus]=useState('');const [busy,setBusy]=useState(false);
 const audio=useRef<HTMLAudioElement|null>(null);const controller=useRef<AbortController|null>(null);const serial=useRef(0);
 const startCallback=useRef(onStart);startCallback.current=onStart;
 const stop=useCallback(()=>{
  serial.current++;controller.current?.abort();controller.current=null;
  audio.current?.pause();audio.current=null;window.speechSynthesis?.cancel();setBusy(false);setStatus('');
 },[]);
 useEffect(()=>()=>{serial.current++;controller.current?.abort();audio.current?.pause();window.speechSynthesis?.cancel();},[]);
 function browserSpeak(text:string,token:number){
  if(!window.speechSynthesis){setStatus('当前浏览器无法朗读，可阅读文字或播放声音试听。');setBusy(false);return;}
  const utterance=new SpeechSynthesisUtterance(text);utterance.lang='zh-CN';utterance.rate=.95;
  const voice=window.speechSynthesis.getVoices().find(item=>item.lang.startsWith('zh'));if(voice)utterance.voice=voice;
  utterance.onend=()=>{if(token===serial.current){setBusy(false);setStatus('朗读结束');}};
  utterance.onerror=()=>{if(token===serial.current){setBusy(false);setStatus('朗读不可用，请检查系统中文语音。');}};
  setStatus('普通朗读中');window.speechSynthesis.speak(utterance);
 }
 async function speak(text:string){
  stop();startCallback.current();const token=serial.current;const request=new AbortController();controller.current=request;
  setBusy(true);setStatus('正在准备语音…');
  try{
   const data=await api<{audio_url:string|null}>('/api/speech/synthesize',{text},{signal:request.signal});
   if(token!==serial.current)return;
   if(!data.audio_url){browserSpeak(text,token);return;}
   const player=new Audio(data.audio_url);audio.current=player;
   player.onended=()=>{if(token===serial.current){setBusy(false);setStatus('讲解结束');}};
   player.onerror=()=>{if(token===serial.current){setBusy(false);setStatus('角色语音播放失败，请重新播放。');}};
   await player.play();if(token!==serial.current){player.pause();return;}setStatus('角色语音播放中');
  }catch{if(token===serial.current&&!request.signal.aborted)browserSpeak(text,token);}
 }
 return {speak,stop,status,busy};
}
export type SpeechPlayback = ReturnType<typeof useSpeechPlayback>;

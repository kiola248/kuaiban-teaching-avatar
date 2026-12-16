import {useCallback,useEffect,useRef,useState} from 'react';
import {api} from '../../shared/api';
export function useSpeechPlayback(onStart:()=>void,offline=false){
 const [status,setStatus]=useState('');const [busy,setBusy]=useState(false);
 const [videoUrl,setVideoUrl]=useState<string|null>(null);
 const endSegment=useRef<(()=>void)|null>(null);
 const audio=useRef<HTMLAudioElement|null>(null);const controller=useRef<AbortController|null>(null);const serial=useRef(0);
 const startCallback=useRef(onStart);startCallback.current=onStart;
 const stop=useCallback(()=>{
  endSegment.current=null;serial.current++;controller.current?.abort();controller.current=null;
  audio.current?.pause();audio.current=null;window.speechSynthesis?.cancel();setBusy(false);setStatus('');setVideoUrl(null);
 },[]);
 useEffect(()=>()=>{serial.current++;controller.current?.abort();audio.current?.pause();window.speechSynthesis?.cancel();},[]);
 function browserSpeak(text:string,token:number){
  if(!window.speechSynthesis){setStatus('当前浏览器无法朗读，可阅读文字或播放声音试听。');setBusy(false);return;}
  const utterance=new SpeechSynthesisUtterance(text);utterance.lang='zh-CN';utterance.rate=.95;
  const voice=window.speechSynthesis.getVoices().find(item=>item.lang.startsWith('zh')&&(!offline||item.localService));if(offline&&!voice){setBusy(false);setStatus('暂无本地音视频或中文朗读声音，请阅读文字。');return;}if(voice)utterance.voice=voice;
  utterance.onend=()=>{if(token===serial.current){setBusy(false);setStatus('朗读结束');}};
  utterance.onerror=()=>{if(token===serial.current){setBusy(false);setStatus('朗读不可用，请检查系统中文语音。');}};
  setStatus('普通朗读中');window.speechSynthesis.speak(utterance);
 }
 async function speak(text:string){
  stop();startCallback.current();const token=serial.current;const request=new AbortController();controller.current=request;
  setBusy(true);setStatus('正在准备语音…');
  try{
   const data=await api<{audio_url:string|null}>('/api/speech/synthesize',{text},{signal:request.signal,timeoutMs:190000});
   if(token!==serial.current)return;
   if(!data.audio_url){browserSpeak(text,token);return;}
   const player=new Audio(data.audio_url);audio.current=player;
   player.onended=()=>{if(token===serial.current){setBusy(false);setStatus('讲解结束');}};
   player.onerror=()=>{if(token===serial.current){setBusy(false);setStatus('角色语音播放失败，请重新播放。');}};
   await player.play();if(token!==serial.current){player.pause();return;}setStatus('角色语音播放中');
  }catch{if(token===serial.current&&!request.signal.aborted)browserSpeak(text,token);}
 }
 async function speakWithAvatar(text:string){
  stop();
  startCallback.current();
  const token=serial.current;
  const request=new AbortController();
  controller.current=request;
  if(offline){
   setBusy(true);
   setStatus('正在查找本地讲解…');
   try{
    const clip=await api<{video_url:string|null}>('/api/avatar/reply',{text},{signal:request.signal,timeoutMs:5000});
    if(token!==serial.current)return;
    if(!clip.video_url)return speak(text);
    endSegment.current=()=>{if(token===serial.current){setBusy(false);setStatus('本地数字人讲解结束');}};
    setVideoUrl(clip.video_url);
    setStatus('本地数字人讲解，可使用视频控件播放');
   }catch{if(token===serial.current)return speak(text);}
   return;
  }
  const sentences=text.trim().match(/[^。！？；\n]+(?:[。！？；]+|$)|[^。！？；\n]+(?=\n)/g)
   ?.map(sentence=>sentence.trim()).filter(Boolean) ?? [];
  if(!sentences.length)return;
  const state={urls:[] as string[],playing:false,finished:false,error:'',next:0};
  function advance(){
   if(token!==serial.current||state.playing)return;
   const url=state.urls.shift();
   if(url){
    state.playing=true;
    state.next++;
    setVideoUrl(url);
    setStatus(`播放第 ${state.next}/${sentences.length} 句`);
   }else if(state.finished){
    setBusy(false);
    setStatus(state.error||'数字人回答播放完毕。');
   }else{
    setStatus(state.next?'正在等待下一句…':'正在生成第一句…');
   }
  }
  endSegment.current=()=>{state.playing=false;advance();};
  setBusy(true);
  advance();
  try{
   for(const sentence of sentences){
    if(request.signal.aborted)return;
    const result=await api<{video_url:string}>('/api/avatar/reply',{text:sentence},
     {signal:request.signal,timeoutMs:800000});
    if(token!==serial.current)return;
    state.urls.push(result.video_url);
    advance();
   }
  }catch(error){
   if(!request.signal.aborted)state.error=error instanceof Error?error.message:'数字人回答生成失败。';
  }finally{
   state.finished=true;
   advance();
  }
 }
 function finishAvatarSegment(){endSegment.current?.();}

 return {speak,speakWithAvatar,videoUrl,finishAvatarSegment,stop,status,busy};
}
export type SpeechPlayback = ReturnType<typeof useSpeechPlayback>;

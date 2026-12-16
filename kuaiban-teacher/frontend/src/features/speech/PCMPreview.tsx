import {useEffect,useRef,useState} from 'react';
const workletUrl=new URL('./pcm-worklet.js',import.meta.url).href;

export default function PCMPreview(){
 const [text,setText]=useState('小板怎么打？我们先来看握板动作。');
 const [status,setStatus]=useState('');
 const active=useRef<{context:AudioContext;request:AbortController}|null>(null);
 function stop(){
  const old=active.current;
  active.current=null;
  old?.request.abort();
  if(old&&old.context.state!=='closed')void old.context.close();
 }
 useEffect(()=>stop,[]);
 async function play(){
  stop();
  const request=new AbortController();
  const context=new AudioContext({sampleRate:48000});
  active.current={context,request};
  setStatus('正在连接流式语音…');
  const start=performance.now();
  try{
   await context.resume();
   await context.audioWorklet.addModule(workletUrl);
   const node=new AudioWorkletNode(context,'speech-pcm',{numberOfInputs:0,outputChannelCount:[1]});
   node.connect(context.destination);
   let firstSound:number|undefined;
   node.port.onmessage=({data})=>{
    if(request.signal.aborted)return;
    if(data==='playing'){
     firstSound??=(performance.now()-start)/1000;
     setStatus(`正在播放 · 首音 ${firstSound.toFixed(2)} 秒`);
    }
    if(data==='buffering')setStatus('正在缓冲…');
    if(data==='ended'){stop();setStatus('播放完毕');}
   };
   const response=await fetch('/api/speech/pcm',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text}),signal:request.signal});
   if(!response.ok)throw Error((await response.json()).error||'流式语音不可用。');
   if(!response.body||Number(response.headers.get('X-Sample-Rate'))!==context.sampleRate)throw Error('PCM 采样率不匹配。');
   const reader=response.body.getReader();
   let low:number|undefined;
   try{
    for(;;){
     const {value,done}=await reader.read();
     if(done)break;
     const samples=new Float32Array(Math.floor((value.length+(low===undefined?0:1))/2));
     let index=0;
     for(const byte of value){
      if(low===undefined)low=byte;
      else{samples[index++]=((low+byte*256+32768)%65536-32768)/32768;low=undefined;}
     }
     if(samples.length)node.port.postMessage(samples,[samples.buffer]);
    }
   }finally{reader.releaseLock();}
   if(low!==undefined)throw Error('PCM 流结尾缺少字节。');
   node.port.postMessage('end');
  }catch(error){
   if(request.signal.aborted)return;
   stop();
   setStatus(error instanceof Error?error.message:'生成失败。');
  }
 }
 return <main><h1>流式语音验证</h1>
  <form onSubmit={event=>{event.preventDefault();void play();}}>
   <label>测试文本 <textarea value={text} onChange={event=>setText(event.target.value)} required maxLength={2000}/></label>
   <button>播放</button><button type="button" onClick={()=>{stop();setStatus('已停止');}}>停止</button>
  </form>
  <p role="status">{status}</p>
 </main>;
}

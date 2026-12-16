import {useEffect,useRef,useState} from 'react';

type Frame={time:number;weights:Record<string,number>};

export default function FaceFramePreview({audioUrl='/media/face-preview/audio.wav',framesUrl='/media/face-preview/frames.json',onEnded}:{
 audioUrl?:string;framesUrl?:string;onEnded?:()=>void;
}){
 const [ready,setReady]=useState(false);
 const audio=useRef<HTMLAudioElement>(null);
 const canvas=useRef<HTMLCanvasElement>(null);
 useEffect(()=>{
  const request=new AbortController();
  const clock=audio.current;
  const surface=canvas.current;
  const ctx=surface?.getContext('2d');
  if(!clock||!surface||!ctx)return;
  let tick=0;
  async function load(){
   const response=await fetch(framesUrl,{signal:request.signal});
   if(!response.ok)throw Error('Face frames unavailable');
   const {fps,frames}:{fps:number;frames:Frame[]}=await response.json();
   function draw(){
    if(!clock||!surface||!ctx||request.signal.aborted)return;
    const position=Math.min(clock.currentTime*fps,frames.length-1);
    const i=Math.floor(position);
    const next=frames[Math.min(i+1,frames.length-1)];
    const a=frames[i].weights;
    const interpolate=(key:string)=>a[key]+(next.weights[key]-a[key])*(position-i);
    const jaw=interpolate('jaw_x');
    ctx.clearRect(0,0,480,180);
    ctx.fillStyle='#202f26';
    ctx.font='16px sans-serif';
    ctx.fillText(`下颌 ${jaw.toFixed(3)} rad · 音频 ${clock.currentTime.toFixed(2)} s · 第 ${i+1} 帧`,12,24);
    ctx.strokeStyle='#456959';
    ctx.strokeRect(12,38,440,15);
    ctx.fillRect(12,38,Math.min(jaw/.22,1)*440,15);
    ctx.fillText('ARTalk 100 维表情参数',12,80);
    for(let j=0;j<100;j++){
     const value=interpolate('expr_'+j);
     ctx.fillRect(13+j*4.5,131,3,-value*9);
    }
    surface.dataset.frame=String(i);
    tick=requestAnimationFrame(draw);
   }
   setReady(true);
   draw();
  }
  void load().catch(()=>{if(!request.signal.aborted)ctx.fillText('面部参数未能加载',12,24);});
  return()=>{request.abort();cancelAnimationFrame(tick);};
 },[framesUrl]);
 return <section aria-label="面部参数验证">
  <h2>面部参数验证</h2>
  <p>下颌与表情参数随音频变化</p>
  <audio ref={audio} controls src={ready?audioUrl:undefined} autoPlay={ready&&!!onEnded} onEnded={onEnded}/>
  <canvas ref={canvas} width={480} height={180} style={{maxWidth:'100%',display:'block'}} aria-label="下颌与表情参数"/>
 </section>;
}

import {useRef,useState} from 'react';
import {captions} from './captions';
import type {SpeechPlayback} from '../speech/useSpeechPlayback';

export default function AnswerPlayer({speech}:{speech:SpeechPlayback}){
 const player=useRef<HTMLVideoElement>(null);
 const box=useRef<HTMLElement>(null);
 const [speed,setSpeed]=useState(1);
 const [show,setShow]=useState(true);
 const [error,setError]=useState('');
 const src=speech.videoUrl!;
 const cues=captions[src.split('/').slice(-2)[0]??'']??[];
 function setup(v:HTMLVideoElement){
  v.playbackRate=speed;
  if(cues.length&&!v.textTracks.length){
   const track=v.addTextTrack('captions','中文','zh-CN');
   let start=0;
   for(const [end,text] of cues){
    track.addCue(new VTTCue(start,end,text));start=end;
   }
   track.mode=show?'showing':'hidden';
  }
  if(matchMedia('(max-width: 900px)').matches)v.scrollIntoView({block:'nearest'});
 }
 async function fullscreen(){
  try{
   if(document.fullscreenElement)await document.exitFullscreen();
   else if(box.current?.requestFullscreen)await box.current.requestFullscreen();
   else (player.current as HTMLVideoElement & {webkitEnterFullscreen:()=>void}).webkitEnterFullscreen();
  }catch{setError('请使用视频控件进入全屏。');}
 }
 return <section ref={box} aria-label="本轮数字人回答" className="avatar-answer">
  <div className="panel-heading"><h2>数字人讲解</h2><button className="text-button" onClick={speech.stop}>返回动作示范</button></div>
  <video ref={player} key={src} controls autoPlay playsInline src={src} onLoadedMetadata={e=>setup(e.currentTarget)}
   onRateChange={e=>setSpeed(e.currentTarget.playbackRate)}
   onEnded={speech.finishAvatarSegment} onError={speech.stop}/>
  <div className="play-tools">
   <button onClick={()=>{const v=player.current!;v.currentTime=0;void v.play().catch(()=>setError('请使用视频控件播放。'));}}>重播</button>
   <select aria-label="讲解速度" value={speed} onChange={e=>{player.current!.playbackRate=Number(e.target.value);}}>
    {[0.5,0.75,1,1.25,1.5,2].map(n=><option key={n} value={n}>{n}×</option>)}
   </select>
   <button disabled={!cues.length} aria-pressed={show} onClick={()=>{
    const t=player.current?.textTracks[0];if(t){t.mode=show?'hidden':'showing';setShow(!show);}
   }}>字幕</button>
   <button onClick={fullscreen}>全屏</button>
  </div>{error&&<p role="alert">{error}</p>}
 </section>;
}

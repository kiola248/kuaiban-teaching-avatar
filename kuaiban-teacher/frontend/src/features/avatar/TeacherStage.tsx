import {forwardRef,useEffect,useImperativeHandle,useRef,useState} from 'react';
import type {Action} from '../../shared/contracts';
export interface GaussianRendererAdapter {
 load(manifestUrl:string):Promise<void>;
 playAction(actionId:string):Promise<void>;
 applyFaceFrames(frames:Array<{time:number;weights:Record<string,number>}>):void;
 pause():void;
 dispose():void;
}
export interface StageHandle {pause():void;play():Promise<void>;replay():Promise<void>;}
const TeacherStage=forwardRef<StageHandle,{action:Action;rate:number;onPlaying:(playing:boolean)=>void}>(function TeacherStage({action,rate,onPlaying},ref){
 const video=useRef<HTMLVideoElement>(null);const [error,setError]=useState(false);
 const callback=useRef(onPlaying);callback.current=onPlaying;
 useEffect(()=>{setError(false);callback.current(false);},[action.id]);
 useEffect(()=>{if(video.current)video.current.playbackRate=rate;},[rate,action.id]);
 useImperativeHandle(ref,()=>({pause(){video.current?.pause();},async play(){await video.current?.play();},async replay(){if(video.current){video.current.currentTime=0;await video.current.play();}}}),[]);
 return <div className="video-stage"><video ref={video} key={action.id} controls playsInline preload="metadata" poster={action.poster} src={action.url} onLoadedMetadata={()=>{if(video.current)video.current.playbackRate=rate;}} onPlay={()=>onPlaying(true)} onPause={()=>onPlaying(false)} onEnded={()=>onPlaying(false)} onError={()=>setError(true)} aria-label={action.title}/>{error&&<div className="video-error" role="alert">动作视频未能加载，请重新连接课堂或切换其他示范。</div>}</div>;
});
export default TeacherStage;

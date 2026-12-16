import PCMPreview from '../features/speech/PCMPreview';
import SegmentPreview from '../features/avatar/SegmentPreview';
import FaceFramePreview from '../features/avatar/FaceFramePreview';
import {useRef} from 'react';
import {RotateCcw} from 'lucide-react';
import DemonstrationPanel,{type DemonstrationHandle} from '../features/avatar/DemonstrationPanel';
import ConversationPanel from '../features/teaching/ConversationPanel';
import {useTeachingSession} from '../features/teaching/useTeachingSession';
import {useSpeechPlayback} from '../features/speech/useSpeechPlayback';
import {useClassroomResources} from './useClassroomResources';
import HistoryPanel from '../features/teaching/HistoryPanel';
import AnswerPlayer from '../features/avatar/AnswerPlayer';
import type {Audience} from '../shared/contracts';

export default function App(){
 if(new URLSearchParams(location.search).has("pcm-preview"))return <PCMPreview/>;
 if(new URLSearchParams(location.search).has("segment-preview"))return <SegmentPreview/>;
 if(new URLSearchParams(location.search).has("face-preview"))return <FaceFramePreview/>;
 return <Classroom/>;
}
function Classroom(){
 const resources=useClassroomResources();
 const demonstration=useRef<DemonstrationHandle>(null);
 const speech=useSpeechPlayback(()=>{demonstration.current?.pause();},!!resources.health?.offline);
 const session=useTeachingSession(answer=>{
  if(resources.health?.avatar_reply&&!answer.boundary&&answer.answer.trim())void speech.speakWithAvatar(answer.answer);
 });
 function stopAudio(){speech.stop();}
 function ask(question:string){stopAudio();void session.ask(question);}
 function changeMode(mode:Audience){stopAudio();session.changeAudience(mode);}
 function showDemo(id:string){stopAudio();requestAnimationFrame(()=>demonstration.current?.show(id));}
 return <div className="app-shell"><a href="#conversation" className="skip-link">跳到教学问答</a>
 <main id="classroom"><header className="topbar"><h1><span aria-hidden="true">板</span>快板数字人重建及交互系统</h1><div className="connection-status" aria-live="polite"><span className={resources.connected?'dot':'dot offline'}/><span>{resources.connected?(resources.health?.offline?'离线课堂 · 本地播放':'项目知识库已接入'):resources.checking?'正在连接课堂':'课堂连接中断'}</span><button aria-label="重新连接课堂" className="icon-button" disabled={resources.checking} onClick={()=>void resources.reload()}><RotateCcw size={16}/></button></div></header>
 {resources.error&&<div className="connection-error" role="alert"><span>{resources.error}</span><button onClick={()=>void resources.reload()} disabled={resources.checking}>重新连接</button></div>}
 <div className="classroom-grid">
 <div className="class-stage">
 <div hidden={!!speech.videoUrl}><DemonstrationPanel ref={demonstration} actions={resources.actions} onStart={stopAudio}/></div>
 {speech.videoUrl&&<AnswerPlayer speech={speech}/>}
 </div>
 <ConversationPanel session={session} speech={speech} avatarReplyEnabled={!!resources.health?.avatar_reply} connected={resources.connected} onAsk={ask} onMode={changeMode} onDemo={showDemo}/></div>
 {session.storageError&&<p role="alert">浏览器未能更新本地记录，刷新后可能无法保留本次更改。</p>}
 {session.history.length>0&&<HistoryPanel session={session} stop={stopAudio}/>}
 </main></div>;
}

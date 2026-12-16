import {useState} from 'react';
import {Star,Trash2} from 'lucide-react';
import type {TeachingSession} from './useTeachingSession';
import {audiences} from './content';

export default function HistoryPanel({session:s,stop}:{session:TeachingSession;stop:()=>void}){
 const [filter,setFilter]=useState('');
 const [stars,setStars]=useState(false);
 const shown=s.history.filter(h=>(!stars||h.favorite)&&(h.question+h.answer).toLowerCase().includes(filter.trim().toLowerCase()));
 return <details className="study-history" id="study-history">
  <summary>提问历史 · {s.history.length}</summary>
  <div className="review-tools">
   <input type="search" aria-label="搜索提问历史" placeholder="搜索问题或回答" value={filter} onChange={e=>setFilter(e.target.value)}/>
   <button aria-pressed={stars} onClick={()=>setStars(!stars)}>只看收藏</button>
   <button onClick={()=>{if(confirm('清空全部历史和收藏？')){stop();s.reset();}}}>清空历史</button>
  </div>
  <p className="history-note">本浏览器保留最近 100 次问答，含收藏。选择问题可重播讲解。</p>
  <div className="review-list">{shown.map(h=>{
   const active=s.answer.message_id===h.message_id;
   return <div className="review-row" key={h.message_id}>
    <button className="recall" aria-pressed={active} onClick={()=>{stop();s.restore(h);document.querySelector('.classroom-grid')?.scrollIntoView({block:'start'});}}>
     <small>{audiences.find(a=>a.id===h.audience)?.name}</small>{h.question}
    </button>
    <button aria-label={h.favorite?'取消收藏':'收藏'} aria-pressed={!!h.favorite} onClick={()=>s.favorite(h.message_id)}><Star size={17} fill={h.favorite?'currentColor':'none'}/></button>
    <button aria-label="删除记录" onClick={()=>{if(active)stop();s.remove(h.message_id);}}><Trash2 size={17}/></button>
   </div>;
  })}{!shown.length&&<p>没有符合条件的记录。</p>}</div>
 </details>;
}

import {BookOpen,ChevronRight,ExternalLink} from 'lucide-react';
import type {Source} from '../../shared/api';
export default function SourceList({sources,started}:{sources:Source[];started:boolean}) {
 return <div id="sources" className="sources"><div className="source-title"><BookOpen size={15}/><span>答案来源{sources.length>0?` · ${sources.length} 条`:''}</span></div>
 {sources.length?sources.map(source=><details key={source.entry_id} data-entry-id={source.entry_id}>
  <summary>{source.title}<ChevronRight size={14}/></summary>
  <div className="source-detail">
   {source.source_title&&<p><strong>原始资料</strong> {source.source_title}</p>}
   <p><strong>条目编号</strong> {source.entry_id}</p>
   {source.locator&&<p><strong>位置</strong> {source.locator}</p>}
   {source.author&&<p><strong>提供者</strong> {source.author}</p>}
   {source.source_status==='approved'&&<p><strong>审核</strong> 项目已审核{source.reviewed_at?`（${source.reviewed_at}）`:''}</p>}
   {source.excerpt&&<blockquote>{source.excerpt}</blockquote>}
   {source.url&&/^https?:\/\//i.test(source.url)&&<a href={source.url} target="_blank" rel="noreferrer">查看原始来源 <ExternalLink size={11}/></a>}
  </div>
 </details>):<p>{started?'当前没有命中可引用的已审核条目。':'提问后，在这里查看命中条目与原始资料。'}</p>}
 {sources.some(source=>source.source_type==='project_technical_document')&&<small>以上包含项目技术资料，描述项目模型与研究边界，不等同于真人技法标准。</small>}
 </div>;
}

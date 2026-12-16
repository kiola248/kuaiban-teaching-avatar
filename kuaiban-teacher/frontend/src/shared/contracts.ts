export type Audience = 'child' | 'general' | 'professional';
export type Action = {id:string; title:string; description:string; url:string; poster:string};
export type Source = {entry_id:string; title:string; locator:string; source_title?:string; source_type?:string; author?:string; source_status?:string; reviewed_at?:string; excerpt?:string; url?:string};
export type Answer = {favorite?:boolean; contextQuestion?:string;answer:string; sources:Source[]; action_ids:string[]; audience:Audience; question:string; provider:string; message_id:string; conversation_id:string; mode?:string; boundary?:boolean; notice?:string; inherited?:boolean};
export type Health = {ok:boolean; knowledge:string; offline?:boolean; avatar_reply?:boolean; speech:'browser'|'voxcpm2'; knowledge_status?:{approved?:number; model_available?:boolean}};

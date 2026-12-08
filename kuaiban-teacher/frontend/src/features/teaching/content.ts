import type {Answer,Audience} from '../../shared/contracts';
export const audiences:Array<{id:Audience;name:string;hint:string}>=[
 {id:'child',name:'儿童',hint:'短句与比喻'},
 {id:'general',name:'大众',hint:'原理与观察'},
 {id:'professional',name:'专业',hint:'细节与边界'},
];
export const questions=['小板由哪些部分组成？','大板和小板有什么区别？','小板怎样形成两次碰撞？','固定握持模型有哪些限制？','数字化有什么传播价值？'];
export const welcome:Answer={answer:'选择一个问题，认识快板的结构与发声原理。每条讲解都可以展开资料来源，也可以配合动作示范反复观察。',sources:[],action_ids:[],audience:'general',question:'从一副竹板，走进快板的门道。',provider:'knowledge',message_id:'welcome',conversation_id:''};

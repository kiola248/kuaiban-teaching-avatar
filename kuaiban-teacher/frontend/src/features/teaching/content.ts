import type {Answer,Audience} from '../../shared/contracts';
export const audiences:Array<{id:Audience;name:string;hint:string}>=[
 {id:'child',name:'儿童',hint:'短句与比喻'},
 {id:'general',name:'大众',hint:'原理与观察'},
 {id:'professional',name:'专业',hint:'细节与边界'},
];
export const questions=['小板有几片？','什么是心板？','王派的五种点子有哪些？','快板的前身是什么？','李润杰的代表作有哪些？'];
export const welcome:Answer={answer:'选择一个问题，认识快板的结构与发声原理。每条讲解都可以展开资料来源，也可以配合动作示范反复观察。',sources:[],action_ids:[],audience:'general',question:'从一副竹板，走进快板的门道。',provider:'knowledge',message_id:'welcome',conversation_id:''};

export type {Action,Answer,Audience,Source,Health} from './contracts';
export type RequestOptions = {signal?:AbortSignal; timeoutMs?:number};
export async function api<T>(path:string, body?:unknown, options:RequestOptions={}):Promise<T> {
  const controller = new AbortController();
  const abort = () => controller.abort();
  options.signal?.addEventListener('abort',abort,{once:true});
  if(options.signal?.aborted) controller.abort();
  const timer = window.setTimeout(abort,options.timeoutMs??100000);
  try {
    const response = await fetch(path,{method:body === undefined ? 'GET':'POST',headers:body === undefined ? {}:{'Content-Type':'application/json'},body:body === undefined ? undefined:JSON.stringify(body),signal:controller.signal});
    const data = await response.json().catch(()=>null);
    if(!response.ok) throw new Error(data?.error || `请求失败（${response.status}），请稍后重试。`);
    if(!data) throw new Error('服务返回格式异常，请重试。');
    return data as T;
  } catch(error) {
    if(controller.signal.aborted) {
      if(options.signal?.aborted) throw new DOMException('已停止等待','AbortError');
      throw new Error('等待超时，请重试。');
    }
    if(error instanceof TypeError) throw new Error('无法连接课堂服务，请检查连接后重试。');
    throw error;
  } finally {clearTimeout(timer);options.signal?.removeEventListener('abort',abort);}
}

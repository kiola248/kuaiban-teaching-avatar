import {test,expect} from '@playwright/test';
import fs from 'node:fs';
const question='小板由哪些部分组成？';
async function ready(page:any){await page.goto('/');await expect(page.getByText('项目知识库已接入')).toBeAttached();await expect(page.getByRole('button',{name:'发送问题'})).toBeDisabled();}
async function ask(page:any,text:string){
 await page.getByLabel('你想了解什么？').fill(text);
 const response=page.waitForResponse((r:any)=>r.url().endsWith('/api/teaching/ask')&&r.request().method()==='POST');
 await page.getByRole('button',{name:'发送问题'}).click();
 const result=await (await response).json();
 await expect(page.locator('.answer-area h3')).toHaveText(text);
 await expect(page.locator('.answer-area>p').first()).toHaveText(result.answer);
 return result;
}
test('真实提问、三受众切换、来源原文完整展示',async({page})=>{
 const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));await ready(page);
 const first=await ask(page,question);expect(first.provider).toBe('knowledge');expect(first.sources[0].entry_id).toBe('kb_xiaoban_structure_001');
 const replies=[first.answer];
 for(const [label,id] of [['儿童','child'],['专业','professional'],['大众','general']]){
  const response=page.waitForResponse(r=>r.url().endsWith('/api/teaching/ask')&&r.request().method()==='POST');
  await page.getByRole('group',{name:'选择讲解方式'}).getByRole('button',{name:new RegExp(label)}).click();
  const result=await(await response).json();expect(result.audience).toBe(id);
  await expect(page.locator('.answer-area>p').first()).toHaveText(result.answer);replies.push(result.answer);
  await expect(page.getByRole('group',{name:'选择讲解方式'}).getByRole('button',{name:new RegExp(label)})).toHaveAttribute('aria-pressed','true');
 }
 expect(new Set(replies).size).toBe(3);
 const details=page.locator('[data-entry-id="kb_xiaoban_structure_001"]');await details.locator('summary').click();
 await expect(details).toContainText(first.sources[0].source_title);await expect(details).toContainText(first.sources[0].excerpt);await expect(details).toContainText('项目已审核');
 await expect(page.getByRole('button',{name:'听讲解'})).toBeEnabled();expect(errors).toEqual([]);
 fs.mkdirSync('../runtime/verification',{recursive:true});await page.screenshot({path:'../runtime/verification/knowledge-desktop.png',fullPage:true});
});
test('无依据问题不显示伪造来源',async({page})=>{
 await ready(page);const result=await ask(page,'王派快板的师承年代和非遗等级是什么？');
 expect(result.boundary).toBe(true);expect(result.sources).toEqual([]);
 await expect(page.locator('.sources')).toContainText('没有命中');await expect(page.locator('.sources details')).toHaveCount(0);
});
test('五个预设问题使用真实知识条目',async({page})=>{
 await ready(page);const buttons=page.locator('.question-chips button');
 for(let i=0;i<await buttons.count();i++){
  const text=await buttons.nth(i).innerText();const response=page.waitForResponse(r=>r.url().endsWith('/api/teaching/ask')&&r.request().method()==='POST');
  await buttons.nth(i).click();const result=await(await response).json();expect(result.sources.length,text).toBeGreaterThan(0);
  expect(result.sources.every((s:any)=>s.source_status==='approved')).toBe(true);await expect(page.locator('.answer-area h3')).toHaveText(result.question);
 }
});
test('手机布局、键盘发送与失败后恢复',async({page})=>{
 await page.setViewportSize({width:390,height:844});await ready(page);
 await page.getByLabel('你想了解什么？').fill(question);const response=page.waitForResponse(r=>r.url().endsWith('/api/teaching/ask'));
 await page.getByLabel('你想了解什么？').press('Enter');const result=await(await response).json();await expect(page.locator('.answer-area>p').first()).toHaveText(result.answer);
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBe(true);
 await page.route('**/api/teaching/ask',route=>route.fulfill({status:502,contentType:'application/json',body:JSON.stringify({error:'知识库暂时不可用，请稍后重试。'})}));
 await page.getByLabel('你想了解什么？').fill('小板结构');await page.getByRole('button',{name:'发送问题'}).click();await expect(page.getByRole('alert')).toContainText('知识库暂时不可用');
 await expect(page.locator('.answer-area>p').first()).toHaveText(result.answer);
 await page.unroute('**/api/teaching/ask');await ask(page,question);await expect(page.getByRole('alert')).toHaveCount(0);
 await page.locator('.sources details').first().locator('summary').click();await page.screenshot({path:'../runtime/verification/knowledge-mobile.png',fullPage:true});
});

test('取消等待后迟到的回答不会覆盖新问题',async({page})=>{
 await ready(page);await ask(page,question);
 let release!:()=>void;let entered!:()=>void;let finished!:()=>void;
 const gate=new Promise<void>(resolve=>release=resolve);const arrived=new Promise<void>(resolve=>entered=resolve);const done=new Promise<void>(resolve=>finished=resolve);
 await page.route('**/api/teaching/ask',async route=>{
  if(route.request().postDataJSON().question!=='大板和小板有什么区别？'){await route.continue();return;}
  const result=await route.fetch();entered();await gate;
  try{await route.fulfill({response:result});}catch{}finally{finished();}
 });
 await page.getByLabel('你想了解什么？').fill('大板和小板有什么区别？');await page.getByRole('button',{name:'发送问题'}).click();await arrived;
 try{
  await page.getByRole('button',{name:'停止等待'}).click();await expect(page.locator('.answer-area h3')).toHaveText(question);
  await ask(page,'固定握持模型有哪些限制？');
 }finally{release();}
 await done;await expect(page.locator('.answer-area h3')).toHaveText('固定握持模型有哪些限制？');
 await expect(page.getByRole('alert')).toHaveCount(0);
});
test('追问、本次回看与清空记录',async({page})=>{
 await ready(page);const first=await ask(page,question);const second=await ask(page,'刚才那个再讲一遍');
 expect(second.inherited).toBe(true);expect(second.boundary).toBe(false);
 await page.locator('.history-item').filter({hasText:question}).click();await expect(page.locator('.answer-area>p').first()).toHaveText(first.answer);
 await page.getByRole('button',{name:'清空本次记录'}).click();await expect(page.locator('.history-item')).toHaveCount(0);
 await expect(page.locator('.answer-area h3')).toHaveText('从一副竹板，走进快板的门道。');
});
test('知识库暂不可用时动作独立加载并支持重新连接',async({page})=>{
 await page.route('**/api/health',route=>route.fulfill({status:503,contentType:'application/json',body:JSON.stringify({error:'知识库未就绪'})}));
 await page.goto('/');await expect(page.getByRole('alert')).toContainText('问答服务暂不可用');
 await expect(page.getByRole('button',{name:'播放示范',exact:true})).toBeEnabled();
 await page.getByLabel('你想了解什么？').fill(question);await expect(page.getByRole('button',{name:'发送问题'})).toBeDisabled();
 await page.unroute('**/api/health');await page.getByRole('button',{name:'重新连接',exact:true}).click();
 await expect(page.getByText('项目知识库已接入')).toBeVisible();await expect(page.getByRole('button',{name:'发送问题'})).toBeEnabled();
});

test('动作可以实际播放、暂停、变速和切换',async({page})=>{
 await ready(page);const video=page.locator('.video-stage video');
 await page.getByRole('button',{name:'播放示范',exact:true}).click();
 await expect.poll(()=>video.evaluate((element:HTMLVideoElement)=>element.currentTime),{timeout:15000}).toBeGreaterThan(0);
 await page.getByLabel('播放速度').selectOption('0.5');await expect.poll(()=>video.evaluate((element:HTMLVideoElement)=>element.playbackRate)).toBe(.5);
 await page.getByRole('button',{name:'暂停示范',exact:true}).click();await expect.poll(()=>video.evaluate((element:HTMLVideoElement)=>element.paused)).toBe(true);
 await page.locator('.action-tab').filter({hasText:'关键动作慢放'}).click();await expect(video).toHaveAttribute('src','/media/slow.mp4');
 await expect(page.locator('.action-tab').filter({hasText:'关键动作慢放'})).toHaveAttribute('aria-pressed','true');
});

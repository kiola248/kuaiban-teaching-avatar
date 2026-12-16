import {test,expect} from '@playwright/test';

test('node4 classroom plays both parts of a knowledge answer',async({page})=>{
 test.skip(process.env.AVATAR_LIVE!=='1','Requires the node4 classroom on port 8788');
 test.setTimeout(1650000);
 const clips:string[]=[];
 const replies:{video_url:string;cached?:boolean}[]=[];
 await page.exposeFunction('finishedClip',(path:string)=>clips.push(path));
 await page.addInitScript(()=>{
   document.addEventListener('ended',e=>{
     const media=e.target;
     if(media instanceof HTMLVideoElement && media.closest('.avatar-answer')){
       (window as any).finishedClip(new URL(media.currentSrc).pathname);
     }
   },true);
 });
 page.on('response',async r=>{
   if(r.url().endsWith('/api/avatar/reply') && r.ok()) replies.push(await r.json());
 });
 await page.goto('http://127.0.0.1:8788');
 await expect(page.locator('.dot:not(.offline)').first()).toBeVisible();
 await page.fill('#question','小板由哪些部分组成？');
 await page.press('#question','Enter');
 await expect(page.locator('.avatar-answer [role=status]')).toHaveText('数字人回答播放完毕。',{timeout:1640000});
 await expect.poll(()=>clips.length).toBe(2);
 expect(new Set(clips).size).toBe(2);
 expect(clips).toEqual(replies.map(r=>r.video_url));
 console.log('Cached clips:',replies.filter(r=>r.cached).length);
});

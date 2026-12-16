"""Run python -m tools.offline_batch. Reuse exact answers and resume incomplete jobs."""
from tools.avatar_classroom import root, ffmpeg
from tools.ty1_voice_relay import synthesize_ty1
from backend.adapters.knowledge import local_modules
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json, sys, subprocess, time, uuid, wave, shutil, tempfile, threading, msvcrt

base=root/'runtime/avatar-replies'
manifest=root/'runtime/classroom.json'
probe=Path(ffmpeg).with_name('ffprobe.exe')
lock=threading.Lock()
rows={}
def save():
    with lock:
        tmp=manifest.with_suffix('.tmp')
        tmp.write_text(json.dumps(list(rows.values()),ensure_ascii=False,indent=2),encoding='utf8')
        for retry in range(10):
            try:
                tmp.replace(manifest)
                break
            except PermissionError:
                if retry==9: raise
                time.sleep(0.5)

def valid(f):
    try:
        with wave.open(str(f)) as w:
            n=w.getnframes()
            return w.getparams()[:3]==(1,2,48000) and n>4800 and len(w.readframes(n))==2*n
    except (OSError,EOFError,wave.Error):
        return False

def check(f):
    if not f.is_file(): return False
    p=subprocess.run([probe,'-v','error','-show_entries','stream=codec_name,duration','-of','json',f],capture_output=True)
    if p.returncode: return False
    streams={x['codec_name']:float(x.get('duration',0)) for x in json.loads(p.stdout)['streams']}
    return min(streams.get('h264',0),streams.get('aac',0))>0 and abs(streams['h264']-streams['aac'])<0.5

def plan():
    c,_=local_modules()
    assets={}
    for f in base.glob('*/answer.txt'):
        if valid(f.parent/'audio.wav') and check(f.parent/'reply.mp4'):
            assets[f.read_text(encoding='utf8').strip()]=f.parent.name
    for mode in ('general','child','professional'):
        for x in c.load_knowledge():
            if x['source_status']!='approved': continue
            text=c.strip_followup(c.fallback_answer([{'item':x}],mode)).replace(c.DEMO_NOTE,'').strip()
            prefix={'kb_xiaoban_structure_001':'小板一共五片。','kb_daban_structure_001':'大板一共两片。'}.get(x['id'])
            for pre in (['',prefix] if prefix else ['']):
                answer=pre+text
                uid=assets.get(answer,str(uuid.uuid5(uuid.NAMESPACE_URL,'kuaiban-v1:'+answer)))
                d=base/uid
                d.mkdir(exist_ok=True)
                (d/'answer.txt').write_text(answer,encoding='utf8')
                row=rows.setdefault(answer,dict(text=answer,uid=uid,entries=[],audio=valid(d/'audio.wav'),video=answer in assets))
                row['entries'].append([x['id'],mode,bool(pre)])
    save()
    print('plan',len(rows),'ready',sum(r['video'] for r in rows.values()),flush=True)

def attempt(fn,row):
    for i in range(5):
        try:
            fn(row)
            save()
            return True
        except Exception as e:
            print(fn.__name__,row['uid'],type(e).__name__,str(e)[:120],flush=True)
            if i<4: time.sleep(15*2**i)
    return False

def voice(r):
    d=base/r['uid']
    tmp=d/'new.wav'
    tmp.write_bytes(synthesize_ty1(r['text']))
    if not valid(tmp): raise ValueError('Invalid PCM')
    tmp.replace(d/'audio.wav')
    r['audio']=True

def video(r):
    d=base/r['uid']
    with tempfile.TemporaryDirectory() as td:
        job=Path(td)/str(uuid.uuid4())
        job.mkdir()
        for name in ('answer.txt','audio.wav'): shutil.copyfile(d/name,job/name)
        with (d/'batch.log').open('wb') as out:
            subprocess.run([sys.executable,'tools/ty1_render.py',job],stdout=out,stderr=subprocess.STDOUT,check=True,timeout=760)
        if not check(job/'reply.mp4'): raise ValueError('Check video streams')
        (job/'reply.mp4').replace(d/'reply.mp4')
    r['video']=True

def produce():
    failures=0
    for row in rows.values():
        if not row['audio']:
            failures=0 if attempt(voice,row) else failures+1
            if failures>=2: break

if __name__=='__main__':
    with (root/'runtime/classroom.lock').open('a+b') as guard:
        msvcrt.locking(guard.fileno(),msvcrt.LK_NBLCK,1)
        plan()
        if '--plan' not in sys.argv:
            with ThreadPoolExecutor(1) as pool:
                task=pool.submit(produce)
                failures=0
                for r in rows.values():
                    while not r['audio'] and not task.done(): time.sleep(2)
                    if r['audio'] and not r['video']:
                        failures=0 if attempt(video,r) else failures+1
                        if failures>=2: break
                task.result()
            save()
            print('finished',sum(r['video'] for r in rows.values()),flush=True)
            sys.exit(int(not all(r['video'] for r in rows.values())))

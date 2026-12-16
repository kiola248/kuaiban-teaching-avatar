from pathlib import Path
import os,sys,json,shutil,wave,math,subprocess,hashlib
import numpy as np,torch
from scipy.signal import resample_poly,savgol_filter
from scipy.ndimage import gaussian_filter1d
r=Path('/mnt/ty1/reconstruction_20261115');o=Path(os.environ['AVATAR_WORK_DIR']);repo=r/'speech_lipsync_sample_20261117/third_party/ARTalk';ref=r/'face_control_refinement_20261117_v2';body=r/'dual_drive_demo/full_sequence/strike_contact_refinement_v5'
for d in ['inputs','checks','logs']:(o/d).mkdir(exist_ok=True)
checkpoint=repo/'assets/ARTalk_wav2vec.pt';assert checkpoint.stat().st_size==1959150898
h=hashlib.sha256()
with checkpoint.open('rb') as f:
 for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
assert h.hexdigest()=='d89615a32e2a6b4e35cf5494c1e400b2acedc43812f63423b9f5d705046d67c2'
exec((r/'scripts/speech_model_import.py').read_text())
o=Path(os.environ['AVATAR_WORK_DIR'])
mods.Wav2Vec2Config.from_pretrained=classmethod(lambda cls,*a,**k:cls.from_json_file(str(r/'scripts/speech_wav2vec_config.json')))
config=json.loads((repo/'assets/config.json').read_text());config['AR_CONFIG']['AUDIO_ENCODER']='wav2vec'
torch.manual_seed(20261117);torch.set_float32_matmul_precision('high')
model=BitwiseARModel(config).eval();weights=torch.load(checkpoint,map_location='cpu',weights_only=True);model.load_state_dict(weights,strict=True);del weights;model=model.cuda()
with wave.open(str(o/'inputs/clone_voxcpm.wav'),'rb') as f:
 sr=f.getframerate();channels=f.getnchannels();samples=f.getnframes();assert f.getsampwidth()==2;x=np.frombuffer(f.readframes(samples),dtype='<i2').reshape(-1,channels).mean(1).astype(np.float32)/32768
assert sr==48000
x16=resample_poly(x,1,3).astype(np.float32);duration=len(x)/sr;n=int(math.ceil(len(x)*25/sr-1e-9))
if n < 3: raise ValueError('Audio is too short for the face driver')
print('INFER_AUDIO',duration,n,flush=True)
with torch.inference_mode():pred=model.inference({'audio':torch.from_numpy(x16)[None].cuda(),'style_motion':None},with_gtmotion=False)[0].cpu().numpy()
assert pred.shape[1]==106 and n<=len(pred)<=n+1 and np.isfinite(pred).all();np.savez(o/'inputs/artalk_raw.npz',motions=pred);pred=pred[:n]
raw=savgol_filter(pred,3,1,axis=0).astype(np.float32);raw[:,100:103]=0;raw[:,104:106]=0
rms=np.array([np.sqrt(np.mean(x[max(0,int((i/25-.02)*sr)):min(len(x),max(1,int((i/25+.02)*sr)))]**2)+1e-12) for i in range(n)])
threshold=max(.002,float(np.max(rms))*.035);activity=np.clip((rms-threshold)/(threshold*2),0,1);activity=gaussian_filter1d(activity,.5);activity[rms<threshold*.5]=0
jaw=np.minimum(.22,np.clip(raw[:,103],0,.25)*(1+.28*np.exp(-.5*((np.clip(raw[:,103],0,.25)-.08)/.04)**2)))*activity
expr=np.clip(raw[:,:100],-5,5)*.95*activity[:,None]
# Low-jaw closures use the visually verified neutral-lip anchor instead of an arbitrary closure basis.
closure=(jaw>=.008).astype(np.float32);expr*=closure[:,None]
np.savez(o/'inputs/face_motion.npz',time_seconds=np.arange(n,dtype=np.float64)/25,expr=expr,jaw_pose=np.stack([jaw,np.zeros(n),np.zeros(n)],1).astype(np.float32),rotation=np.zeros((n,3),np.float32),eyes_pose=np.zeros((n,6),np.float32))
if '--frames-only' in sys.argv[1:]:
    print('FACE_FRAMES_READY', n, flush=True)
    sys.exit(0)
source_ids=np.floor(np.arange(n)/25*10+1e-7).astype(int).tolist();srcfiles=sorted((body/'motion_json').glob('*.json'));dst=o/'inputs/body_motion';dst.mkdir(exist_ok=True)
if source_ids[-1] >= len(srcfiles): raise ValueError('Audio exceeds the available V5 action track')
for i,sid in enumerate(source_ids):shutil.copy2(srcfiles[sid],dst/('%05d.json'%i));assert (dst/('%05d.json'%i)).read_bytes()==srcfiles[sid].read_bytes()
timing={'fps':25,'frames':n,'duration_seconds':duration,'audio_samples':len(x),'audio_rate':sr,'source_body_fps':10,'source_body_indices':source_ids,'body_sampling':'Hold source poses; use exact V5 cached hand corrections and prop transforms at corresponding source timestamp.'}
(o/'inputs/timing.json').write_text(json.dumps(timing,indent=2))
(o/'checks/audio_controls.json').write_text(json.dumps({'time_seconds':(np.arange(n)/25).tolist(),'rms':rms.tolist(),'activity':activity.tolist(),'jaw_rad':jaw.tolist(),'raw_jaw_range':pred[:,103].min().item() if False else [float(pred[:,103].min()),float(pred[:,103].max())],'expression_gain':.95,'closure_anchor':'Fade expressions for jaw below 0.04 rad; silence returns neutral.','silence_threshold':threshold},indent=2))
del model;torch.cuda.empty_cache()
# Run the existing head adapter in its own process to keep model imports separate.
env=os.environ.copy();env['PYTHONPATH']=str(r/'code');env['LAHM_ROOT']=str(r/'runtime')
cmd=[sys.executable,'-u','-m','dual_gs.dump_head_seq','--head',str(r/'method2/head.pt'),'--body',str(r/'method2/body.pt'),'--artalk',str(o/'inputs/face_motion.npz'),'--out',str(o/'inputs/native_head_seq.pt'),'--max-frames',str(n),'--batch-size','1']
with (o/'logs/head.log').open('w') as log:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True,env=env)
neutral=torch.load(r/'face_control_test_20261117/neutral/head_seq.pt',map_location='cpu');neutral['xyz']=neutral['xyz'][:1].repeat(n,1,1);neutral['frames']=n;torch.save(neutral,o/'inputs/neutral_head_seq.pt')
head=torch.load(o/'inputs/native_head_seq.pt',map_location='cpu');gate=np.load(ref/'inputs/mouth_support.npz')['kept_gate'].astype(np.float32);assert len(gate)==head['xyz'].shape[1]
head['xyz']=neutral['xyz']+(head['xyz']-neutral['xyz'])*torch.from_numpy(gate)[None,:,None];torch.save(head,o/'inputs/head_seq.pt')
assert torch.isfinite(head['xyz']).all() and float((head['xyz']-neutral['xyz']).norm(dim=2).max())>0
for mode in ['full','close_driven']:
 print('RENDER_START',mode,flush=True)
 with (o/'logs'/(mode+'.log')).open('w') as log:subprocess.run([sys.executable,'-u',str(Path(__file__).with_name('render_reply_video.py')),mode],stdout=log,stderr=subprocess.STDOUT,check=True,env=env)
shutil.copy2(o/'full/final.mp4',o/'reply.mp4')
print('SPEECH_SAMPLE_RENDERED',flush=True)
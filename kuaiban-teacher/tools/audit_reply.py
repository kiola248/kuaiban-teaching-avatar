from pathlib import Path
import sys,json,wave,math,codecs,os
import numpy as np,cv2,torch
from scipy.signal import resample_poly,savgol_filter
from scipy.ndimage import median_filter
r=Path('/mnt/ty1/reconstruction_20261115');old=Path(sys.argv[3]);o=old;toolsroot=r/'speech_lipsync_refinement_20261117';sys.path[:0]=[str(toolsroot/'deps'),str(toolsroot/'third_party')]
from python_speech_features import mfcc
from SyncNetModel import S
name=sys.argv[1] if len(sys.argv)>1 else 'before';video=Path(sys.argv[2]) if len(sys.argv)>2 else old/'close_driven/final.mp4'
def read(path):
 c=cv2.VideoCapture(str(path));a=[]
 while True:
  ok,x=c.read()
  if not ok:break
  a.append(x)
 c.release();assert len(a)>=25;return np.stack(a)
frames=read(video);neutral=None;n=len(frames)
with wave.open(str(old/'inputs/clone_voxcpm.wav'),'rb') as f:sr=f.getframerate();x=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').astype(np.float32)/32768
x16=resample_poly(x,1,3).astype(np.float32)
# Measure actual rendered lips. Neutral and candidate are measured independently; the crop reference is fixed across candidates.
mesh_error=None;landmarks=None
try:
 import mediapipe as mp
 mesh=mp.solutions.face_mesh.FaceMesh(static_image_mode=True,max_num_faces=1,refine_landmarks=True,min_detection_confidence=.35)
 def detect(arr):
  pts=[]
  for frame in arr:
   ret=mesh.process(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB))
   pts.append(np.array([[p.x*frame.shape[1],p.y*frame.shape[0]] for p in ret.multi_face_landmarks[0].landmark]) if ret.multi_face_landmarks else None)
  assert all(p is not None for p in pts),'Face mesh missing on some frames'
  return np.stack(pts)
 landmarks=detect(frames);mesh.close();np.savez(o/'checks'/('landmarks_'+name+'.npz'),face=landmarks)
except Exception as e:mesh_error=repr(e);print('MESH_UNAVAILABLE',mesh_error,flush=True)
if (o/'checks/crop_boxes.npy').exists():boxes=np.load(o/'checks/crop_boxes.npy')
else:
 if landmarks is not None:
  lo=landmarks[:,:468].min(1);hi=landmarks[:,:468].max(1);boxes=np.c_[lo,hi];boxes=median_filter(boxes,size=(9,1))
 else:boxes=np.tile([78.,95.,342.,407.],(n,1))
 np.save(o/'checks/crop_boxes.npy',boxes)
def crop(im,box,scale):
 x0,y0,x1,y1=box;cx=(x0+x1)/2;cy=(y0+y1)/2;half=max(x1-x0,y1-y0)*.5*scale;pad=int(half*2)+2
 frame=np.pad(im,((pad,pad),(pad,pad),(0,0)),constant_values=110);cx+=pad;cy+=pad
 return cv2.resize(frame[int(cy-half):int(cy+half*1.8),int(cx-half*1.4):int(cx+half*1.4)],(224,224))
sync=S().eval().cuda();state=torch.load(toolsroot/'models/syncnet_v2.model',map_location='cpu',weights_only=True);sync.load_state_dict(state,strict=True)
audiomfcc=mfcc((x16*32768).astype(np.int16),16000).T.astype(np.float32);audiot=torch.from_numpy(audiomfcc)[None,None]
L=min(n,int(len(x16)/640))-5
with torch.inference_mode():
 af=[]
 for i in range(0,L,20):af.append(sync.forward_aud(torch.cat([audiot[:,:,:,4*j:4*j+20] for j in range(i,min(L,i+20))]).cuda()).cpu())
 af=torch.cat(af)
 def score(arr,scale):
  images=np.stack([crop(im,box,scale) for im,box in zip(arr,boxes)]);im=torch.from_numpy(images.transpose(3,0,1,2).copy()).float()[None];vf=[]
  for i in range(0,L,20):vf.append(sync.forward_lip(torch.cat([im[:,:,j:j+5] for j in range(i,min(L,i+20))]).cuda()).cpu())
  vf=torch.cat(vf);lags=list(range(-10,11));baseidx=np.arange(10,L-10);dists=np.stack([torch.linalg.vector_norm(vf[baseidx+d]-af[baseidx],dim=1).numpy() for d in lags]);mean=dists.mean(1);idx=int(mean.argmin());half=len(baseidx)//2
  return {'lag_frames':lags[idx],'lag_seconds':lags[idx]/25,'lag_sign':'Positive means visible mouth is late relative to audio; advance mouth by this many frames to compensate.','confidence_median_minus_best':float(np.median(mean)-mean[idx]),'distance_at_zero':float(mean[10]),'best_distance':float(mean[idx]),'distance_curve':mean.tolist(),'lags_frames':lags,'thirds':[{'start_seconds':float(baseidx[g[0]]/25),'end_seconds':float(baseidx[g[-1]]/25),'lag_frames':lags[int(dists[:,g].mean(1).argmin())]} for g in np.array_split(np.arange(len(baseidx)),3)],'first_half_lag':lags[int(dists[:,:half].mean(1).argmin())],'second_half_lag':lags[int(dists[:,half:].mean(1).argmin())]}
 scores={'reference_crop':score(frames,1.),'alternate_crop':score(frames,.9)}
 if name=='before':scores['neutral_control']=score(neutral,1.)
metrics={}
if landmarks is not None:
 def calc(p):
  width=np.linalg.norm(p[:,61]-p[:,291],axis=1);gap=np.linalg.norm(p[:,13]-p[:,14],axis=1);outer=np.linalg.norm(p[:,0]-p[:,17],axis=1);eyes=np.linalg.norm((p[:,33]+p[:,133])/2-(p[:,362]+p[:,263])/2,axis=1)
  return {'width_px':width.tolist(),'inner_gap_px':gap.tolist(),'inner_gap_ratio':(gap/width).tolist(),'outer_height_width_ratio':(outer/width).tolist(),'mouth_width_eye_distance_ratio':(width/eyes).tolist()}
 metrics={'rendered':calc(landmarks)}
 for key in ['rendered']:
  vals=metrics[key]['inner_gap_ratio'];metrics[key]['summary']={'inner_gap_ratio_min':float(np.min(vals)),'inner_gap_ratio_max':float(np.max(vals)),'inner_gap_ratio_mean':float(np.mean(vals))}
 # Record every mouth ROI for visual audit, without inferring phoneme correctness from the landmarks alone.
 from PIL import Image,ImageDraw
 indices=np.linspace(0,len(frames)-1,6,dtype=int);panel=Image.new('RGB',(6*240,300),'white');d=ImageDraw.Draw(panel)
 for col,i in enumerate(indices):
  im=frames[i].copy();p=landmarks[i]
  for k in [61,291,13,14,0,17]:cv2.circle(im,tuple(np.rint(p[k]).astype(int)),2,(0,255,0),-1)
  box=(max(0,int(p[[61,291],0].min()-25)),max(0,int(p[[0,17],1].min()-35)),min(420,int(p[[61,291],0].max()+25)),min(504,int(p[[0,17],1].max()+35)))
  panel.paste(Image.fromarray(cv2.cvtColor(im,cv2.COLOR_BGR2RGB)).crop(box).resize((240,250)),(col*240,45));d.text((col*240+8,8),'%.2fs | gap %.3f'%(i/25,metrics['rendered']['inner_gap_ratio'][i]),fill='black')
 panel.save(o/'checks'/('mouth_audit_'+name+'.jpg'),quality=95)
report={'name':name,'video':str(video),'syncnet':scores,'landmarks_available':landmarks is not None,'landmark_error':mesh_error,'lip_metrics':metrics,'limitations':['Short synthetic clip; SyncNet offset/confidence are estimates, not phoneme-level acceptance.','ASR text and attention timestamps are unconfirmed.','Identical reference crops are reused across candidates; landmarks are measured from rendered images.']}
(o/'checks'/('audit_'+name+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print('AUDIT_DONE',name,json.dumps(scores),flush=True)

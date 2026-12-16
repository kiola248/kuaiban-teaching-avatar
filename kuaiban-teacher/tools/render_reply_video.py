import hashlib
from pathlib import Path
import sys,os,json,math,ast
import numpy as np,torch
r=Path('/mnt/ty1/reconstruction_20261115');o=Path(os.environ['AVATAR_WORK_DIR']);base=r/'dual_drive_demo/full_sequence/strike_contact_refinement_v5'
sys.path.insert(0,str(r/'code'))
from dual_gs import drive
from dual_gs.gaussian_ops import GaussianPack,concat_packs,from_obj,_rotmat_to_quat
from dual_gs.fuse import _into_model
settings=json.loads((base/'keyframes/boards.json').read_text());leaves=settings['leaves'];CURRENT_SPLAY=0.;CURRENT_GAP=.0055
parsed=ast.parse((r/'scripts/grip5_run.py').read_text());names={'half_width','bend','leaf_rotation','pivot_for','surface_points'}
exec(compile(ast.Module(body=[x for x in parsed.body if isinstance(x,ast.FunctionDef) and x.name in names],type_ignores=[]),'cached_prop_helpers','exec'))
records=json.loads((base/'keyframes/animated_transforms.json').read_text());timing=json.loads((o/'inputs/timing.json').read_text());source_ids=timing['source_body_indices'];N=len(source_ids)
original=drive.make_talking_merge_callback
class CachedMerger:
 def __init__(self,base):self.base=base;self.index=0;self.checked=[]
 def reset(self,start):self.index=start;self.base.reset(start)
 def __call__(self,models,query_xyz,meta):
  global CURRENT_SPLAY,CURRENT_GAP
  i=self.index;self.index+=1;sid=source_ids[i];rec=records[sid]
  body=models[0];pack=from_obj(body);data=np.load(base/'checks'/('hand_delta_%03d.npz'%sid));ids=torch.as_tensor(data['indices'],device=pack.xyz.device,dtype=torch.long);delta=torch.as_tensor(data['world_delta'],device=pack.xyz.device,dtype=pack.xyz.dtype)
  pack.xyz=pack.xyz.clone();pack.xyz[ids]+=delta;merged=self.base([_into_model(body,pack)],query_xyz,meta)
  xyzs=[];rgbs=[];rots=[];scales=[];device=pack.xyz.device;CURRENT_SPLAY=rec['short_splay_deg'];CURRENT_GAP=rec['board_pivot_gap_m']
  for leaf in range(2):
   part=torch.tensor(rec['leaf_transforms'][leaf],device=device,dtype=pack.xyz.dtype);local=surface_points(leaf,device);world=local@part[:3,:3].T+part[:3,3]
   grain=.018*torch.sin(local[:,0]*1800+leaf);color=torch.stack([.62+grain,.40+grain,.14+grain*.3],dim=1);edge=local[:,0].abs()>half_width(local[:,1],leaf)-.0018;color[edge]=torch.tensor([.82,.65,.30],device=device)
   xyzs.append(world);rgbs.append(color);rots.append(_rotmat_to_quat(part[:3,:3])[None].repeat(len(world),1));scales.append(torch.tensor([.00135,.0019,.0011],device=device)[None].repeat(len(world),1))
  p0=torch.tensor(rec['leaf_transforms'][0],device=device,dtype=pack.xyz.dtype);fm=p0[:3,:3]@leaf_rotation(rec['opening_deg'],0,device).T
  tt=torch.linspace(0,2*math.pi,55,device=device);rope=torch.stack([.012*torch.cos(tt),-.019+.006*torch.sin(tt),-.014+.006*torch.sin(tt)],dim=1)
  anchor=torch.tensor(rec['grip_anchor_world'],device=device);world=rope@fm.T+anchor
  xyzs.append(world);rgbs.append(torch.tensor([.65,.67,.22],device=device)[None].repeat(len(world),1));rots.append(torch.tensor([1.,0.,0.,0.],device=device)[None].repeat(len(world),1));scales.append(torch.full((len(world),3),.0012,device=device))
  xyz=torch.cat(xyzs);prop=GaussianPack(xyz=xyz,opacity=torch.full((len(xyz),1),.995,device=device),rotation=torch.cat(rots),scaling=torch.cat(scales),shs=torch.cat(rgbs)[:,None,:],use_rgb=True)
  result=[_into_model(gs,concat_packs(from_obj(gs),prop)) for gs in merged]
  self.checked.append({'render_frame':i,'time':i/25,'source_frame':sid,'source_time':sid/10,'hand_cached_delta_reused':True,'prop_cached_transforms_reused':True,'body_xyz_sha256':hashlib.sha256(pack.xyz.detach().cpu().contiguous().numpy().tobytes()).hexdigest(),'prop_xyz_sha256':hashlib.sha256(prop.xyz.detach().cpu().contiguous().numpy().tobytes()).hexdigest()})
  return result
def factory(head,offset_xyz=None,drop_mask=None):
 merger=CachedMerger(original(head,offset_xyz,drop_mask));global last_merger;last_merger=merger;return merger
drive.make_talking_merge_callback=factory
mode=sys.argv[1];dst=o/mode;dst.mkdir(exist_ok=True)
head=o/'inputs'/('neutral_head_seq.pt' if mode.endswith('neutral') else 'head_seq.pt')
if mode.startswith('close'):
 src=Path(drive.__file__).read_text();token='    _k[:, :, 1, 2] = render_height / 2.'
 add='\n    _k[:, :, 0, 0] = 1800.*1008/1024*3\n    _k[:, :, 1, 1] = 1800.*1008/1024*3\n    _k[:, :, 0, 2] = 192.\n    _k[:, :, 1, 2] = 1122.'
 src=src.replace(token,token+add)
 src=src.replace('            encoder.stdin.write(frames.tobytes())','            assert frames.shape[1:3] == (2244,384),frames.shape\n            frames=np.pad(frames[:,:504,:384,:],((0,0),(0,0),(18,18),(0,0)),constant_values=255)\n            encoder.stdin.write(frames.tobytes())')
 # Re-exec keeps this module reference and then restores the cached prop wrapper.
 exec(compile(src,drive.__file__,'exec'),drive.__dict__);drive.make_talking_merge_callback=factory
w,h=(420,504) if mode.startswith('close') else (1008,1008)
drive.run(image=str(r/'inputs/images/reference.jpg'),artalk=str(o/'inputs/face_motion.npz'),audio=str(o/'inputs/clone_voxcpm.wav'),base_smplx=str(r/'method2/base_smplx.json'),cache=str(r/'method2/reconstruction_cache.pt'),head_seq=str(head),output=str(dst/'final.mp4'),body_motion_dir=str(o/'inputs/body_motion'),fps=25,max_frames=N,batch_size=1,render_width=w,render_height=h,body_fps=25,body_loop_mode='repeat')
assert len(last_merger.checked)==N
(dst/'preservation.json').write_text(json.dumps(last_merger.checked,indent=2));print('RENDER_DONE',mode,N,flush=True)
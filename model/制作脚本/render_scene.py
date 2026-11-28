import bpy, math, sys, argparse, json, shutil
from pathlib import Path
from mathutils import Vector, Matrix
import numpy as np
from PIL import Image,ImageFilter,ImageChops

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'work'
SCRATCH=ROOT/'work'
parser=argparse.ArgumentParser()
parser.add_argument('--mode',choices=['standard1','standard2','1.1_膈肌作用','1.2_鼻呼吸','1.3_口呼吸','2.1_SGB模式'],required=True)
parser.add_argument('--start',type=int,default=1);parser.add_argument('--end',type=int,default=72)
parser.add_argument('--preview',action='store_true');parser.add_argument('--output',default='')
parser.add_argument('--samples',type=int,default=0)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'SGB解剖模型_含上呼吸道.blend'))
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.device='CPU'
scene.cycles.samples=args.samples or (8 if args.preview else (32 if args.mode in ['standard1','standard2'] else 1))
scene.cycles.use_denoising=True;scene.render.resolution_x=1920;scene.render.resolution_y=1080
scene.render.resolution_percentage=50 if args.preview else 100
scene.render.use_persistent_data=False;scene.render.threads_mode='FIXED';scene.render.threads=2
scene.render.use_compositing=args.mode in ['standard1','standard2']
cam=scene.camera;DIR10=Vector((.866,-.5,0));RIGHT=Vector((.5,.866,0));UP=Vector((0,0,1))

def post_glow(path,destination=None):
    import time
    for _ in range(50):
        if Path(path).is_file() and Path(path).stat().st_size>0:break
        time.sleep(.1)
    im=Image.open(path).convert('RGB');a=np.asarray(im);r=a[:,:,0].astype(float);g=a[:,:,1].astype(float);b=a[:,:,2].astype(float)
    green=(g>120)&(g>r*1.08)&(g>b*1.05)&(np.maximum(np.maximum(r,g),b)>160)
    red=(r>220)&(r>g*2.0)&(r>b*2.0)
    mask=green|red;bright=np.zeros_like(a);bright[mask]=a[mask]
    halo=Image.fromarray(bright).filter(ImageFilter.GaussianBlur(14))
    ImageChops.screen(im,halo).save(destination or path)

OVER=Vector((0,-.10,1.33));AIR=Vector((0,-.115,1.48));CHEST=Vector((0,-.095,1.385))

def obj(name):return bpy.data.objects[name]
def mat(name):return bpy.data.materials[name]
def smooth(x):x=max(0,min(1,x));return x*x*(3-2*x)
def srgb(v):return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in v)

lung_objs=[o for o in bpy.data.objects if o.type=='MESH' and '肺' in o.name and o.name.startswith('FMA')]
diaphragm=next(o for o in bpy.data.objects if o.name.startswith('FMA13295'))
for o in lung_objs+[diaphragm]:
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
    bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY',center='BOUNDS');o.select_set(False)
base_loc={o.name:o.location.copy() for o in lung_objs+[diaphragm]}
red_d=obj('仅1.1_膈肌红边');red_d.parent=diaphragm;red_d.matrix_parent_inverse=diaphragm.matrix_world.inverted()

manifest=json.loads((ROOT/'animation_manifest.json').read_text('utf-8'))
class AirPath:
    def __init__(self,controls):
        pts=[Vector(p) for p in controls];self.pts=[]
        for i in range(len(pts)-1):
            p0=pts[max(0,i-1)];p1=pts[i];p2=pts[i+1];p3=pts[min(len(pts)-1,i+2)]
            for j in range(10):
                t=j/10;self.pts.append(.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t*t*t))
        self.pts.append(pts[-1]);self.s=[0]
        for a,b in zip(self.pts[:-1],self.pts[1:]):self.s.append(self.s[-1]+(b-a).length)
        self.length=self.s[-1]
    def at(self,s):
        s=s%self.length;i=int(np.searchsorted(self.s,s,side='right')-1);i=max(0,min(i,len(self.pts)-2))
        f=(s-self.s[i])/(self.s[i+1]-self.s[i])
        return self.pts[i].lerp(self.pts[i+1],f),(self.pts[i+1]-self.pts[i]).normalized()
paths={k:AirPath(v['control_points']) for k,v in manifest['paths'].items()}
arrow_sets={k:sorted([o for o in bpy.data.objects if o.name.startswith(k+'气流_')],key=lambda o:o.name) for k in paths}
diffuse={k:sorted([o for o in bpy.data.objects if o.name.startswith(k+'肺泡扩散_')],key=lambda o:o.name) for k in ['左','右']}
all_arrows=[o for objs in arrow_sets.values() for o in objs]+[o for objs in diffuse.values() for o in objs]

def place_arrow(o,p,tangent,direction=1,scale=1):
    t=tangent*direction;side=DIR10.cross(t).normalized();normal=t.cross(side).normalized()
    rot=Matrix((t,side,normal)).transposed().to_4x4();rot.translation=p+DIR10*.012
    o.matrix_world=rot;o.scale=(scale,scale,scale);o.hide_render=False;o.hide_viewport=False

def set_valves(sgb):
    for o in bpy.data.objects:
        if 'valve' not in o:continue
        closed=(o['valve']=='声门' and sgb) or (o['valve']=='UES' and not sgb)
        o.location.x=o['closed_center_x'] if closed else o['open_center_x']

def set_sgb_material(t,mode):
    f=smooth((t-2.0)/.5) if mode=='2.1_SGB模式' else 0
    bs=mat('M_SGB气流').node_tree.nodes.get('Principled BSDF')
    gbase=srgb((.02,.22,.07));rbase=srgb((.25,.02,.02));gem=srgb((.10,.75,.25));rem=srgb((.85,.08,.05))
    bs.inputs['Base Color'].default_value=(*tuple(gbase[i]*(1-f)+rbase[i]*f for i in range(3)),1)
    bs.inputs['Emission Color'].default_value=(*tuple(gem[i]*(1-f)+rem[i]*f for i in range(3)),1)
    bs.inputs['Emission Strength'].default_value=6

def animate_normal(key,t):
    phase=2*math.pi*t/3;direction=1 if math.sin(phase)>=0 else -1;travel=.075*math.sin(phase)
    active=['左支气管','右支气管']+(['鼻外左','鼻外右','鼻'] if key=='鼻' else ['口外','口'])
    for k in active:
        objs=arrow_sets[k];spacing=paths[k].length/len(objs)
        for i,o in enumerate(objs):
            p,tan=paths[k].at(i*spacing+travel);place_arrow(o,p,tan,direction,1.12 if k in ['鼻外左','鼻外右','口外'] else 1)
    for side,objs in diffuse.items():
        for i,o in enumerate(objs):
            u=(t*1.5+i/8)%1;center=Vector(o['diffuse_center']);d=Vector(o['diffuse_dir'])
            p=center+d*(.003+.035*u);place_arrow(o,p,d,direction,max(.12,1-u))

def animate_sgb(t):
    # 气流只在食管上段一进一出；静止期保留UES口箭头，便于推镜后读图。
    if t<.08:travel=0;direction=1
    elif t<.43:travel=.026*smooth((t-.08)/.35);direction=1
    elif t<.80:travel=.026*(1-smooth((t-.43)/.37));direction=-1
    else:travel=0;direction=1
    objs=arrow_sets['SGB'];spacing=paths['SGB'].length/len(objs)
    for i,o in enumerate(objs):
        p,tan=paths['SGB'].at(i*spacing+travel);place_arrow(o,p,tan,direction,1.15)

def set_camera(t,mode):
    if mode in ['1.2_鼻呼吸','1.3_口呼吸']:
        f=smooth((t-.5)/1.0);target=OVER.lerp(AIR,f);dist=1.5+(.6-1.5)*f
    elif mode=='2.1_SGB模式':
        f=smooth((t-1.0)/1.0);target=OVER.lerp(CHEST,f);dist=1.5+(.55-1.5)*f
    else:target=OVER;dist=1.5
    cam.location=target+DIR10*dist;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=50
    bpy.context.view_layer.update()
    return {'target':list(target),'distance':dist,'camera':list(cam.location)}

def set_state(t,mode):
    if t>=3:t=0
    for o in all_arrows:o.hide_render=True;o.hide_viewport=True
    sgb=mode in ['2.1_SGB模式','standard2'];set_valves(sgb)
    obj('仅1.1_膈肌红边').hide_render=mode!='1.1_膈肌作用';obj('仅1.1_膈肌红边').hide_viewport=mode!='1.1_膈肌作用'
    obj('仅2.1_闭合声门红边').hide_render=mode!='2.1_SGB模式';obj('仅2.1_闭合声门红边').hide_viewport=mode!='2.1_SGB模式'
    if sgb:
        if t<.08:b=0
        elif t<.43:b=smooth((t-.08)/.35)
        elif t<.80:b=1-smooth((t-.43)/.37)
        else:b=0
        diaphragm.location=base_loc[diaphragm.name].copy();diaphragm.location.z-=.032*b;diaphragm.scale=(1+.015*b,1+.025*b,1-.22*b)
        for o in lung_objs:o.location=base_loc[o.name];o.scale=(1,1,1)
        animate_sgb(t);set_sgb_material(t,mode)
    else:
        b=.5-.5*math.cos(2*math.pi*t/3)
        diaphragm.location=base_loc[diaphragm.name].copy();diaphragm.location.z-=.018*b;diaphragm.scale=(1+.01*b,1+.015*b,1-.12*b)
        for o in lung_objs:o.location=base_loc[o.name];o.scale=(1+.035*b,1+.04*b,1+.025*b)
        animate_normal('口' if mode=='1.3_口呼吸' else '鼻',t)
    return set_camera(t,mode)

if args.mode in ['standard1','standard2']:
    t=.60 if args.mode=='standard1' else .34;set_state(t,args.mode)
    name='第一组标准图_鼻呼吸总览.png' if args.mode=='standard1' else '第二组标准图_SGB总览.png'
    out=Path(args.output) if args.output else ROOT/name;out.parent.mkdir(parents=True,exist_ok=True)
    scene.render.filepath=str(out);bpy.ops.render.render(write_still=True);print('RENDERED',out)
else:
    frames=SCRATCH/'frames'/args.mode;frames.mkdir(parents=True,exist_ok=True);tracks=[]
    for frame in range(args.start,args.end+1):
        t=(frame-1)/24;track=set_state(t,args.mode);track['frame']=frame;tracks.append(track);scene.frame_set(frame)
        out=SCRATCH/'loop'/f'{args.mode}.png' if frame==73 else frames/f'{frame:04d}.png'
        out.parent.mkdir(parents=True,exist_ok=True)
        if frame!=73 and out.exists():
            try:
                with Image.open(out) as old:
                    if old.size==(1920,1080):
                        print('FRAME_SKIP',args.mode,frame,out,flush=True);continue
            except Exception:pass
        raw=SCRATCH/'raw'/args.mode/out.name;raw.parent.mkdir(parents=True,exist_ok=True)
        if raw.exists():raw.unlink()
        scene.render.filepath=str(raw)
        bpy.ops.render.render(write_still=True)
        import time
        for attempt in range(4):
            try:
                if not raw.is_file() or raw.stat().st_size==0:
                    bpy.data.images['Render Result'].save_render(str(raw),scene=scene)
                post_glow(raw,out)
                with Image.open(out) as check:
                    expected=(960,540) if args.preview else (1920,1080)
                    if check.size!=expected:raise ValueError('帧尺寸异常')
                break
            except Exception:
                if attempt==3:raise
                time.sleep(1)
        try:raw.unlink()
        except FileNotFoundError:pass
        if frame==73:shutil.copyfile(out,frames/'0001.png')
        print('FRAME_DONE',args.mode,frame,out,flush=True)
    track_file=WORK/'verifier'/'camera_tracks'/f'{args.mode}_{args.start:03d}_{args.end:03d}.json';track_file.parent.mkdir(parents=True,exist_ok=True)
    track_file.write_text(json.dumps(tracks,ensure_ascii=False),'utf-8')
print('DONE',args.mode)

import bpy, math, json, os, shutil
from pathlib import Path
from mathutils import Vector, Matrix
import numpy as np
from scipy.spatial import ConvexHull

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'SGB解剖模型_含上呼吸道.blend'
STL_SRC=ROOT/'源文件STL'
ROOT.mkdir(parents=True,exist_ok=True)
(ROOT/'制作脚本').mkdir(exist_ok=True)
if not (ROOT/'源文件STL').exists(): shutil.copytree(STL_SRC,ROOT/'源文件STL')
bpy.ops.wm.open_mainfile(filepath=str(BASE))
scene=bpy.context.scene
# 删除旧相机灯光，保留40件真实解剖网格。
for o in list(bpy.data.objects):
    if o.type in {'CAMERA','LIGHT'}: bpy.data.objects.remove(o,do_unlink=True)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)

def collection(name):
    c=bpy.data.collections.new(name);scene.collection.children.link(c);return c
ANAT=collection('01_BodyParts3D原始解剖件_40件')
AIRWAY=collection('02_上呼吸道_自建整管')
VALVES=collection('03_功能阀门_自建')
ARROWS=collection('04_气流箭头_几何')
HIGHLIGHT=collection('05_指定红色边缘')
RIG=collection('06_相机与灯光')

def move_to(o,c):
    for old in list(o.users_collection):old.objects.unlink(o)
    c.objects.link(o)

def srgb(v):
    if isinstance(v,str):
        h=v.lstrip('#');v=tuple(int(h[i:i+2],16)/255 for i in (0,2,4))
    return tuple(x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4 for x in v)

def material(name,color,alpha=1,rough=.4,sss=0,emission_color=None,emission=0):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes=True;m.diffuse_color=(*srgb(color),alpha)
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*srgb(color),1)
    bs.inputs['Alpha'].default_value=alpha
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['IOR'].default_value=1.38
    if 'Subsurface Weight' in bs.inputs:bs.inputs['Subsurface Weight'].default_value=sss
    if emission_color is not None:
        bs.inputs['Emission Color'].default_value=(*srgb(emission_color),1)
        bs.inputs['Emission Strength'].default_value=emission
    if alpha<1:
        try:m.surface_render_method='DITHERED'
        except:pass
    return m

M={
 'bone_cap':material('M_BONE_颅盖',(0.87,0.82,0.73),.15,.40,.06),
 'bone_face':material('M_BONE_面骨',(0.87,0.82,0.73),.50,.40,.06),
 'bone':material('M_BONE',(0.87,0.82,0.73),1,.40,.06),
 'cart':material('M_CART',(0.58,0.70,0.74),1,.50,.05),
 'trachea':material('FMA7394',(0.42,0.68,0.72),.35,.35,.05),
 'bronchi':material('FMA7409',(0.50,0.60,0.63),.90,.40,0),
 'esophagus':material('FMA7131',(0.80,0.50,0.38),.50,.35,.05),
 'stomach':material('FMA7148',(0.80,0.55,0.45),.60,.40,.06),
 'lung':material('M_LUNG',(0.45,0.30,0.37),.45,.35,.08),
 'diaphragm':material('FMA13295',(0.50,0.12,0.10),1,.55,.05),
 'mucosa':material('M_黏膜占位',(0.78,0.45,0.42),.45,.45,0),
 'valve':material('M_瓣膜',(0.68,0.30,0.28),.78,.42,0),
 'green':material('M_正常气流',(0.02,0.22,0.07),1,.25,0,(0.10,0.75,0.25),6),
 'sgb':material('M_SGB气流',(0.02,0.22,0.07),1,.25,0,(0.10,0.75,0.25),6),
 'red':material('M_声门红环',(0.04,.006,.006),1,.25,0,(1,.05,.05),4),
}
cap_tokens=['额骨','顶骨','枕骨','颞骨','蝶骨']
face_tokens=['上颌','颧骨','鼻骨','下颌','泪骨','腭骨','犁骨','下鼻甲']
lung_objs=[];diaphragm=None
for o in list(bpy.data.objects):
    if o.type!='MESH':continue
    move_to(o,ANAT)
    n=o.name
    for p in o.data.polygons:p.use_smooth=True
    o.data.materials.clear()
    if '肺' in n:o.data.materials.append(M['lung']);lung_objs.append(o)
    elif '支气管' in n:o.data.materials.append(M['bronchi'])
    elif '气管' in n:o.data.materials.append(M['trachea'])
    elif '食管' in n:o.data.materials.append(M['esophagus'])
    elif '胃' in n:o.data.materials.append(M['stomach'])
    elif '膈肌' in n:o.data.materials.append(M['diaphragm']);diaphragm=o
    elif '甲状软骨' in n:o.data.materials.append(M['cart'])
    elif any(t in n for t in cap_tokens):o.data.materials.append(M['bone_cap'])
    elif any(t in n for t in face_tokens):o.data.materials.append(M['bone_face'])
    else:o.data.materials.append(M['bone'])
    o['source']='BodyParts3D 3.0 / DBCLS';o['license']='CC BY-SA 2.1 Japan'

# 基础几何工具。
def catmull(points,steps=10):
    pts=[Vector(p) for p in points];out=[]
    for i in range(len(pts)-1):
        p0=pts[max(0,i-1)];p1=pts[i];p2=pts[i+1];p3=pts[min(len(pts)-1,i+2)]
        for j in range(steps):
            t=j/steps
            out.append(.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t*t*t))
    out.append(pts[-1]);return out

def tube(name,controls,radius,wall=.0011,mat=None):
    pts=catmull(controls);verts=[];faces=[];sides=16
    for i,p in enumerate(pts):
        tangent=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        e1=Vector((1,0,0));e1=(e1-tangent*e1.dot(tangent)).normalized();e2=tangent.cross(e1).normalized()
        for r in (radius,radius-wall):
            for j in range(sides):
                a=2*math.pi*j/sides;verts.append(tuple(p+r*(math.cos(a)*e1+math.sin(a)*e2)))
    stride=2*sides
    for i in range(len(pts)-1):
        a=i*stride;b=(i+1)*stride
        for j in range(sides):
            k=(j+1)%sides
            faces.extend([(a+j,a+k,b+k,b+j),(a+sides+k,a+sides+j,b+sides+j,b+sides+k)])
    for i,rev in ((0,True),(len(pts)-1,False)):
        a=i*stride
        for j in range(sides):
            k=(j+1)%sides;f=(a+j,a+sides+j,a+sides+k,a+k);faces.append(tuple(reversed(f)) if rev else f)
    me=bpy.data.meshes.new(name+'_封闭管壁');me.from_pydata(verts,[],faces);me.update()
    o=bpy.data.objects.new(name,me);AIRWAY.objects.link(o);me.materials.append(mat or M['mucosa'])
    for p in me.polygons:p.use_smooth=True
    o['construction']='自建封闭环壁与开放管腔；Catmull-Rom中心线'
    return o

def uv(name,loc,scale,mat,coll=AIRWAY):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,location=loc)
    o=bpy.context.object;o.name=name;o.scale=scale;move_to(o,coll);o.data.materials.append(mat)
    for p in o.data.polygons:p.use_smooth=True
    return o

def curve_line(name,points,bevel,mat,cyclic=False,coll=HIGHLIGHT):
    cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.resolution_u=2
    sp=cu.splines.new('POLY');sp.points.add(len(points)-1)
    for p,co in zip(sp.points,points):p.co=(*co,1)
    sp.use_cyclic_u=cyclic;cu.bevel_depth=bevel;cu.bevel_resolution=3
    o=bpy.data.objects.new(name,cu);coll.objects.link(o);cu.materials.append(mat);return o

# 上呼吸道：鼻孔外→左右鼻腔→合流；口裂外→口腔；咽以下共用。
NASAL_L=[(-.012,-.213,1.524),(-.010,-.194,1.524),(-.006,-.178,1.524)]
NASAL_R=[(.012,-.213,1.524),(.010,-.194,1.524),(.006,-.178,1.524)]
NASAL=[(0,-.178,1.524),(0,-.153,1.523),(0,-.132,1.514),(0,-.116,1.496)]
ORAL=[(0,-.211,1.467),(0,-.187,1.467),(0,-.158,1.463),(0,-.127,1.455),(0,-.108,1.448)]
PHARYNX=[(0,-.116,1.496),(0,-.108,1.478),(0,-.103,1.452),(0,-.101,1.429)]
LARYNX=[(0,-.101,1.429),(0,-.109,1.421),(0,-.105,1.413),(0,-.099,1.396)]
UES_PATH=[(0,-.101,1.429),(0,-.089,1.417),(0,-.084,1.400),(0,-.083,1.381)]
TRACHEA=[(0,-.099,1.396),(0,-.099,1.350),(0,-.097,1.303)]
BRONCH_L=[(0,-.097,1.303),(.026,-.093,1.288),(.055,-.090,1.260),(.075,-.085,1.225)]
BRONCH_R=[(0,-.097,1.303),(-.026,-.093,1.288),(-.055,-.090,1.260),(-.075,-.085,1.225)]
# 管壁只保留组织内部段；体外到鼻/口的部分仅由箭头表达，不生成任何外露管口。
tube('自建_鼻腔汇合至鼻咽',NASAL[1:],.010)
tube('自建_口腔至口咽',ORAL[2:],.0115)
tube('自建_咽部竖井',PHARYNX,.012)
tube('自建_喉腔接气管',LARYNX,.0085)
tube('自建_UES后通道接食管',UES_PATH,.0075)
soft=uv('自建_软腭',(0,-.132,1.482),(.014,.026,.003),M['mucosa']);soft.rotation_euler.x=math.radians(-12)
epig=uv('自建_会厌',(0,-.118,1.431),(.0035,.008,.014),M['valve'],VALVES);epig.rotation_euler.x=math.radians(-18)

def valve_pair(prefix,center,size,gap):
    c=Vector(center);sx,sy,sz=size;out=[]
    for side,label in ((-1,'左襞'),(1,'右襞')):
        o=uv(prefix+'_'+label,(c.x+side*gap,c.y,c.z),(sx,sy,sz),M['valve'],VALVES)
        o['closed_center_x']=c.x+side*.0012;o['open_center_x']=c.x+side*gap;o['valve']=prefix;out.append(o)
    return out
valve_pair('声门',(0,-.103,1.413),(.0032,.0065,.0018),.0048)
valve_pair('UES',(0,-.085,1.407),(.003,.0055,.0018),.004)

# 相机、背景、三点布光。
DIR10=Vector((.866,-.5,0));OVER=Vector((0,-.10,1.33));AIR=Vector((0,-.115,1.48));CHEST=Vector((0,-.095,1.385))
cam_data=bpy.data.cameras.new('Camera_50mm');cam=bpy.data.objects.new('Camera_DIR10',cam_data);RIG.objects.link(cam);scene.camera=cam
cam_data.lens=50;cam_data.clip_start=.01;cam_data.clip_end=20
cam.location=OVER+DIR10*1.5;cam.rotation_euler=(OVER-cam.location).to_track_quat('-Z','Y').to_euler()
scene.view_settings.view_transform='AgX';scene.view_settings.look='None';scene.view_settings.exposure=0
world=bpy.data.worlds.new('World_径向渐变');scene.world=world;world.use_nodes=True
nt=world.node_tree;nt.nodes.clear()
out=nt.nodes.new('ShaderNodeOutputWorld');mix=nt.nodes.new('ShaderNodeMixShader');lp=nt.nodes.new('ShaderNodeLightPath')
bg_cam=nt.nodes.new('ShaderNodeBackground');bg_env=nt.nodes.new('ShaderNodeBackground')
bg_env.inputs['Color'].default_value=(*srgb((.75,.75,.78)),1);bg_env.inputs['Strength'].default_value=.32
tex=nt.nodes.new('ShaderNodeTexCoord');dot=nt.nodes.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';dot.inputs[1].default_value=(-.866,.5,0)
ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.90;ramp.color_ramp.elements[0].color=(*srgb((.18,.18,.21)),1)
ramp.color_ramp.elements[1].position=1.0;ramp.color_ramp.elements[1].color=(*srgb((.62,.62,.66)),1)
nt.links.new(tex.outputs['Normal'],dot.inputs[0]);nt.links.new(dot.outputs['Value'],ramp.inputs[0]);nt.links.new(ramp.outputs['Color'],bg_cam.inputs['Color'])
nt.links.new(lp.outputs['Is Camera Ray'],mix.inputs[0]);nt.links.new(bg_env.outputs[0],mix.inputs[1]);nt.links.new(bg_cam.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],out.inputs[0])
for name,pos,power,size,color in [('Key',(1.2,-1.2,2.3),110,1.2,(1,.96,.90)),('Fill',(-1,-.9,1.4),55,1.5,(.90,.94,1)),('Rim',(.2,1,2.1),90,1,(1,1,1))]:
    d=bpy.data.lights.new(name,'AREA');d.shape='DISK';d.energy=power;d.size=size;d.color=srgb(color)
    o=bpy.data.objects.new(name,d);RIG.objects.link(o);o.location=pos;o.rotation_euler=(OVER-o.location).to_track_quat('-Z','Y').to_euler()

# 高亮：投影凸包描边与声门红环。
right=Vector((.5,.866,0));up=Vector((0,0,1))
coords=np.array([v.co[:] for v in diaphragm.data.vertices]);sample=coords[::23]
proj=np.column_stack((sample@np.array(right),sample@np.array(up)))
hull=ConvexHull(proj)
rim=[]
for idx in hull.vertices:
    p=Vector(sample[idx]);rim.append(tuple(p+DIR10*.006))
red_d=curve_line('仅1.1_膈肌红边',rim,.0022,M['red'],True)
red_d.hide_render=True;red_d.hide_viewport=True
center=Vector((0,-.103,1.413))+DIR10*.012
pts=[tuple(center+right*(.010*math.cos(2*math.pi*i/96))+up*(.005*math.sin(2*math.pi*i/96))) for i in range(96)]
red_g=curve_line('仅2.1_闭合声门红边',pts,.0018,M['red'],True);red_g.hide_render=True;red_g.hide_viewport=True

# 连续小拉伸箭头。
def arrow_mesh():
    contour=[(-.009,-.00115),(.0015,-.00115),(.0015,-.0038),(.0095,0),(.0015,.0038),(.0015,.00115),(-.009,.00115)]
    n=len(contour);verts=[(x,y,z) for z in(-.0005,.0005) for x,y in contour]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    for i in range(n):j=(i+1)%n;faces.append((i,j,n+j,n+i))
    me=bpy.data.meshes.new('连续小拉伸箭头');me.from_pydata(verts,[],faces);me.update();return me
ARROW=arrow_mesh()
PATHS={'鼻外左':NASAL_L,'鼻外右':NASAL_R,'鼻':NASAL+PHARYNX[1:]+LARYNX[1:]+TRACHEA[1:],
       '口外':ORAL[:2],'口':ORAL[1:]+[(0,-.103,1.452),(0,-.101,1.429)]+LARYNX[1:]+TRACHEA[1:],
       '左支气管':BRONCH_L,'右支气管':BRONCH_R,'SGB':UES_PATH}
arrow_sets={}
for key,points in PATHS.items():
    length=sum((Vector(b)-Vector(a)).length for a,b in zip(points[:-1],points[1:]))
    count=max(2,min(16,round(length/.026)))
    objs=[]
    for i in range(count):
        o=bpy.data.objects.new(f'{key}气流_{i+1:02d}',ARROW.copy());ARROWS.objects.link(o)
        o.data.materials.append(M['sgb'] if key=='SGB' else M['green']);o['airflow']=key;o.hide_render=True;o.hide_viewport=True;objs.append(o)
    arrow_sets[key]=objs
# 每侧肺泡8方向扩散箭头。
diffuse={}
for side,center in [('左',Vector((.075,-.085,1.225))),('右',Vector((-.075,-.085,1.225)))]:
    objs=[]
    for i in range(8):
        a=2*math.pi*i/8
        direction=(right*math.cos(a)+up*math.sin(a)+DIR10*(.25 if i%2 else -.15)).normalized()
        o=bpy.data.objects.new(f'{side}肺泡扩散_{i+1:02d}',ARROW.copy());ARROWS.objects.link(o);o.data.materials.append(M['green'])
        o['diffuse_dir']=list(direction);o['diffuse_center']=list(center);o.hide_render=True;o.hide_viewport=True;objs.append(o)
    diffuse[side]=objs

# 渲染与合成器。
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=32;scene.cycles.use_denoising=True
scene.cycles.use_adaptive_sampling=True;scene.cycles.adaptive_threshold=.06
scene.cycles.max_bounces=6;scene.cycles.diffuse_bounces=2;scene.cycles.glossy_bounces=2;scene.cycles.transmission_bounces=4;scene.cycles.transparent_max_bounces=16
scene.render.threads_mode='FIXED';scene.render.threads=2;scene.render.use_persistent_data=True
scene.render.resolution_x=1920;scene.render.resolution_y=1080;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB';scene.render.fps=24
scene.frame_start=1;scene.frame_end=72
ng=bpy.data.node_groups.new('SGB_FogGlow','CompositorNodeTree')
ng.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
rl=ng.nodes.new('CompositorNodeRLayers');gl=ng.nodes.new('CompositorNodeGlare');go=ng.nodes.new('NodeGroupOutput')
gl.inputs['Type'].default_value='Fog Glow';gl.inputs['Quality'].default_value='High';gl.inputs['Threshold'].default_value=1.0;gl.inputs['Size'].default_value=.75;gl.inputs['Strength'].default_value=1.0
ng.links.new(rl.outputs['Image'],gl.inputs['Image']);ng.links.new(gl.outputs['Image'],go.inputs['Image']);scene.compositing_node_group=ng
scene['coordinate_contract']='DIR10=(0.866,-0.5,0)；-y腹侧；+z向上；画面中人面朝左'
scene['airflow_contract']='绿=正常；红=SGB；箭头强度6；肺泡双侧8方向扩散；SGB肺静止且气不入胃'
scene['asset_license']='BodyParts3D, (c) The Database Center for Life Science licensed under CC Attribution-Share Alike 2.1 Japan'
manifest={'coordinate_system':{'DIR10':list(DIR10),'anterior':'-y','up':'+z','image_face':'left'},
          'cameras':{'OVERVIEW':{'target':list(OVER),'distance':1.5},'AIRWAY':{'target':list(AIR),'distance':.6},'CHEST':{'target':list(CHEST),'distance':.55},'lens_mm':50},
          'paths':{k:{'control_points':v} for k,v in PATHS.items()},'diffusion':{'directions_per_lung':8,'radius_m':.035},
          'source_parts':len([o for o in ANAT.objects if o.type=='MESH']),'compositor':'Fog Glow threshold1 size.75 strength1'}
(ROOT/'animation_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),'utf-8')
scene.frame_set(1);bpy.ops.object.select_all(action='DESELECT')
blend=ROOT/'SGB解剖模型_含上呼吸道.blend'
if blend.exists():blend.unlink()
bpy.ops.wm.save_as_mainfile(filepath=str(blend))
# GLB只导出静态解剖件、上呼吸道和阀门。
for o in list(ARROWS.objects)+list(HIGHLIGHT.objects):o.hide_render=True;o.hide_viewport=True
bpy.ops.export_scene.gltf(filepath=str(ROOT/'SGB解剖模型_含上呼吸道.glb'),export_format='GLB',use_visible=True,export_apply=True)
print('BUILD_V2_OK',len(bpy.data.objects),'objects',len(ANAT.objects),'anatomy parts')

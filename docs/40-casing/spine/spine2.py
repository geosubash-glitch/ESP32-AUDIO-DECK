import bpy, math, mathutils, sys
argv=sys.argv[sys.argv.index('--')+1:]; VAR=argv[0]; VIEW=argv[1]; OUT=argv[2]
FONT="/home/user/esp32-audio-deck/casing/cad/fonts/IBMPlexMono-Medium.ttf"
SCREEN="/home/user/esp32-audio-deck/docs/20-interaction/screens/03-bt-playing.png"
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.unit_settings.scale_length=0.001
def pm(name,col,rough=0.5,metal=0.0,trans=0.0,ior=1.45,emit=None,coat=0.0):
    m=bpy.data.materials.new(name); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value=(*col,1); p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metal; p.inputs['Transmission Weight'].default_value=trans; p.inputs['IOR'].default_value=ior
    p.inputs['Coat Weight'].default_value=coat
    return m
M=dict(
 anod=pm('anod',(0.035,0.035,0.038),rough=0.38,metal=1.0),
 alu=pm('alu',(0.80,0.80,0.79),rough=0.32,metal=1.0),
 org=pm('org',(0.85,0.25,0.03),rough=0.45),
 pcb=pm('pcb',(0.018,0.018,0.02),rough=0.35,coat=0.3),
 clear=pm('clear',(1,1,1),rough=0.05,trans=1.0,ior=1.49),
 back=pm('back',(0.30,0.29,0.27),rough=0.6),
 cap=pm('cap',(0.80,0.78,0.72),rough=0.45),
 capd=pm('capd',(0.09,0.09,0.10),rough=0.45),
 ink=pm('ink',(0.06,0.06,0.06),rough=0.6), inkl=pm('inkl',(0.85,0.84,0.80),rough=0.6),
 hole=pm('hole',(0.005,0.005,0.005),rough=0.9),
 wrap=pm('wrap',(0.05,0.22,0.20),rough=0.25,coat=0.6),
 gold=pm('gold',(0.95,0.72,0.35),rough=0.25,metal=1.0),
 floor=pm('floor',(0.80,0.80,0.78),rough=0.7),
)
# screen: real v2 screen bitmap as emission
ms=bpy.data.materials.new('screen'); ms.use_nodes=True; nt=ms.node_tree; p=nt.nodes['Principled BSDF']
img=nt.nodes.new('ShaderNodeTexImage'); img.image=bpy.data.images.load(SCREEN); img.interpolation='Closest'
p.inputs['Base Color'].default_value=(0.01,0.01,0.01,1); p.inputs['Roughness'].default_value=0.05
nt.links.new(img.outputs['Color'],p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value=2.2; M['screen']=ms
def box(sx,sy,sz,loc,m,bev=0.0,seg=6,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc,rotation=rot); o=bpy.context.object; o.scale=(sx,sy,sz)
    bpy.ops.object.transform_apply(scale=True)
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=seg; b.limit_method='ANGLE'
    o.data.materials.append(M[m]); bpy.ops.object.shade_smooth(); return o
def cyl(r,d,loc,m,rot=(math.pi/2,0,0),v=96,bev=0.0):
    bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=d,location=loc,rotation=rot,vertices=v); o=bpy.context.object
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=4; b.limit_method='ANGLE'
    o.data.materials.append(M[m]); bpy.ops.object.shade_smooth(); return o
def text(s,loc,size,m,rot=(0,0,0)):
    bpy.ops.object.text_add(location=loc,rotation=rot); t=bpy.context.object; t.data.body=s
    t.data.font=bpy.data.fonts.load(FONT); t.data.size=size; t.data.align_x='CENTER'; t.data.align_y='CENTER'; t.data.extrude=0.05
    t.data.materials.append(M[m]); return t
def cut(target,cutter):
    b=target.modifiers.new('c','BOOLEAN'); b.operation='DIFFERENCE'; b.object=cutter; b.solver='EXACT'
    cutter.hide_render=True; cutter.hide_viewport=True
    # cut first, round the edges after: move the boolean to the top of the stack
    with bpy.context.temp_override(object=target): bpy.ops.object.modifier_move_to_index(modifier=b.name,index=0)
    target.data.use_auto_smooth=True; target.data.auto_smooth_angle=math.radians(30)
LEG=[['1','2','3','A'],['4','5','6','B'],['7','8','9','C'],['*','0','#','D']]
def wing(cx,cy,w,h,z0,landscape=False):
    """back plate, black board, clear plate on four standoffs; returns top z"""
    box(w,h,2.0,(cx,cy,z0),'back',bev=0.8)
    box(w-1,h-1,1.6,(cx,cy,z0+3.2),'pcb',bev=0.3)
    box(w,h,2.0,(cx,cy,z0+6.4),'clear',bev=0.8)
    for dx in (-w/2+4,w/2-4):
        for dy in (-h/2+4,h/2-4):
            cyl(2.4,6.2,(cx+dx,cy+dy,z0+3.2),'alu',rot=(0,0,0),v=6)       # hex standoffs
            cyl(2.6,0.9,(cx+dx,cy+dy,z0+7.8),'alu',rot=(0,0,0),bev=0.3)  # screw heads
    return z0+7.4
def keys(cx,cy,ztop,pitch=15,size=11.5):
    for j,row in enumerate(LEG):
        for i,ch in enumerate(row):
            x=cx+(i-1.5)*pitch+(2 if i==3 else 0); y=cy+(1.5-j)*pitch
            dark=i==3
            box(size,size,3.0,(x,y,ztop+1.2),'capd' if dark else 'cap',bev=1.4,seg=6)
            text(ch,(x,y,ztop+2.72),4.6,'inkl' if dark else 'ink')
            if ch=='5': cyl(0.6,0.5,(x,y-3.6,ztop+2.75),'ink',rot=(0,0,0),v=24)
def screen(cx,cy,ztop):
    box(36,24,1.8,(cx,cy,ztop-1.2),'pcb',bev=0.4)
    bpy.ops.mesh.primitive_plane_add(size=1,location=(cx,cy+1,ztop-0.25)); o=bpy.context.object; o.scale=(32,16,1); o.data.materials.append(M['screen'])
def tube_y(x,z,length,clear=False):
    """battery tube along y with end caps: top = twist power ring + jack, bottom = USB-C + lanyard"""
    L=length
    if clear:
        cyl(11.5,L-14,(x,0,z),'clear'); cyl(9.3,65,(x,8,z),'wrap')
        for yy in (8+32.5,8-32.5): cyl(9.3,1.2,(x,yy,z),'alu')
        text('18650  3.7V',(x,8,z+9.32),2.6,'inkl',rot=(0,0,math.pi/2))
    else:
        cyl(11.5,L-14,(x,0,z),'anod')
    top=cyl(11.5,7,(x,L/2-3.5,z),'alu',bev=0.6)
    for k in range(60):                                              # knurl on the twist cap
        a=2*math.pi*k/60; box(0.7,5,0.7,(x+11.55*math.cos(a),L/2-3.5,z+11.55*math.sin(a)),'alu',rot=(0,-a,0))
    cyl(11.6,2.2,(x,L/2-8.2,z),'org')                                # power index ring
    j=cyl(3.1,10,(x,L/2,z),'hole'); cut(top,j)
    bot=cyl(11.5,7,(x,-L/2+3.5,z),'alu',bev=0.6)
    u=box(9.2,10,3.4,(x,-L/2,z),'hole',bev=1.5); cut(bot,u)
    # what you see inside the openings: a dark socket floor and the USB-C tongue
    cyl(3.1,0.5,(x,L/2-4.6,z),'hole'); box(8.4,0.5,2.6,(x,-L/2+4.6,z),'hole',bev=0.8)
    box(6.6,3.2,0.7,(x,-L/2+3.0,z),'pcb')
    lan=cyl(1.6,30,(x,-L/2+3.5,z+7),'hole',rot=(0,math.pi/2,0)); cut(bot,lan)
    return top,bot
def tube_x(y,z,length):
    L=length; cyl(11.5,L-14,(0,y,z),'anod',rot=(0,math.pi/2,0))
    cyl(11.5,7,(L/2-3.5,y,z),'alu',rot=(0,math.pi/2,0),bev=0.6); cyl(11.6,2.2,(L/2-8.2,y,z),'org',rot=(0,math.pi/2,0))
    for k in range(60):
        a=2*math.pi*k/60; box(5,0.7,0.7,(L/2-3.5,y+11.55*math.cos(a),z+11.55*math.sin(a)),'alu',rot=(a,0,0))
    cyl(11.5,7,(-L/2+3.5,y,z),'alu',rot=(0,math.pi/2,0),bev=0.6); cyl(3.1,10,(L/2,y,z),'hole',rot=(0,math.pi/2,0))
    box(10,9.2,3.4,(-L/2,y,z),'hole',bev=1.5)

# ===== S3R: refined spine =====
L=120.0; TX=-40.0; R=11.5; TZ=4.0
_before=set(bpy.data.objects.keys())
# --- the spine: one aluminium extrusion = round tube section + flat flange the wing screws onto
fl=box(14,L-1,2.4,(TX+10,0,-1.2-TZ),'anod',bev=0.6)                       # flange, runs under the board edge
top=cyl(R,10,(TX,L/2-5,0),'alu',bev=0.8)                              # twist cap
for k in range(72):
    a=2*math.pi*k/72; box(0.6,7,0.6,(TX+(R+0.05)*math.cos(a),L/2-5,(R+0.05)*math.sin(a)),'alu',rot=(0,-a,0))
j=cyl(3.1,12,(TX,L/2,0),'hole'); cut(top,j); cyl(3.1,0.5,(TX,L/2-5.6,0),'hole')
cyl(R+0.1,1.6,(TX,L/2-10.8,0),'org')                                   # power index ring
cyl(R,70,(TX,L/2-11.6-35,0),'clear')                                    # clear window over the cell only
cyl(9.25,65,(TX,L/2-11.6-35,0),'wrap')
for yy in (L/2-11.6-2.5, L/2-11.6-67.5): cyl(9.25,0.8,(TX,yy,0),'alu',v=64)
text('18650  3.7V  2500mAh',(TX,L/2-46.6,9.3),2.2,'inkl',rot=(0,0,math.pi/2))
cyl(R,26.8,(TX,-L/2+10+13.4,0),'anod')                                  # lower sleeve: charger + USB board
bot=cyl(R,10,(TX,-L/2+5,0),'alu',bev=0.8)
u=box(9.2,12,3.4,(TX,-L/2,0),'hole',bev=1.5); cut(bot,u)
box(8.4,0.5,2.6,(TX,-L/2+5.8,0),'hole',bev=0.8); box(6.6,4,0.7,(TX,-L/2+3.6,0),'pcb')
lan=cyl(1.4,30,(TX,-L/2+6,R-3),'hole',rot=(0,math.pi/2,0)); cut(bot,lan)
for _n in set(bpy.data.objects.keys())-_before:
    bpy.data.objects[_n].location.z+=TZ
# --- the wing: board on the flange, one clear plate over it, thin back plate under it
WX0=TX+R-0.3; WX1=38.0; WC=(WX0+WX1)/2; WW=WX1-WX0
box(WW,L,1.6,(WC,0,0.8),'pcb',bev=0.4)
plate=box(WW,L,2.0,(WC,0,7.0),'clear',bev=0.6)
for dx in (WX0+4,WX1-4):
    for dy in (-L/2+4,L/2-4):
        cyl(2.2,5.2,(dx,dy,3.4),'alu',rot=(0,0,0),v=6)
        if dx>WX0+10: cyl(3.2,7.5,(dx,dy,-3.75),'capd',rot=(0,0,0),bev=1.0)   # rubber feet
        cyl(2.3,0.5,(dx,dy,8.05),'alu',rot=(0,0,0),bev=0.2)            # low countersunk heads
# keys on a 15 mm grid, A-D column 3 mm further out; screen = width of the number block, under the plate
P=15.0; KC=WC-3; ztop=8.0
cols=[KC-1.5*P-1, KC-0.5*P-1, KC+0.5*P-1, KC+1.5*P+2]
rows=[-4,-19,-34,-49]
for jr,row in enumerate(LEG):
    for i,ch in enumerate(row):
        x=cols[i]; y=rows[jr]; dark=i==3
        box(11.6,11.6,3.2,(x,y,ztop+1.1),'capd' if dark else 'cap',bev=1.8,seg=8)
        cut_=box(11.6,11.6,1,(x,y,ztop+2.95),'hole',bev=0)              # placeholder removed below
        bpy.data.objects.remove(cut_,do_unlink=True)
        text(ch,(x,y,ztop+2.72),4.4,'inkl' if dark else 'ink')
        if ch=='5': cyl(0.6,0.4,(x,y-3.7,ztop+2.75),'ink',rot=(0,0,0),v=24)
sx0=cols[0]-5.8; sx1=cols[2]+5.8; scx=(sx0+sx1)/2; sw=sx1-sx0
box(sw+4,26,3.2,(scx,30,3.2),'pcb',bev=0.4)
bpy.ops.mesh.primitive_plane_add(size=1,location=(scx,30.5,4.85)); o=bpy.context.object; o.scale=(sw,sw/2,1); o.data.materials.append(M['screen'])
text('FR4 DECK',(cols[3],30+8,1.7),2.6,'inkl'); text('DAP-ESP32-M16',(cols[3],30+3,1.7),1.6,'inkl')
VAR='S1'
for _o in bpy.data.objects:
    if _o.type=='MESH': _o.data.use_auto_smooth=True; _o.data.auto_smooth_angle=math.radians(30)
# ----- studio -----
FZ=-7.5
bpy.ops.mesh.primitive_plane_add(size=3000,location=(0,0,FZ)); bpy.context.object.data.materials.append(M['floor'])
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; bg=w.node_tree.nodes['Background']; bg.inputs[0].default_value=(0.92,0.92,0.91,1); bg.inputs[1].default_value=0.45
def area(loc,e,size,col=(1,1,1)):
    l=bpy.data.lights.new('a','AREA'); l.energy=e; l.size=size; l.color=col; o=bpy.data.objects.new('a',l); sc.collection.objects.link(o)
    o.location=loc; o.rotation_euler=(mathutils.Vector((0,0,0))-mathutils.Vector(loc)).to_track_quat('-Z','Y').to_euler()
area((-320,60,380),2.2e6,520); area((380,-120,160),5e5,250,(0.95,0.97,1.0)); area((60,420,120),6e5,160)
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam
cam.data.lens=85; cam.data.clip_start=1; cam.data.clip_end=20000
V={'hero':((240,-400,300),(-4,-4,0)),'low':((260,-330,120),(-6,-4,0)),'end':((40,560,90),(0,0,0)),'back':((-260,-380,-120),(0,0,-5)),'top':((0,-40,620),(0,-4,0))}
loc,tg=V[VIEW]; cam.location=loc; cam.rotation_euler=(mathutils.Vector(tg)-mathutils.Vector(loc)).to_track_quat('-Z','Y').to_euler()
if VIEW=='back':   # turned over: show it lying face down instead
    for o in [o for o in bpy.data.objects if o.type in ('MESH','FONT') and not (o.data.materials and o.data.materials[0].name=='floor')]:
        o.matrix_world=mathutils.Matrix.Translation((0,0,2*FZ))@mathutils.Matrix.Rotation(math.pi,4,'Y')@o.matrix_world
    cam.location=(230,-420,330); tg=(0,-4,FZ); cam.rotation_euler=(mathutils.Vector(tg)-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.dof.use_dof=True; cam.data.dof.focus_distance=(cam.location-mathutils.Vector(tg)).length; cam.data.dof.aperture_fstop=8
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=int(argv[3]) if len(argv)>3 else 96; sc.cycles.use_denoising=False
sc.cycles.use_adaptive_sampling=True; sc.cycles.max_bounces=8; sc.cycles.transmission_bounces=8
sc.render.resolution_x=1400; sc.render.resolution_y=1050
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
sc.render.filepath=OUT; bpy.ops.render.render(write_still=True)

import bpy, math, mathutils, sys
OUT="/tmp/claude-0/s/719549022883/scratchpad/forms/"
W,H=80.0,124.0
KX=[-27,-11,5,23]            # key column centres (A-D column +18 offset)
KY=[18,2,-14,-30]            # key row centres (screen above)
SCR=(-5,44,34,20)            # screen centre x,y and size
def mat(name,col,rough=0.5,metal=0.0,alpha=1.0):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color=(*col,alpha); m.roughness=rough; m.metallic=metal
    return m
M={}
def mats():
    M['body']=mat('body',(0.55,0.53,0.50))
    M['grey2']=mat('grey2',(0.30,0.29,0.28))
    M['cap']=mat('cap',(0.86,0.85,0.80))
    M['capd']=mat('capd',(0.16,0.16,0.17))
    M['scr']=mat('scr',(0.02,0.02,0.02),rough=0.1)
    M['pcb']=mat('pcb',(0.04,0.04,0.045))
    M['clear']=mat('clear',(0.80,0.86,0.88),alpha=0.18)
    M['org']=mat('org',(0.85,0.32,0.05))
    M['metal']=mat('metal',(0.7,0.7,0.7),metal=1,rough=0.3)
def box(name,sx,sy,sz,loc,bev=0,seg=6,m='body',taper=None):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,0))
    o=bpy.context.object; o.name=name
    for v in o.data.vertices:
        v.co.x*=sx; v.co.y*=sy; v.co.z*=sz
        if taper and v.co.z>0:          # taper=(top_thick_at_+y, top_thick_at_-y) adds to top face
            t=(v.co.y/sy+0.5); v.co.z+= (taper[1]+(taper[0]-taper[1])*t)-sz/2
    o.location=loc
    if bev:
        b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=seg; b.limit_method='ANGLE'
    o.data.materials.append(M[m]); return o
def cyl(r,h,loc,m='metal'):
    bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=h,location=loc,vertices=32)
    o=bpy.context.object; o.data.materials.append(M[m]); return o
def keys(ztop,tilt=0.0,zof=lambda y:0):
    for i,x in enumerate(KX):
        for y in KY:
            o=box('k',12,12,2.4,(x,y,ztop+zof(y)+1.0),bev=1.2,m='capd' if i==3 else 'cap')
            o.rotation_euler.x=tilt
def screen(z,tilt=0.0,y=None,zz=None):
    o=box('s',SCR[2],SCR[3],0.8,(SCR[0],y if y is not None else SCR[1],z),bev=0.6,m='scr'); o.rotation_euler.x=tilt; return o
def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
def render(tag,view):
    sc=bpy.context.scene
    cam=bpy.data.objects.get('cam')
    if not cam:
        c=bpy.data.cameras.new('cam'); cam=bpy.data.objects.new('cam',c); sc.collection.objects.link(cam); sc.camera=cam
    if view=='34':
        cam.data.type='PERSP'; cam.data.lens=70
        cam.location=(150,-260,260); tgt=mathutils.Vector((0,-5,0))
    else:
        cam.data.type='ORTHO'; cam.data.ortho_scale=150
        cam.location=(300,0,5); tgt=mathutils.Vector((0,0,5))
    cam.rotation_euler=(tgt-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.engine='BLENDER_WORKBENCH'
    s=sc.display.shading; s.light='STUDIO'; s.color_type='MATERIAL'; s.show_shadows=True; s.show_cavity=True
    s.cavity_type='BOTH'; s.show_specular_highlight=True
    sc.display.shadow_focus=0.6
    sc.render.film_transparent=False
    sc.world=sc.world or bpy.data.worlds.new('w'); s.background_type='VIEWPORT'; s.background_color=(0.93,0.93,0.91)
    sc.world.color=(0.93,0.93,0.91)
    sc.render.resolution_x=900; sc.render.resolution_y=720 if view=='34' else 420
    sc.display.render_aa='32'
    sc.render.filepath=OUT+f"{tag}_{view}.png"; bpy.ops.render.render(write_still=True)
mats()
# A: wedge. thick top (battery behind screen), thin bottom, front plane slopes toward the user
def A():
    clear()
    tt,tb=24.0,11.0
    box('body',W,H,10,(0,0,0),bev=4,seg=8,taper=(tt,tb))
    zf=lambda y: tb+(tt-tb)*((y/H)+0.5)-0.3          # top surface height at y
    ang=-math.atan((tt-tb)/H)
    # recessed label field around the screen, like a cassette label
    box('lab',W-12,34,0.6,(0,44,zf(44)-0.1),bev=1,m='grey2').rotation_euler.x=ang
    screen(zf(SCR[1])+0.3,ang)
    keys(zf(0)-zf(0),ang,lambda y: zf(y))
    box('slide',3,10,4,(W/2+0.5,-20,zf(-20)-6),bev=0.8,m='org')
# B: open sandwich. clear front plate, black board, grey back plate, visible standoffs, open sides
def B():
    clear()
    box('back',W,H,2.5,(0,0,-9),bev=1.2,m='body')
    box('batt',50,34,9,(5,10,-3.2),bev=1.5,m='grey2')
    box('pcb',76,120,1.6,(0,0,2.5),bev=0.2,m='pcb')
    for (x,y) in [(-36,58),(36,58),(-36,-8),(36,-8),(-20,-58),(36,-58)]:
        cyl(3,12.5,(x,y,-3.5)); cyl(2.6,8,(x,y,6.5),m='metal')
    box('plate',W,H,2,(0,0,8),bev=1,m='clear')
    keys(8.9); screen(9.3)
    box('slide',3,10,4,(W/2,-20,0),bev=0.8,m='org')
# C: stepped. low key deck, raised screen hood with the display tilted toward the eye
def C():
    clear()
    box('deck',W,H,13,(0,0,0),bev=3,seg=8)
    # hood: top slopes down toward the keys so the screen faces the eye
    box('hood',W,40,6,(0,H/2-20,6.5),bev=3,seg=8,taper=(15,7))
    hz=lambda y: 6.5+7+(15-7)*((y-(H/2-20))/40+0.5)
    screen(hz(SCR[1])+0.2,-math.atan(8/40),y=SCR[1])
    keys(6.5)
    box('slide',3,10,4,(W/2+0.5,-20,0),bev=0.8,m='org')
# D: pebble back. flat working face, deep rounded back for the hand, keys sunk in a well
def D():
    clear()
    box('front',W,H,6,(0,0,7),bev=1.5,seg=6)
    box('pillow',W-2,H-4,16,(0,0,-2),bev=8,seg=12)
    box('well',70,74,1.2,(-2,-6,10.2),bev=3,m='grey2')
    keys(9.8); screen(10.3)
    box('slide',3,10,4,(W/2-1,-20,2),bev=0.8,m='org')
for tag,fn in [('A',A),('B',B),('C',C),('D',D)]:
    fn()
    for v in ('34','side'): render(tag,v)

import bpy, math, mathutils, bmesh
exec(open('forms.py').read().split("mats()\n# A:")[0])   # reuse helpers
mats()
M['body2']=mat('body2',(0.78,0.77,0.74)); M['graph']=mat('graph',(0.12,0.12,0.13))
def keygrid(cx,cy,ztop,pitch=16,cols=4,rows=4,size=12,gapA=2):
    for i in range(cols):
        for j in range(rows):
            x=cx+(i-(cols-1)/2)*pitch+(gapA if i==cols-1 else 0); y=cy+((rows-1)/2-j)*pitch
            box('k',size,size,2.4,(x,y,ztop+1.0),bev=1.2,m='capd' if i==cols-1 else 'cap')
def prism(pts,z0,z1,m,bev=0):
    me=bpy.data.meshes.new('p'); bm=bmesh.new()
    lo=[bm.verts.new((x,y,z0)) for x,y in pts]; hi=[bm.verts.new((x,y,z1)) for x,y in pts]
    bm.faces.new(lo[::-1]); bm.faces.new(hi)
    for i in range(len(pts)): bm.faces.new((lo[i],lo[(i+1)%len(pts)],hi[(i+1)%len(pts)],hi[i]))
    bm.to_mesh(me); o=bpy.data.objects.new('p',me); bpy.context.collection.objects.link(o)
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=6; b.limit_method='ANGLE'
    o.data.materials.append(M[m]); return o
def cut(target,cutter):
    b=target.modifiers.new('cut','BOOLEAN'); b.operation='DIFFERENCE'; b.object=cutter; cutter.hide_render=True
# E: cassette. landscape, like a tape: screen sits in a label window, keys to the right, trapezoid lip along the bottom
def E():
    clear()
    box('body',134,84,16,(0,0,0),bev=3,seg=8,m='body2')
    prism([(-40,-42),(40,-42),(32,-30),(-32,-30)],7.8,9.4,'grey2',bev=0.6)     # tape-style lip
    box('label',62,46,0.8,(-31,10,8.1),bev=2,m='grey2')
    box('s',40,22,0.6,(-31,14,8.7),bev=0.5,m='scr')
    keygrid(32,4,8,pitch=15,size=11.5)
    box('slide',10,3,3,(-50,42.5,2),bev=0.6,m='org')
# F: spine. an 18650 cell in a round tube along one edge, a thin key wing beside it, held like a book spine
def F():
    clear()
    bpy.ops.mesh.primitive_cylinder_add(radius=11.5,depth=128,location=(-37,0,0),rotation=(math.pi/2,0,0),vertices=64)
    t=bpy.context.object; t.data.materials.append(M['graph'])
    for y in (64.5,-64.5): cyl(10,2,(-37,y,0),m='metal').rotation_euler.x=math.pi/2
    box('wing',68,124,9,(10,0,-2.5),bev=2.5,seg=8,m='body2')
    box('s',34,20,0.6,(10,42,2.3),bev=0.5,m='scr')
    keygrid(8,-14,2,pitch=15,size=11.5)
    box('slide',3,10,3,(-37,-20,11.8),bev=0.6,m='org')
# G: frame. a thick perimeter ring, clear plates front and back so the board is seen through, lanyard loop in a corner
def G():
    clear()
    ring=box('ring',86,130,18,(0,0,0),bev=4,seg=10,m='graph')
    inner=box('in',74,118,30,(0,0,0)); cut(ring,inner)
    lug=box('lugcut',8,4,30,(-36,60,0)); cut(ring,lug)
    box('pcb',75,119,1.6,(0,0,1),m='pcb')
    box('front',75,119,2,(0,0,7),bev=0.5,m='clear'); box('back',75,119,2,(0,0,-7),bev=0.5,m='clear')
    box('batt',50,34,8,(5,12,-3),bev=1.5,m='grey2')
    keygrid(-1,-16,7.9); box('s',34,20,0.6,(-3,40,8.3),bev=0.5,m='scr')
    bpy.ops.mesh.primitive_torus_add(major_radius=6,minor_radius=1.1,location=(-44,68,0),rotation=(0,math.pi/2,0)); bpy.context.object.data.materials.append(M['org'])
# H: handle. a hand hole above the screen, carried like a small radio, the hole frames the jack
def H():
    clear()
    body=box('body',82,156,17,(0,-8,0),bev=4,seg=10,m='body2')
    hole=box('hole',54,18,40,(0,54,0),bev=8,seg=10); cut(body,hole)
    box('s',36,20,0.6,(0,28,8.8),bev=0.5,m='scr')
    keygrid(-2,-26,8.5)
    box('slide',3,10,3,(41.5,-30,0),bev=0.6,m='org')
# I: field recorder. clear top over the board, heavy rubber corners take the drops, plain grey core
def I():
    clear()
    box('core',78,122,15,(0,0,0),bev=1.5,m='body2')
    for x in (-36,36):
        for y in (-58,58): box('corner',20,22,19,(x,y,0),bev=5,seg=10,m='graph')
    box('pcb',70,112,1.6,(0,0,6.5),m='pcb'); box('plate',70,112,1.6,(0,0,8.6),bev=0.4,m='clear')
    keygrid(-1,-14,9.3); box('s',34,20,0.6,(-3,40,9.6),bev=0.5,m='scr')
    box('slide',3,10,3,(39.5,-25,0),bev=0.6,m='org')
for tag,fn in [('E',E),('F',F),('G',G),('H',H),('I',I)]:
    fn()
    for v in ('34','side'): render(tag,v)

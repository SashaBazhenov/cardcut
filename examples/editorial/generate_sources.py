import bpy, math, sys
from mathutils import Vector, Quaternion
from pathlib import Path

out=Path(__file__).resolve().parent/'assets'
out.mkdir(exist_ok=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
s=bpy.context.scene
s.render.engine='CYCLES'
s.cycles.device='CPU'
s.cycles.samples=36
s.cycles.use_denoising=False
s.render.resolution_x=1050
s.render.resolution_y=1400
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.view_settings.view_transform='AgX'
s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs['Color'].default_value=(.72,.79,1,1)
s.world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.32

def mat(name,color,rough=.42,metal=0):
 m=bpy.data.materials.new(name);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF')
 p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
 return m
body=mat('Black pencil, satin polymer',(.018,.020,.024),.34)
nose=mat('Black taper',(.025,.029,.036),.41)
tip=mat('Graphite gray tip',(.13,.135,.144),.46,.22)
tail=mat('Dark collar',(.07,.074,.083),.37,.35)
rubber=mat('Light-gray eraser',(.55,.57,.59),.73)
floor=mat('Light studio',(.81,.82,.84),.66)
paper=mat('Matte paper',(.83,.78,.70),.73)
ink=mat('Pale notebook ruling',(.62,.65,.67),.8)
desk=mat('Pale taupe desk',(.21,.28,.25),.64)

def obj(name,vs,fs,m,bevel=0):
 me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update()
 ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob);ob.data.materials.append(m)
 if bevel:
  b=ob.modifiers.new('Soft manufactured edges','BEVEL');b.width=bevel;b.segments=5
  ob.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
 return ob

def shell(name,sections,n,m,bevel=.018,angle=math.pi/6):
 vs=[]
 for x,r in sections:
  vs.extend((x,r*math.cos(2*math.pi*i/n+angle),.28+r*math.sin(2*math.pi*i/n+angle)) for i in range(n))
 fs=[tuple(reversed(range(n)))]
 for j in range(len(sections)-1):
  for i in range(n):
   k=(i+1)%n;fs.append((j*n+i,j*n+k,(j+1)*n+k,(j+1)*n+i))
 fs.append(tuple((len(sections)-1)*n+i for i in range(n)))
 return obj(name,vs,fs,m,bevel)

shell('Triangular black barrel',[(-3.57,.26),(3.70,.26)],3,body,.050)
shell('Taper', [(-4.23,.071),(-3.55,.247)],3,nose,.021)
shell('Writing point',[(-4.44,.011),(-4.24,.062),(-4.21,.065)],36,tip,.007)
shell('Eraser sleeve',[(3.64,.247),(3.94,.238)],3,tail,.034)
shell('Integral eraser',[(3.89,.180),(4.18,.174)],32,rubber,.040)
for pos in (3.69,3.78,3.86):
 shell('Collar ridge',[(pos,.244),(pos+.023,.244)],3,tail,.008)

def box(name,at,size,m,r=.0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=at);o=bpy.context.object;o.name=name;o.scale=size
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m)
 if r:
  mod=o.modifiers.new('Rounded edge','BEVEL');mod.width=r;mod.segments=4
  o.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
 return o
ground=box('Studio cyclorama',(0,0,-.061),(150,150,.10),floor)
sheet=box('Unbranded paper sheet',(1.6,3.35,.022),(10.8,5.7,.052),paper,.036)
ruling=[]
for i in range(10):
 ruling.append(box('Faint ruled line',(1.6,1.34+i*.46,.049),(9.8,.013,.002),ink))

def light(name,loc,target,power,size,color):
 d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=color
 o=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
light('Large key',(-2,-3.5,6),(0,0,0),630,6,(1,.94,.86))
light('Soft fill',(2,-.5,4),(0,0,0),240,5,(.84,.91,1))
light('Long rim',(0,5,4),(0,0,0),550,6,(1,.98,.95))
cam=bpy.data.objects.new('Product camera',bpy.data.cameras.new('Camera'))
bpy.context.collection.objects.link(cam);s.camera=cam;cam.data.type='ORTHO'

def shot(name,target,offset,width,roll=0,scene='studio'):
 cam.location=Vector(target)+Vector(offset)
 q=(Vector(target)-cam.location).to_track_quat('-Z','Y');q=q@Quaternion((0,0,1),math.radians(roll));cam.rotation_euler=q.to_euler()
 cam.data.ortho_scale=width
 ground.hide_render=(scene=='cutout')
 ground.data.materials[0]=desk if scene=='context' else floor
 for o in [sheet]+ruling:o.hide_render=(scene!='context')
 s.render.film_transparent=(scene=='cutout')
 s.render.image_settings.color_mode='RGBA' if scene=='cutout' else 'RGB'
 s.render.filepath=str(out/name)
 bpy.ops.render.render(write_still=True)

if '--all' in sys.argv:
 shot('01_product_studio.png',(0,0,.22),(.15,-6.8,11),10.2,-59)
 shot('02_product_cutout.png',(0,0,.22),(.15,-6.8,11),11.9,-51,'cutout')
 shot('03_tip_macro.png',(-3.65,0,.25),(-2.9,-4.2,5),3.55,-30)
 shot('04_eraser_macro.png',(3.5,0,.24),(2.85,-4.0,5),3.45,31)
 shot('05_context_desk.png',(.08,1.9,.15),(.1,-2.7,12.5),11.4,-33,'context')
for o in bpy.context.scene.objects:
 if o.type=='MESH' and o not in [ground,sheet,*ruling]:
  o.hide_render=True
shot('06_environment_plate.png',(.0,1.9,.10),(.1,-2.7,12.5),10.8,-33,'context')

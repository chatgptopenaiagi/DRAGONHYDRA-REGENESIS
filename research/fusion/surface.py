"""Render the registered expected Brier surface on a synthetic unit square."""
import bpy, math, sys
from pathlib import Path
from mathutils import Vector
scene=bpy.context.scene
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete()
n=32;verts=[];faces=[]
for j in range(n+1):
    for i in range(n+1):
        p=i/n;q=j/n;verts.append((p,q,.9*(p*p-2*p*q+q)))
for j in range(n):
    for i in range(n):
        k=j*(n+1)+i;faces.append((k,k+1,k+n+2,k+n+1))
mesh=bpy.data.meshes.new("Expected Brier");mesh.from_pydata(verts,[],faces);mesh.update()
obj=bpy.data.objects.new("Unit-square Brier surface",mesh);scene.collection.objects.link(obj)
color=mesh.color_attributes.new(name="Risk",type="FLOAT_COLOR",domain="POINT")
for i,(p,q,z) in enumerate(verts):
    v=z/.9;color.data[i].color=(.04+.9*v,.42-.32*v,.64-.49*v,1)
def emissive(name,color=None):
    m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;t.nodes.clear()
    out=t.nodes.new("ShaderNodeOutputMaterial");em=t.nodes.new("ShaderNodeEmission")
    if color:em.inputs["Color"].default_value=(*color,1)
    else:
        attr=t.nodes.new("ShaderNodeVertexColor");attr.layer_name="Risk";t.links.new(attr.outputs["Color"],em.inputs["Color"])
    t.links.new(em.outputs[0],out.inputs[0]);return m
obj.data.materials.append(emissive("Expected error"))
curve=bpy.data.curves.new("Calibrated path",type="CURVE");curve.dimensions="3D";curve.bevel_depth=.006
s=curve.splines.new("POLY");s.points.add(n)
for i,t in enumerate(s.points):v=i/n;t.co=(v,v,.9*v*(1-v)+.009,1)
ln=bpy.data.objects.new("p equals q",curve);scene.collection.objects.link(ln);ln.data.materials.append(emissive("Reference",(.98,.85,.39)))
bpy.ops.object.camera_add(location=(1.9,-2.4,1.8));cam=bpy.context.object;cam.rotation_euler=(Vector((.5,.5,.40))-cam.location).to_track_quat("-Z","Y").to_euler()
cam.data.type="ORTHO";cam.data.ortho_scale=2.90;scene.camera=cam
for label,x,y,z in [("Forecast p",.68,-.18,.0),("Event rate q",1.14,.78,.0),("Expected Brier loss",.2,.95,1.02)]:
    txt=bpy.data.curves.new(label,"FONT");txt.body=label;txt.size=.062;txt.align_x="CENTER"
    ob=bpy.data.objects.new(label,txt);scene.collection.objects.link(ob);ob.location=(x,y,z);ob.rotation_euler=cam.rotation_euler;ob.data.materials.append(emissive("Label",(.88,.93,.95)))
scene.render.engine="CYCLES";scene.cycles.samples=2;scene.cycles.device="CPU"
scene.world.use_nodes=True;scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.02,.04,.055,1)
scene.view_settings.view_transform="Standard";scene.render.resolution_x=560;scene.render.resolution_y=390;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG";scene.render.filepath=str(Path.cwd()/"brier-surface.png")
bpy.ops.render.render(write_still=True)
print("FUSION_SURFACE",len(verts),len(faces))

"""Render an original low-poly 3D short in headless Blender."""
import bpy
import math
import json
from mathutils import Vector
from pathlib import Path

OUT = Path("/tmp/automation-lab-pilot/frames")
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

def mat(name, color, metallic=0.0, rough=0.55, emission=0.0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value=(*color,1)
    bs.inputs["Metallic"].default_value=metallic
    bs.inputs["Roughness"].default_value=rough
    if emission:
        if "Emission Color" in bs.inputs:
            bs.inputs["Emission Color"].default_value=(*color,1)
        else:
            bs.inputs["Emission"].default_value=(*color,1)
        bs.inputs["Emission Strength"].default_value=emission
    return m

navy=mat("Midnight navy",(.012,.025,.085),.25)
blue=mat("Electric blue",(.025,.12,.55),.25)
cyan=mat("Cyan glow",(.02,.65,1),.15,.25,2.2)
orange=mat("Warm amber",(.95,.22,.055),.1,.35,.35)
skin=mat("Warm skin",(.72,.39,.24),0,.8)
hair=mat("Deep brown hair",(.035,.018,.025),0,.9)
hoodie=mat("Ochre hoodie",(.42,.19,.075),0,.9)
pants=mat("Dark trousers",(.025,.045,.12),0,.8)
white=mat("Warm white",(.85,.91,1),0,.3,.3)
screen=mat("Monitor glass",(.008,.02,.055),.4,.15)
citymat=mat("Distant buildings",(.018,.035,.11),.1,.8)
floor_mat=mat("Floor",(.018,.025,.055),.15,.45)

def cube(name, loc, scale, material, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o=bpy.context.object; o.name=name
    o.dimensions=scale; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    if bevel:
        mod=o.modifiers.new("Soft stylized edges","BEVEL"); mod.width=bevel; mod.segments=2
        o.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
    return o

def ico(name, loc, scale, material, subdivisions=1):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdivisions, radius=1, location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale; o.data.materials.append(material); return o

def cyl(name, loc, radius, depth, material, vertices=12, rotation=(0,0,0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc, rotation=rotation)
    o=bpy.context.object; o.name=name; o.data.materials.append(material); return o

# Stage and distant city
cube("Stage",(0,0,-.18),(18,14,.35),floor_mat,.12)
for i in range(17):
    x=-8+i; h=2.2+(i*7%5)*.48
    cube("City block",(x,4.7,h/2),(.72,.55,h),citymat,.05)
    for z in range(2,int(h/.45)):
        for side in (-.2,.2):
            cube("Window",(x+side,4.405,z*.43),(.11,.025,.13),cyan,.01)

# Low-poly human character
human_head=ico("Human head",(-2,-.02,2.05),(.57,.5,.62),skin,2)
ico("Hair cap",(-2,.02,2.43),(.58,.5,.28),hair,1)
cube("Hoodie torso",(-2,0,.95),(.95,.62,1.1),hoodie,.18)
for x in (-2.22,-1.78):
    ico("Eye",(x,-.49,2.13),(.075,.035,.085),hair,2)
    bpy.ops.mesh.primitive_torus_add(major_radius=.16,minor_radius=.035,major_segments=12,minor_segments=6,
                                     location=(x,-.525,2.13),rotation=(math.pi/2,0,0))
    bpy.context.object.data.materials.append(blue)
cube("Glasses bridge",(-2,-.535,2.13),(.16,.045,.045),blue,.02)
ico("Nose",(-2,-.54,1.99),(.08,.08,.13),skin,1)
human_arms=[]
for x,ang in ((-2.62,-.22),(-1.38,.22)):
    arm=cube("Human arm",(x,-.02,1.05),(.28,.42,1.0),hoodie,.12); arm.rotation_euler[1]=ang
    human_arms.append(arm)
for x in (-2.25,-1.75):
    cube("Leg",(x,0,.18),(.34,.42,.65),pants,.08)
    cube("Shoe",(x,-.16,-.08),(.4,.62,.2),blue,.08)

# Friendly robot with luminous face and amber chest
cube("Robot torso",(2,0,1.05),(.95,.62,1.2),orange,.13)
robot_head=cube("Robot head",(2,-.04,2.12),(.95,.62,.82),navy,.14)
cube("Robot face screen",(2,-.365,2.15),(.72,.035,.55),screen,.045)
for x in (1.82,2.18): ico("Robot eye",(x,-.405,2.2),(.07,.035,.105),cyan,2)
cube("Robot mouth",(2,-.41,2.02),(.2,.025,.035),white,.01)
ico("Chest emblem",(2,-.34,1.1),(.19,.035,.19),white,2)
for x in (1.72,2.28):
    cyl("Robot leg",(x,0,.25),.14,.55,navy,8)
    cube("Robot foot",(x,-.12,-.03),(.35,.45,.18),blue,.06)
robot_arms=[]
for x in (1.42,2.58):
    arm=cyl("Robot arm",(x,0,1.1),.13,.7,navy,8,rotation=(0,math.pi/2,0))
    robot_arms.append(arm)

# Monitor with original code demonstration
cube("Monitor stand",(0,1.35,.65),(.22,.24,.85),blue,.06)
cube("Monitor base",(0,1.25,.22),(1.25,.5,.12),navy,.05)
cube("Monitor frame",(0,1.35,1.72),(2.65,.2,1.85),navy,.12)
cube("Monitor screen",(0,1.235,1.73),(2.42,.035,1.62),screen,.04)
for i,line in enumerate(("VENTAS B2       100","COSTOS C2        60","=B2-C2           40","DEVOLUCION: TEST","CELDA VACIA: TEST")):
    bpy.ops.object.text_add(location=(-1.05,1.205,2.25-i*.24),rotation=(math.pi/2,0,0))
    t=bpy.context.object; t.name="Spreadsheet audit line"; t.data.body=line; t.data.size=.13
    t.data.extrude=.001; t.data.materials.append(cyan if i in (0,2) else (orange if i==1 else white))
# The intentionally bad result appears as a separate red-orange alert.
bpy.ops.object.text_add(location=(-1.0,1.19,3.0),rotation=(math.pi/2,0,0))
warning=bpy.context.object; warning.name="Funny Excel warning"; warning.data.body="100% GANANCIA?"; warning.data.size=.18
warning.data.extrude=.002; warning.data.materials.append(orange)
warning.scale=(1,1,1)
warning.keyframe_insert(data_path="scale",frame=1)
warning.scale=(1.18,1.18,1.18)
warning.keyframe_insert(data_path="scale",frame=at(4))
warning.scale=(1,1,1)
warning.keyframe_insert(data_path="scale",frame=at(8))

# Warm practical lamp
cyl("Lamp stem",(.2,1.8,2.7),.035,.8,orange,10)
ico("Lamp bulb",(.2,1.8,3.12),(.13,.13,.13),orange,2)
world=bpy.context.scene.world; world.use_nodes=True
world.node_tree.nodes["Background"].inputs[0].default_value=(.012,.02,.07,1)
world.node_tree.nodes["Background"].inputs[1].default_value=.35

def area(name,loc,color,power,size,target):
    bpy.ops.object.light_add(type="AREA",location=loc); l=bpy.context.object; l.name=name
    l.data.energy=power; l.data.color=color; l.data.shape="DISK"; l.data.size=size
    l.rotation_euler=(Vector(target)-l.location).to_track_quat("-Z","Y").to_euler()
area("Blue key",(-4,-5,6),(.18,.35,1),850,5,(0,0,1))
area("Amber rim",(4,2,5),(1,.25,.08),1100,4,(1,0,1))
area("Soft front",(0,-6,3),(.45,.65,1),420,4,(0,0,1))

# Camera coverage: establishing shot, character, monitor, robot, closing shot
bpy.ops.object.empty_add(location=(0,0,1.5)); target=bpy.context.object; target.name="Camera target"
bpy.ops.object.camera_add(location=(0,-13,5.1)); cam=bpy.context.object; cam.data.lens=48
track=cam.constraints.new(type="TRACK_TO"); track.target=target
track.track_axis="TRACK_NEGATIVE_Z"; track.up_axis="UP_Y"
bpy.context.scene.camera=cam
def key_cam(frame,loc,aim,lens):
    cam.location=loc; cam.keyframe_insert(data_path="location",frame=frame)
    target.location=aim; target.keyframe_insert(data_path="location",frame=frame)
    cam.data.lens=lens; cam.data.keyframe_insert(data_path="lens",frame=frame)
timing=json.loads(Path("/tmp/automation-lab-pilot/timing.json").read_text(encoding="utf-8"))
duration_frames=int(timing["frames"])
def at(seconds):
    return max(1,int(round(seconds*scene_fps)))
scene_fps=int(timing["fps"])
# Establishing shot, protagonist reaction, robot boast, spreadsheet reveal, lesson, closing.
duration=duration_frames/scene_fps
key_cam(1,(0,-13,5),(0,0,1.55),48)
key_cam(at(duration*.16),(-3.4,-7.6,3.0),(-2,0,2.0),62)
key_cam(at(duration*.31),(3.0,-7.6,3.0),(2,0,1.95),64)
key_cam(at(duration*.47),(0,-6.8,2.8),(0,1.25,1.8),68)
key_cam(at(duration*.68),(-1.0,-9.0,3.7),(-.5,0,1.8),55)
key_cam(at(duration*.84),(2.5,-8.0,3.0),(2,0,1.95),60)
key_cam(duration_frames,(0,-12,4.5),(0,0,1.5),50)
for frame,angle in ((1,0),(at(duration*.12),.14),(at(duration*.22),-.10),
                     (at(duration*.40),0),(duration_frames,0)):
    human_head.rotation_euler[2]=angle
    human_head.keyframe_insert(data_path="rotation_euler",frame=frame)
for frame,z in ((1,2.12),(at(duration*.30),2.22),(at(duration*.38),2.10),
                (at(duration*.52),2.12),(at(duration*.78),2.20),(duration_frames,2.12)):
    robot_head.location.z=z
    robot_head.keyframe_insert(data_path="location",frame=frame)
for arm in human_arms:
    base=arm.rotation_euler[1]
    for frame,delta in ((1,0),(at(duration*.12),-.18),(at(duration*.23),.10),
                        (at(duration*.40),-.05),(duration_frames,0)):
        arm.rotation_euler[1]=base+delta
        arm.keyframe_insert(data_path="rotation_euler",frame=frame)
for arm in robot_arms:
    for frame,angle in ((1,0),(at(duration*.30),.35),(at(duration*.38),-.25),
                        (at(duration*.55),.22),(duration_frames,0)):
        arm.rotation_euler[2]=angle
        arm.keyframe_insert(data_path="rotation_euler",frame=frame)

scene=bpy.context.scene
scene.render.engine="BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in {i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items} else "BLENDER_EEVEE"
if hasattr(scene,"eevee"): scene.eevee.taa_render_samples=16
scene.render.resolution_x=720; scene.render.resolution_y=1280; scene.render.resolution_percentage=100
scene.render.fps=scene_fps; scene.frame_start=1; scene.frame_end=duration_frames
scene.render.image_settings.file_format="PNG"; scene.render.image_settings.color_mode="RGB"
scene.view_settings.view_transform="Standard"
scene.render.filepath=str(OUT/"frame_")
for obj in (cam,target,human_head,robot_head):
    if obj.animation_data and obj.animation_data.action:
        for fc in obj.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation="BEZIER"
bpy.ops.wm.save_as_mainfile(filepath="/tmp/automation-lab-pilot/pilot.blend")
bpy.ops.render.render(animation=True)

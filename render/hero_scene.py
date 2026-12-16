"""sublumen 메인 첫 화면: 나무 책상 위 노트북, 위에서 들어오는 햇빛, 먼지 낀 공기.
# 텍스처: Poly Haven oak_veneer_01 (CC0) 2k jpg 를 /tmp/assets/ 에 받아두고 Blender(bpy 5.3) 로 실행.
usage: python scene.py OUT.png WIDTH HEIGHT SAMPLES
"""
import sys, math
import bpy
from mathutils import Vector

OUT, W, H, SAMPLES = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
TEX = '/tmp/assets/'

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------- helpers ----------
def mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links

def bsdf_mat(name, color, rough, metal=0.0, spec=0.5, coat=0.0):
    m, n, l = mat(name)
    b = n['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Specular IOR Level'].default_value = spec
    b.inputs['Coat Weight'].default_value = coat
    return m

def box(name, size, loc, bevel=0.0, segs=4, material=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        md = o.modifiers.new('bevel', 'BEVEL')
        md.width = bevel
        md.segments = segs
        md.limit_method = 'NONE'
    if material:
        o.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return o

# ---------- materials ----------
# 나무 책상 (Poly Haven oak_veneer_01, CC0)
wood, n, l = mat('wood')
b = n['Principled BSDF']
tc = n.new('ShaderNodeTexCoord')
mp = n.new('ShaderNodeMapping')
mp.inputs['Scale'].default_value = (0.9, 0.9, 0.9)
mp.inputs['Rotation'].default_value = (0, 0, math.radians(90))
l.new(tc.outputs['Object'], mp.inputs['Vector'])
def img(path, cs):
    t = n.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(path)
    t.image.colorspace_settings.name = cs
    l.new(mp.outputs['Vector'], t.inputs['Vector'])
    return t
d = img(TEX + 'oak_veneer_01_diff_2k.jpg', 'sRGB')
hsv = n.new('ShaderNodeHueSaturation')
hsv.inputs['Value'].default_value = 0.62
hsv.inputs['Saturation'].default_value = 1.15
hsv.inputs['Hue'].default_value = 0.49
l.new(d.outputs['Color'], hsv.inputs['Color'])
l.new(hsv.outputs['Color'], b.inputs['Base Color'])
r = img(TEX + 'oak_veneer_01_rough_2k.jpg', 'Non-Color')
rr = n.new('ShaderNodeMapRange')
rr.inputs['To Min'].default_value = 0.28
rr.inputs['To Max'].default_value = 0.55
l.new(r.outputs['Color'], rr.inputs['Value'])
l.new(rr.outputs['Result'], b.inputs['Roughness'])
nm = img(TEX + 'oak_veneer_01_nor_gl_2k.jpg', 'Non-Color')
nmap = n.new('ShaderNodeNormalMap')
nmap.inputs['Strength'].default_value = 0.6
l.new(nm.outputs['Color'], nmap.inputs['Color'])
l.new(nmap.outputs['Normal'], b.inputs['Normal'])
b.inputs['Coat Weight'].default_value = 0.25
b.inputs['Coat Roughness'].default_value = 0.2

alu = bsdf_mat('alu', (0.11, 0.11, 0.12), 0.32, metal=1.0)
alu_dark = bsdf_mat('alu_dark', (0.07, 0.07, 0.075), 0.38, metal=1.0)
keycap = bsdf_mat('keycap', (0.012, 0.012, 0.013), 0.55, spec=0.3)
well = bsdf_mat('well', (0.02, 0.02, 0.022), 0.5)
glass = bsdf_mat('bezel', (0.004, 0.004, 0.004), 0.06, spec=0.6, coat=1.0)
rubber = bsdf_mat('rubber', (0.01, 0.01, 0.01), 0.7)

screen, n, l = mat('screen')
b = n['Principled BSDF']
b.inputs['Base Color'].default_value = (1, 1, 1, 1)
b.inputs['Roughness'].default_value = 0.08
b.inputs['Emission Color'].default_value = (0.97, 0.98, 1.0, 1)
b.inputs['Emission Strength'].default_value = 5.5
b.inputs['Coat Weight'].default_value = 1.0

# ---------- desk ----------
DESK_T = 0.035
box('desk', (2.2, 1.1, DESK_T), (0, 0.05, -DESK_T / 2), bevel=0.004, segs=3, material=wood)

# ---------- laptop (얇은 알루미늄 14인치급) ----------
LW, LD, LT = 0.312, 0.221, 0.0085   # base width/depth/thickness
lap = bpy.data.objects.new('laptop', None)
scene.collection.objects.link(lap)

parts = []
base = box('base', (LW, LD, LT), (0, 0, LT / 2 + 0.0015), bevel=0.0035, segs=5, material=alu)
parts.append(base)
for fx in (-1, 1):
    for fy in (-1, 1):
        parts.append(box('foot', (0.03, 0.006, 0.0015), (fx * 0.12, fy * 0.085, 0.00075), bevel=0.0007, material=rubber))
# keyboard well + keys
kw = box('kwell', (0.272, 0.108, 0.0012), (0, 0.042, LT + 0.0015 - 0.0004), bevel=0.0008, material=well)
parts.append(kw)
rows = [14, 14, 13, 12, 11]
key = 0.0168
gap = 0.0026
y0 = 0.042 + 2 * (key + gap) - 0.004
for ri, count in enumerate(rows):
    y = y0 - ri * (key + gap)
    total = 0.262
    kwid = (total - (count - 1) * gap) / count
    for ci in range(count):
        x = -total / 2 + kwid / 2 + ci * (kwid + gap)
        parts.append(box('key', (kwid, key, 0.0016), (x, y, LT + 0.0015 + 0.0002), bevel=0.0012, segs=3, material=keycap))
# function row (thin)
for ci in range(14):
    kwid = (0.262 - 13 * gap) / 14
    x = -0.131 + kwid / 2 + ci * (kwid + gap)
    parts.append(box('fkey', (kwid, 0.009, 0.0014), (x, y0 + key / 2 + gap + 0.0045, LT + 0.0015 + 0.0002), bevel=0.001, segs=3, material=keycap))
# spacebar row
sy = y0 - 5 * (key + gap)
parts.append(box('space', (0.11, key, 0.0016), (0, sy, LT + 0.0017), bevel=0.0012, segs=3, material=keycap))
for x in (-0.11, -0.085, 0.085, 0.11):
    parts.append(box('mod', (0.021, key, 0.0016), (x, sy, LT + 0.0017), bevel=0.0012, segs=3, material=keycap))
# trackpad
parts.append(box('pad', (0.125, 0.075, 0.0003), (0, -0.064, LT + 0.0015), bevel=0.0025, segs=4, material=alu_dark))

for p in parts:
    p.parent = lap

# lid: hinge at back edge, opened ~112°
hinge = bpy.data.objects.new('hinge', None)
scene.collection.objects.link(hinge)
hinge.parent = lap
hinge.location = (0, LD / 2 - 0.004, LT + 0.0015)
LH, LIDT = 0.214, 0.0055
lid_parts = []
lid_parts.append(box('lid', (LW, LH, LIDT), (0, LH / 2, -LIDT / 2), bevel=0.0028, segs=5, material=alu))
lid_parts.append(box('bezel', (LW - 0.003, LH - 0.003, 0.0008), (0, LH / 2, 0.0003), bevel=0.002, segs=3, material=glass))
lid_parts.append(box('screen', (LW - 0.016, LH - 0.026, 0.0004), (0, LH / 2 + 0.003, 0.0008), material=screen))
for p in lid_parts:
    p.parent = hinge
# 화면이 +Z를 보는 덮개를 X축으로 세운다 (112° 열림 = 수직에서 22° 뒤로)
hinge.rotation_euler = (math.radians(68), 0, 0)

lap.location = (0.16, 0.12, 0)
lap.rotation_euler = (0, 0, math.radians(38))

# ---------- haze (volume box) ----------
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.3, 0.9))
vol = bpy.context.object
vol.name = 'haze'
vol.scale = (6, 6, 2.2)
vm, n, l = mat('haze')
n.remove(n['Principled BSDF'])
out = n['Material Output']
vs = n.new('ShaderNodeVolumePrincipled')
vs.inputs['Color'].default_value = (1.0, 0.97, 0.92, 1)
vs.inputs['Density'].default_value = 0.14
vs.inputs['Anisotropy'].default_value = 0.55
# 높이 올라갈수록 먼지를 옅게 해서 빛줄기 윗부분이 자연스럽게 사라지게 한다.
geo = n.new('ShaderNodeNewGeometry')
sep = n.new('ShaderNodeSeparateXYZ')
fade = n.new('ShaderNodeMapRange')
fade.inputs['From Min'].default_value = 0.5
fade.inputs['From Max'].default_value = 1.7
fade.inputs['To Min'].default_value = 0.14
fade.inputs['To Max'].default_value = 0.0
fade.interpolation_type = 'SMOOTHSTEP'
l.new(geo.outputs['Position'], sep.inputs['Vector'])
l.new(sep.outputs['Z'], fade.inputs['Value'])
l.new(fade.outputs['Result'], vs.inputs['Density'])
l.new(vs.outputs['Volume'], out.inputs['Volume'])
vol.data.materials.append(vm)

# ---------- light ----------
# 햇빛: 매우 살짝 노란 sun + 창문 구멍만 뚫린 가림막으로 빛 기둥을 만든다.
bpy.ops.object.light_add(type='SUN', location=(0, 0, 3))
sun = bpy.context.object
sun.data.energy = 20.0
sun.data.color = (1.0, 0.93, 0.80)
sun.data.angle = math.radians(1.2)
sun_dir = Vector((0.10, -0.38, -1.0)).normalized()   # 빛이 진행하는 방향
sun.rotation_euler = sun_dir.to_track_quat('-Z', 'Y').to_euler()

# 가림막(천장) z=1.9, 창 구멍
CEIL = 1.95
hole_c = Vector((-0.17, 0.12, 0)) - sun_dir * (CEIL / -sun_dir.z)  # 구멍 중심: 빛이 책상 (0.12,0)에 닿도록
hole_c.z = CEIL
HW, HD = 0.26, 0.30
big = 8
for (cx, cy, sx, sy) in [
    (hole_c.x - HW / 2 - big / 2, hole_c.y, big, big * 2),
    (hole_c.x + HW / 2 + big / 2, hole_c.y, big, big * 2),
    (hole_c.x, hole_c.y - HD / 2 - big / 2, HW, big),
    (hole_c.x, hole_c.y + HD / 2 + big / 2, HW, big),
]:
    bpy.ops.mesh.primitive_plane_add(size=1, location=(cx, cy, CEIL))
    o = bpy.context.object
    o.scale = (sx, sy, 1)
    o.visible_camera = False
    o.data.materials.append(bsdf_mat('occ', (0, 0, 0), 1.0))
# 창살 하나 (빛줄기에 결을 준다)
bpy.ops.mesh.primitive_cube_add(size=1, location=(hole_c.x, hole_c.y + 0.03, CEIL))
o = bpy.context.object
o.scale = (HW, 0.035, 0.02)
o.visible_camera = False

# world: 아주 어두운 실내 반사광
world = bpy.data.worlds.new('w')
scene.world = world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.006, 0.0055, 0.005, 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0

# ---------- camera ----------
bpy.ops.object.camera_add(location=(-0.02, -0.27, 0.045) if W >= H else (-0.02, -0.36, 0.05))
cam = bpy.context.object
scene.camera = cam
cam.data.lens = 26 if W >= H else 17
cam.data.sensor_width = 36
target = Vector((-0.16, 0.40, 0.16)) if W >= H else Vector((-0.03, 0.40, 0.24))
cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.dof.use_dof = True
cam.data.dof.focus_distance = (Vector((0.16, 0.12, 0.1)) - cam.location).length
cam.data.dof.aperture_fstop = 4.0

# ---------- render ----------
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.cycles.volume_bounces = 1
scene.cycles.max_bounces = 6
scene.cycles.volume_step_rate = 4.0
scene.render.resolution_x = W
scene.render.resolution_y = H
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.view_settings.exposure = 0.3
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print('done', OUT)

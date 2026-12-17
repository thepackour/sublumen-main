"""sublumen 메인 장면: 나무 책상 위 노트북, 공책, 왼쪽 벽의 게시판, 위에서 들어오는 햇빛, 먼지 낀 공기.

텍스처: Poly Haven oak_veneer_01 (CC0) 2k jpg 를 TEX 폴더에 받아두고 Blender(bpy 5.3) 로 실행.

usage:
  python scene.py still OUT.png W H SAMPLES [hero|laptop|board|notebook]   # 정지 화면
  python scene.py clip NAME OUTDIR W H SAMPLES                             # 연출 영상 프레임 (laptop|notebook|board)
  python scene.py hit OUT.json W H                                         # 마우스 영역(화면 좌표 다각형)
"""
import sys, math, json, os
import bpy
from mathutils import Vector, Quaternion, Euler
from bpy_extras.object_utils import world_to_camera_view

MODE = sys.argv[1]
ARGS = sys.argv[2:]
if MODE == 'still':
    OUT, W, H, SAMPLES = ARGS[0], int(ARGS[1]), int(ARGS[2]), int(ARGS[3])
    SHOT = ARGS[4] if len(ARGS) > 4 else 'hero'
elif MODE == 'clip':
    SHOT, OUT, W, H, SAMPLES = ARGS[0], ARGS[1], int(ARGS[2]), int(ARGS[3]), int(ARGS[4])
elif MODE == 'hit':
    OUT, W, H, SAMPLES, SHOT = ARGS[0], int(ARGS[1]), int(ARGS[2]), 1, 'hero'
TEX = os.environ.get('TEX', '/tmp/assets/')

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


import random
random.seed(7)

def empty(name, parent=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    scene.collection.objects.link(e)
    e.parent = parent
    e.location = loc
    return e

# ---------- 공책 (책상 왼쪽, 빛 기둥 가장자리) ----------
paper = bsdf_mat('paper', (0.93, 0.91, 0.86), 0.75, spec=0.3)
NB_COVERS = [(0.38, 0.25, 0.13), (0.025, 0.035, 0.06), (0.012, 0.012, 0.012)]
NB_W, NB_D = 0.148, 0.21
notebooks = []
stack = empty('nb_stack', loc=(-0.15, 0.17, 0))
stack.rotation_euler = (0, 0, math.radians(-14))
zc = 0.0
for i, col in enumerate(NB_COVERS):
    cover = bsdf_mat(f'cover{i}', col, 0.62, spec=0.35)
    T = 0.011 if i < 2 else 0.008
    root = empty(f'nb{i}', parent=stack, loc=(random.uniform(-0.01, 0.01), random.uniform(-0.01, 0.01), zc))
    root.rotation_euler = (0, 0, math.radians(random.uniform(-12, 12)))
    root.location.x += random.uniform(-0.012, 0.012)
    CT = 0.0007
    box('nb_back', (NB_W, NB_D, CT), (0, 0, CT / 2), bevel=0.0003, segs=2, material=cover).parent = root
    box('nb_pages', (NB_W - 0.003, NB_D - 0.003, T - 2 * CT), (0.001, 0, CT + (T - 2 * CT) / 2), bevel=0.0015, segs=3, material=paper).parent = root
    box('nb_spine', (0.003, NB_D, T), (-NB_W / 2 + 0.0015, 0, T / 2), bevel=0.0012, segs=3, material=cover).parent = root
    # 앞표지: 왼쪽 등(spine)을 축으로 열린다
    piv = empty(f'nb{i}_cover', parent=root, loc=(-NB_W / 2, 0, T - CT / 2))
    box('nb_front', (NB_W, NB_D, CT), (NB_W / 2, 0, 0), bevel=0.0003, segs=2, material=cover).parent = piv
    box('nb_inner', (NB_W - 0.004, NB_D - 0.006, 0.0002), (NB_W / 2 + 0.0015, 0, -CT / 2 - 0.0004), material=paper).parent = piv
    # 고무 밴드
    if i < len(NB_COVERS) - 1:
        box('nb_band', (0.004, NB_D + 0.001, T + 0.0006), (NB_W / 2 - 0.02, 0, T / 2), material=rubber).parent = root
    notebooks.append((root, piv, T))
    zc += T + 0.0002

# ---------- 왼쪽 벽과 게시판 ----------
WALL_X = -0.66
wallm, n, l = mat('wall')
b = n['Principled BSDF']
noise = n.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 60
bump = n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.08
l.new(noise.outputs['Fac'], bump.inputs['Height']); l.new(bump.outputs['Normal'], b.inputs['Normal'])
b.inputs['Base Color'].default_value = (0.20, 0.19, 0.18, 1)
b.inputs['Roughness'].default_value = 0.9
bpy.ops.mesh.primitive_plane_add(size=1, location=(WALL_X, 0.0, 0.8))
wall = bpy.context.object
wall.scale = (3.0, 1.6, 1)
wall.rotation_euler = (0, math.radians(90), 0)
wall.data.materials.append(wallm)

# 코르크 (절차적 텍스처)
cork, n, l = mat('cork')
b = n['Principled BSDF']
v = n.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 900
nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 300; nz.inputs['Detail'].default_value = 8
mix = n.new('ShaderNodeMix'); mix.data_type = 'FLOAT'; mix.inputs['Factor'].default_value = 0.5
l.new(v.outputs['Distance'], mix.inputs['A']); l.new(nz.outputs['Fac'], mix.inputs['B'])
ramp = n.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position = 0.25; ramp.color_ramp.elements[0].color = (0.18, 0.09, 0.035, 1)
ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = (0.55, 0.34, 0.17, 1)
l.new(mix.outputs['Result'], ramp.inputs['Fac']); l.new(ramp.outputs['Color'], b.inputs['Base Color'])
bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35
l.new(mix.outputs['Result'], bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
b.inputs['Roughness'].default_value = 0.85
frame_m = bsdf_mat('frame', (0.16, 0.10, 0.06), 0.5)

BOARD_C = Vector((WALL_X + 0.012, -0.12, 0.46))
BW, BH = 0.92, 0.62
board = empty('board', loc=BOARD_C)
board.rotation_euler = (math.radians(90), 0, math.radians(90))   # 로컬 +Z 가 +X(방 안쪽)를 본다
box('cork', (BW, BH, 0.012), (0, 0, 0), material=cork).parent = board
for (sx, sy, x, y) in [(BW + 0.04, 0.02, 0, BH / 2 + 0.01), (BW + 0.04, 0.02, 0, -BH / 2 - 0.01),
                       (0.02, BH, BW / 2 + 0.01, 0), (0.02, BH, -BW / 2 - 0.01, 0)]:
    box('bframe', (sx, sy, 0.02), (x, y, 0.004), bevel=0.003, segs=3, material=frame_m).parent = board

# 종이들: 너저분하게, 핀으로 고정
ink, n, l = mat('ruled')
b = n['Principled BSDF']
tc2 = n.new('ShaderNodeTexCoord')
wv = n.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Y'
wv.inputs['Scale'].default_value = 9; wv.inputs['Distortion'].default_value = 0.0
rp = n.new('ShaderNodeValToRGB')
rp.color_ramp.elements[0].position = 0.0; rp.color_ramp.elements[0].color = (0.45, 0.5, 0.62, 1)
rp.color_ramp.elements[1].position = 0.08; rp.color_ramp.elements[1].color = (0.88, 0.86, 0.80, 1)
l.new(tc2.outputs['Object'], wv.inputs['Vector']); l.new(wv.outputs['Fac'], rp.inputs['Fac'])
l.new(rp.outputs['Color'], b.inputs['Base Color'])
b.inputs['Roughness'].default_value = 0.8
yellow = bsdf_mat('yellow', (0.92, 0.80, 0.35), 0.7)
kraft = bsdf_mat('kraft', (0.55, 0.42, 0.28), 0.8)
white = bsdf_mat('white', (0.9, 0.9, 0.88), 0.7)

# 무광 인화 사진: 흰 테두리 + 노을 풍경처럼 보이는 그라데이션 (광택 없음)
photo, n, l = mat('photo')
b = n['Principled BSDF']
tc3 = n.new('ShaderNodeTexCoord')
sep3 = n.new('ShaderNodeSeparateXYZ')
l.new(tc3.outputs['Generated'], sep3.inputs['Vector'])
pr = n.new('ShaderNodeValToRGB')
els = pr.color_ramp.elements
els[0].position = 0.0; els[0].color = (0.05, 0.05, 0.06, 1)
els[1].position = 0.38; els[1].color = (0.16, 0.11, 0.08, 1)
e = els.new(0.42); e.color = (0.75, 0.42, 0.20, 1)
e = els.new(0.70); e.color = (0.55, 0.45, 0.50, 1)
e = els.new(1.0); e.color = (0.30, 0.36, 0.48, 1)
nz3 = n.new('ShaderNodeTexNoise'); nz3.inputs['Scale'].default_value = 6
mx3 = n.new('ShaderNodeMath'); mx3.operation = 'MULTIPLY_ADD'
mx3.inputs[1].default_value = 0.06
l.new(nz3.outputs['Fac'], mx3.inputs[0]); l.new(sep3.outputs['Y'], mx3.inputs[2])
l.new(mx3.outputs['Value'], pr.inputs['Fac'])
l.new(pr.outputs['Color'], b.inputs['Base Color'])
b.inputs['Roughness'].default_value = 0.62
b.inputs['Specular IOR Level'].default_value = 0.3

pin_cols = [(0.6, 0.05, 0.04), (0.05, 0.2, 0.55), (0.8, 0.65, 0.1), (0.9, 0.9, 0.9), (0.1, 0.45, 0.2)]
pin_mats = [bsdf_mat(f'pin{i}', c, 0.25, coat=0.8) for i, c in enumerate(pin_cols)]
layer = [0]

def sheet(name, w, h, x, y, rot, m, pins=((0.0, 0.42),), pin_col=None):
    """게시판에 종이 한 장. pins: 종이 크기 기준 상대 위치 (0,0 가운데)."""
    layer[0] += 1
    z = 0.0065 + layer[0] * 0.0007
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=8, y_subdivisions=8, size=1, location=(x, y, z))
    pp = bpy.context.object
    pp.name = name
    pp.scale = (w, h, 1)
    pp.rotation_euler = (0, 0, math.radians(rot))
    pp.parent = board
    pp.modifiers.new('solid', 'SOLIDIFY').thickness = 0.0002
    pp.data.materials.append(m)
    bpy.ops.object.shade_flat()
    c, s_ = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for (u, v) in pins:
        px = x + (u * w) * c - (v * h) * s_
        py = y + (u * w) * s_ + (v * h) * c
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0055, location=(px, py, z + 0.003), segments=16, ring_count=8)
        pin = bpy.context.object; pin.scale = (1, 1, 0.75); pin.parent = board
        pin.data.materials.append(pin_col or random.choice(pin_mats))
        bpy.ops.object.shade_smooth()
    return pp

# 장식 종이 (뒤에 깔리는 것부터)
sheet('deco', 0.13, 0.10, -0.36, 0.20, 6, kraft)
sheet('deco', 0.09, 0.09, -0.17, 0.235, -8, yellow)
sheet('deco', 0.10, 0.075, 0.05, 0.245, 3, white, pins=((-0.3, 0.38), (0.3, 0.38)))
sheet('deco', 0.076, 0.076, 0.19, 0.225, 10, yellow)
sheet('deco', 0.13, 0.09, 0.37, 0.215, -5, white)
sheet('deco', 0.09, 0.12, 0.43, -0.20, 4, kraft)
sheet('deco', 0.076, 0.076, -0.43, -0.22, -9, yellow)
sheet('deco', 0.10, 0.07, 0.14, -0.27, -4, white)
# 사진: 흰 테두리 위에 인화면, 핀은 위쪽 하나
sheet('photo_border', 0.105, 0.13, -0.075, 0.175, -4, white, pins=((0.0, 0.43),), pin_col=pin_mats[3])
layer[0] += 1
bpy.ops.mesh.primitive_plane_add(size=1, location=(-0.075, 0.172, 0.0065 + layer[0] * 0.0007))
ph = bpy.context.object; ph.scale = (0.091, 0.105, 1); ph.rotation_euler = (0, 0, math.radians(-4)); ph.parent = board
ph.data.materials.append(photo)

# 주제 종이 3장 (줄 공책 낱장). 이름은 프론트의 주제 키와 같다.
# 주제 종이 밑에 깔린 것들
sheet('deco', 0.15, 0.11, -0.16, -0.17, 14, white, pins=())
sheet('deco', 0.12, 0.16, 0.16, 0.06, -11, kraft, pins=((0.3, 0.42),))
sheet('deco', 0.10, 0.10, 0.40, 0.06, 15, yellow)
sheet('deco', 0.14, 0.10, -0.40, -0.02, -13, white, pins=((-0.35, 0.4),))
TOPIC_SHEETS = [
    ('topic_monologue', -0.255, -0.035, -6.0),
    ('topic_diary', 0.01, -0.075, 3.5),
    ('topic_society', 0.275, -0.025, -4.5),
]
TOPIC_W, TOPIC_H = 0.175, 0.235
for name, x, y, rot in TOPIC_SHEETS:
    sheet(name, TOPIC_W, TOPIC_H, x, y, rot, ink, pins=((0.0, 0.45),))
# 주제 종이 모서리를 살짝 덮는 것들 (글씨 자리는 비운다)
sheet('deco', 0.07, 0.07, -0.135, 0.075, 18, yellow, pins=((0.0, 0.3),))
sheet('deco', 0.09, 0.06, 0.135, -0.19, -14, white, pins=((0.3, 0.3),))
sheet('deco', 0.06, 0.06, 0.37, 0.09, -20, yellow, pins=((0.0, 0.3),))

# 게시판을 비추는 아주 약한 빛 (창에서 튄 빛)
bpy.ops.object.light_add(type='SPOT', location=(0.15, -0.35, 0.95))
fill = bpy.context.object
fill.data.energy = 14
fill.data.spot_size = math.radians(55)
fill.data.spot_blend = 0.8
fill.data.shadow_soft_size = 0.25
fill.data.color = (1.0, 0.9, 0.78)
fill.rotation_euler = (BOARD_C - fill.location).to_track_quat('-Z', 'Y').to_euler()

# ---------- 카메라 ----------
bpy.ops.object.camera_add()
cam = bpy.context.object
scene.camera = cam
cam.data.sensor_width = 36
cam.data.dof.use_dof = True
cam.data.dof.aperture_fstop = 4.0
cam.rotation_mode = 'QUATERNION'

def aim(pos, target):
    return (Vector(target) - Vector(pos)).to_track_quat('-Z', 'Y')

def pose_hero():
    if W >= H:
        pos, tgt, lens = (-0.02, -0.27, 0.045), (-0.16, 0.40, 0.16), 26
    else:
        pos, tgt, lens = (-0.02, -0.36, 0.05), (-0.03, 0.40, 0.24), 17
    return Vector(pos), aim(pos, tgt), lens, (Vector((0.16, 0.12, 0.1)) - Vector(pos)).length

bpy.context.view_layer.update()
scr = bpy.data.objects['screen']
_dg = bpy.context.evaluated_depsgraph_get()
_mw = scr.evaluated_get(_dg).matrix_world.copy()
scr_c = sum((_mw @ v.co for v in scr.data.vertices), Vector()) / len(scr.data.vertices)
scr_n = (_mw.to_quaternion() @ Vector((0, 0, 1))).normalized()
scr_up = (_mw.to_quaternion() @ Vector((0, 1, 0))).normalized()

def pose_laptop():
    d = 0.30 if W >= H else 0.52
    pos = scr_c + scr_n * d
    q = scr_up.copy()
    rot = (scr_c - pos).to_track_quat('-Z', 'Y')
    return pos, rot, 26, d

def pose_board():
    pos = Vector((0.20, -0.14, 0.34)) if W >= H else Vector((0.45, -0.12, 0.36))
    tgt = BOARD_C + Vector((0, 0, 0.0))
    return pos, aim(pos, tgt), 24 if W >= H else 20, (tgt - pos).length

def apply(p):
    pos, rot, lens, focus = p
    cam.location = pos
    cam.rotation_quaternion = rot
    cam.data.lens = lens
    cam.data.dof.focus_distance = focus

def key_cam(frame, p):
    apply(p)
    cam.keyframe_insert('location', frame=frame)
    cam.keyframe_insert('rotation_quaternion', frame=frame)
    cam.data.keyframe_insert('lens', frame=frame)
    cam.data.dof.keyframe_insert('focus_distance', frame=frame)

def ease_all():
    for o in (cam, cam.data, cam.data.dof if hasattr(cam.data.dof, 'animation_data') else None):
        pass
    for ad in (cam.animation_data, cam.data.animation_data):
        if not ad or not ad.action:
            continue
        for fc in ad.action.fcurves if hasattr(ad.action, 'fcurves') else []:
            for kp in fc.keyframe_points:
                kp.interpolation = 'BEZIER'
                kp.easing = 'AUTO'

def yaw_pitch(q):
    f = q @ Vector((0, 0, -1))
    return math.atan2(f.x, f.y), math.asin(max(-1, min(1, f.z)))

def from_yaw_pitch(yaw, pitch):
    f = Vector((math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
    return f.to_track_quat('-Z', 'Y')

def move_cam(f0, f1, p0, p1, lift=0.0):
    """머리를 돌리듯 yaw/pitch 를 부드럽게 보간해서 프레임마다 키를 넣는다."""
    y0, a0 = yaw_pitch(p0[1]); y1, a1 = yaw_pitch(p1[1])
    if y1 - y0 > math.pi: y1 -= 2 * math.pi
    if y0 - y1 > math.pi: y1 += 2 * math.pi
    for f in range(f0, f1 + 1):
        t = (f - f0) / (f1 - f0)
        e = t * t * t * (t * (6 * t - 15) + 10)
        pos = p0[0].lerp(p1[0], e) + Vector((0, 0, lift * math.sin(math.pi * e)))
        key_cam(f, (pos, from_yaw_pitch(y0 + (y1 - y0) * e, a0 + (a1 - a0) * e), p0[2] + (p1[2] - p0[2]) * e, p0[3] + (p1[3] - p0[3]) * e))

SHOTS = {'hero': pose_hero, 'laptop': pose_laptop, 'board': pose_board}

# ---------- 렌더 설정 ----------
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
scene.render.fps = 24

if MODE == 'still':
    if SHOT == 'notebook':
        apply(pose_hero())
    else:
        apply(SHOTS[SHOT]())
    scene.render.filepath = OUT
    bpy.ops.render.render(write_still=True)

elif MODE == 'hit':
    apply(pose_hero())
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    def hull(objs):
        pts = []
        for o in objs:
            ev = o.evaluated_get(dg)
            me = ev.to_mesh()
            for vtx in me.vertices:
                c = world_to_camera_view(scene, cam, o.matrix_world @ vtx.co)
                if c.z > 0:
                    pts.append((round(c.x, 4), round(1 - c.y, 4)))
            ev.to_mesh_clear()
        pts = sorted(set(pts))
        if len(pts) < 3:
            return pts
        def cross(o, a, b):
            return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
        lo, up = [], []
        for p in pts:
            while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0: lo.pop()
            lo.append(p)
        for p in reversed(pts):
            while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0: up.pop()
            up.append(p)
        return lo[:-1] + up[:-1]
    def descendants(root):
        out = []
        for o in bpy.data.objects:
            p = o.parent
            while p:
                if p == root:
                    if o.type == 'MESH': out.append(o)
                    break
                p = p.parent
        return out
    res = {
        'laptop': hull(descendants(bpy.data.objects['laptop'])),
        'notebook': hull(descendants(stack)),
        'aspect': W / H,
    }
    # 게시판 화면에서 주제 종이 네 모서리 (왼위, 오위, 오아래, 왼아래) 이미지 좌표
    apply(pose_board())
    bpy.context.view_layer.update()
    topics = {}
    for name, *_ in TOPIC_SHEETS:
        o = bpy.data.objects[name]
        q = []
        for (u, v) in [(-0.5, 0.5), (0.5, 0.5), (0.5, -0.5), (-0.5, -0.5)]:
            c = world_to_camera_view(scene, cam, o.matrix_world @ Vector((u, v, 0.0003)))
            q.append((round(c.x, 4), round(1 - c.y, 4)))
        topics[name.replace('topic_', '')] = q
    res['board'] = topics
    json.dump(res, open(OUT, 'w'))
    print(json.dumps(res)[:300])

elif MODE == 'clip':
    os.makedirs(OUT, exist_ok=True)
    scene.render.filepath = os.path.join(OUT, 'f_')
    if SHOT == 'laptop':
        # 노트북 정면으로 다가가 화면을 마주본다 (약 1.4초)
        scene.frame_start, scene.frame_end = 1, 34
        move_cam(1, 34, pose_hero(), pose_laptop())
    elif SHOT == 'board':
        # 고개를 왼쪽으로 돌려 게시판을 본다 (약 1.5초)
        scene.frame_start, scene.frame_end = 1, 36
        move_cam(1, 36, pose_hero(), pose_board(), lift=0.02)
    elif SHOT == 'notebook':
        # 맨 위 공책을 빛 기둥 안에서 들어 올리고, 카메라가 내려다보며 다가가면 공책이 펼쳐진다 (2초)
        scene.frame_start, scene.frame_end = 1, 48
        h = pose_hero()
        root, piv, T = notebooks[-1]
        bpy.context.view_layer.update()
        mw = root.matrix_world.copy()
        root.parent = None
        root.matrix_world = mw
        root.rotation_mode = 'QUATERNION'
        for f in (1, 5):
            root.keyframe_insert('location', frame=f)
            root.keyframe_insert('rotation_quaternion', frame=f)
        # 빛 기둥 속, 책상 위 11cm. 윗면이 위쪽 앞(카메라 쪽)을 보도록 기울인다.
        nrm = Vector((0.0, -0.55, 0.83)).normalized()
        q_end = nrm.to_track_quat('Z', 'Y')
        c_end = Vector((-0.18, 0.16, 0.11))
        root.location = mw.translation.lerp(c_end, 0.5) + Vector((0, 0, 0.05))
        root.keyframe_insert('location', frame=16)
        root.location = c_end
        root.rotation_quaternion = q_end
        root.keyframe_insert('location', frame=30)
        root.keyframe_insert('rotation_quaternion', frame=30)
        bpy.context.view_layer.update()
        spine = root.matrix_world @ Vector((-NB_W / 2, 0, T))
        d = 0.30 if W >= H else 0.46
        cpos = spine + nrm * d
        p_end = (cpos, (spine - cpos).to_track_quat('-Z', 'Y'), 26 if W >= H else 22, d)
        cam.animation_data_clear(); cam.data.animation_data_clear()
        move_cam(1, 40, h, p_end)
        move_cam(40, 48, p_end, (cpos + (spine - cpos) * 0.08, p_end[1], p_end[2], d * 0.92))
        piv.rotation_mode = 'XYZ'
        piv.rotation_euler = (0, 0, 0)
        piv.keyframe_insert('rotation_euler', frame=26)
        piv.rotation_euler = (0, math.radians(-178), 0)
        piv.keyframe_insert('rotation_euler', frame=42)
    # CLIP_END=12 처럼 주면 앞부분만 다시 렌더한다 (뒷부분은 예전 프레임을 재사용할 때)
    if os.environ.get('CLIP_END'):
        scene.frame_end = min(scene.frame_end, int(os.environ['CLIP_END']))
    bpy.ops.render.render(animation=True)
print('done', MODE, OUT)

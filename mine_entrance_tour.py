import bpy, math, random
from mathutils import Vector

random.seed(7)
# Clear the scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)

scene = bpy.context.scene
scene.render.fps = 24
scene.frame_start, scene.frame_end = 1, 192   # 8 seconds

def mat(name, color, rough=0.9, metal=0.0, glow=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if glow and "Emission Color" in b.inputs:
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = glow
    return m

rock  = mat("Rock",  (0.13, 0.10, 0.08))
rock2 = mat("Rock2", (0.22, 0.17, 0.12))
dirt  = mat("Dirt",  (0.16, 0.09, 0.04))
wood  = mat("Wood",  (0.20, 0.09, 0.03), 0.75)
iron  = mat("Iron",  (0.18, 0.18, 0.20), 0.4, 0.9)
black = mat("Dark",  (0.008, 0.006, 0.005), 1.0)
gold  = mat("Gold",  (1.0, 0.62, 0.08), 0.3, 1.0)
flame = mat("Flame", (1.0, 0.45, 0.08), glow=8)

def finish(o, m, name):
    o.name = name
    o.data.materials.append(m)
    return o

def box(name, loc, size, m, rot=(0,0,0), bevel=0.04):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        o.modifiers.new("Bevel", "BEVEL").width = bevel
    return finish(o, m, name)

def boulder(loc, r, m):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r, location=loc)
    o = bpy.context.object
    for v in o.data.vertices:
        v.co *= random.uniform(0.75, 1.2)
    o.rotation_euler = [random.uniform(0, 6.28) for _ in range(3)]
    return finish(o, m, "Boulder")

# Ground
box("Ground", (0, 0, -0.3), (40, 40, 0.5), dirt, bevel=0)

# Mountain with a flat cut face for the entrance
strata = [mat("Strata%d" % i, c) for i, c in enumerate(
    [(0.12, 0.09, 0.07), (0.23, 0.16, 0.10), (0.16, 0.13, 0.11)])]
grass = mat("Grass", (0.04, 0.09, 0.02))

xs = ([-14 + i*(11.8/16) for i in range(16)] +
      [-2.2 + i*(4.4/6) for i in range(7)] +
      [2.2 + i*(11.8/16) for i in range(1, 17)])
LOW, UP, BACK = 6, 8, 14
verts = []
for x in xs:
    fall = max(0.0, math.cos(x/14*math.pi/2))
    top = 4.6 + 4.5*fall + random.uniform(-0.3, 0.3)
    col = [(3.75*j/LOW) for j in range(LOW+1)]
    col += [3.75 + (top-3.75)*j/UP for j in range(1, UP+1)]
    for z in col:
        verts.append((x, 0.65 + random.uniform(-0.25, 0.3), z))
    for j in range(1, BACK+1):
        t = j/BACK
        z = top*(1-t) + 7*math.sin(math.pi*t)*fall
        if j < BACK:
            z += random.uniform(-0.45, 0.45)
        verts.append((x, 0.65 + 18*t, z))

n = LOW + UP + BACK + 1
faces, kinds = [], []
for i in range(len(xs)-1):
    for j in range(n-1):
        if j < LOW and xs[i] >= -2.21 and xs[i+1] <= 2.21:
            continue                      # the doorway
        a, b = i*n + j, (i+1)*n + j
        faces.append((a, b, b+1, a+1))
        if j >= LOW + UP:
            kinds.append(3)               # grassy slope
        else:
            kinds.append((j//2 + (i//7) % 2) % 3)   # rock layers

mesh = bpy.data.meshes.new("Mountain")
mesh.from_pydata(verts, [], faces)
for m in strata + [grass]:
    mesh.materials.append(m)
for p, k in zip(mesh.polygons, kinds):
    p.material_index = k
scene.collection.objects.link(bpy.data.objects.new("Mountain", mesh))

# Broken rock left at the foot of the cut
for _ in range(90):
    x = random.choice([-1, 1]) * random.uniform(2.7, 10)
    boulder((x, random.uniform(-0.3, 0.5), random.uniform(0, 0.3)),
            random.uniform(0.2, 0.7), random.choice([rock, rock2]))

# Tunnel interior
for s in (-1, 1):
    box("TunnelWall", (s*2.3, 4, 1.8), (0.5, 8, 3.8), rock)
box("TunnelRoof", (0, 4, 3.9), (5.1, 8, 0.6), rock)
box("TunnelBack", (0, 8, 1.8), (5.1, 0.3, 3.8), black)

# Timber supports
for y in (0, 2.2, 4.4):
    for s in (-1, 1):
        box("Post", (s*1.8, y, 1.6), (0.35, 0.35, 3.3), wood)
        box("Brace", (s*1.42, y, 2.85), (0.18, 0.2, 1.0), wood, rot=(0, -s*math.radians(45), 0))
    box("Beam", (0, y, 3.4), (4.5, 0.42, 0.4), wood)

# Sign
box("SignBoard", (0, -0.3, 3.45), (1.9, 0.12, 0.6), wood)
bpy.ops.object.text_add(location=(0, -0.38, 3.45), rotation=(math.pi/2, 0, 0))
t = bpy.context.object
t.data.body, t.data.size = "MINE", 0.45
t.data.align_x, t.data.align_y = 'CENTER', 'CENTER'
t.data.extrude = 0.02
t.data.materials.append(gold)

# Rails and sleepers
for s in (-1, 1):
    box("Rail", (s*0.65, -1.5, 0.12), (0.1, 17, 0.12), iron, bevel=0.01)
for i in range(29):
    box("Sleeper", (0, -9.6 + i*0.6, 0.02), (1.9, 0.22, 0.1), wood)

# Loose rocks outside
for _ in range(45):
    x = random.choice([-1, 1]) * random.uniform(2.3, 8)
    boulder((x, random.uniform(-7, 0.3), 0.05), random.uniform(0.08, 0.4), rock2)

# Mine cart loaded with gold
cart = bpy.data.objects.new("CartRig", None)
scene.collection.objects.link(cart)
parts = [box("CartFloor", (0, 0, 0.6), (1.3, 1.6, 0.12), iron)]
for s in (-1, 1):
    parts.append(box("CartSide", (s*0.66, 0, 0.98), (0.09, 1.65, 0.75), iron))
    parts.append(box("CartEnd", (0, s*0.8, 0.98), (1.4, 0.09, 0.75), iron))
for _ in range(45):
    g = boulder((random.uniform(-0.45, 0.45), random.uniform(-0.55, 0.55),
                 random.uniform(1.1, 1.4)), random.uniform(0.13, 0.22), gold)
    parts.append(g)
wheels = []
for x in (-0.65, 0.65):
    for y in (-0.5, 0.5):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.3, depth=0.14,
                                            location=(x, y, 0.47), rotation=(0, math.pi/2, 0))
        w = finish(bpy.context.object, iron, "Wheel")
        w.rotation_mode = 'YXZ'   # spin around the axle
        wheels.append(w)
        parts.append(w)
for p in parts:
    p.parent = cart

# Cart rolls out of the tunnel
start_y, end_y = 6.0, -3.5
for frame, y in ((1, start_y), (40, start_y), (170, end_y), (192, end_y)):
    cart.location = (0, y, 0)
    cart.keyframe_insert("location", frame=frame)
    for w in wheels:
        w.rotation_euler = (-(y - start_y) / 0.3, math.pi/2, 0)
        w.keyframe_insert("rotation_euler", frame=frame)

def light(name, kind, loc, energy, color, rot=(0,0,0)):
    d = bpy.data.lights.new(name, kind)
    d.energy, d.color = energy, color
    o = bpy.data.objects.new(name, d)
    o.location, o.rotation_euler = loc, rot
    scene.collection.objects.link(o)
    return o

# Flickering lanterns
for s in (-1, 1):
    x = s*1.45
    box("LanternCap", (x, -0.3, 2.55), (0.3, 0.3, 0.08), iron)
    box("LanternGlow", (x, -0.3, 2.35), (0.2, 0.2, 0.3), flame)
    box("LanternBase", (x, -0.3, 2.16), (0.3, 0.3, 0.08), iron)
    l = light("Lantern", 'POINT', (x, -0.55, 2.35), 80, (1.0, 0.5, 0.15))
    for f in range(1, 193, 4):
        l.data.energy = random.uniform(55, 110)
        l.data.keyframe_insert("energy", frame=f)
light("TunnelLight", 'POINT', (0, 3.2, 2.8), 40, (1.0, 0.45, 0.15))

# Evening sky and moonlight
scene.world = scene.world or bpy.data.worlds.new("World")
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.05, 0.09, 0.18, 1)
bg.inputs["Strength"].default_value = 0.8
light("Sun", 'SUN', (0, 0, 10), 2.5, (0.75, 0.83, 1.0), (math.radians(50), 0, math.radians(30)))
light("Fill", 'AREA', (-4, -7, 5), 250, (0.8, 0.85, 1.0), (math.radians(65), 0, math.radians(-30)))

# Camera slowly pushes in
target = bpy.data.objects.new("Target", None)
target.location = (0, 0, 2.8)
scene.collection.objects.link(target)
cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
scene.collection.objects.link(cam)
cam.data.lens = 35
con = cam.constraints.new('TRACK_TO')
con.target, con.track_axis, con.up_axis = target, 'TRACK_NEGATIVE_Z', 'UP_Y'
for f, loc in ((1, (9, -25, 8)), (192, (2.5, -13, 3.5))):
    cam.location = loc
    cam.keyframe_insert("location", frame=f)
scene.camera = cam

# Render settings: 720p MP4
for engine in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try:
        scene.render.engine = engine
        break
    except TypeError:
        pass
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
img = scene.render.image_settings
if hasattr(img, "media_type"):      # Blender 5.0+
    img.media_type = 'VIDEO'
img.file_format = 'FFMPEG'
scene.render.ffmpeg.format = 'MPEG4'
scene.render.ffmpeg.codec = 'H264'
scene.render.filepath = "//mine_entrance.mp4"
scene.frame_set(1)
print("Mine entrance ready!")

# ---------- Realism: textures, rough surfaces, lighting ----------
def texture(m, dark, light_col, scale, bump):
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]
    coord = N.new("ShaderNodeTexCoord")
    noise = N.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 10
    noise.inputs["Roughness"].default_value = 0.65
    L.new(coord.outputs["Object"], noise.inputs["Vector"])
    ramp = N.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.35, (*dark, 1)
    e[1].position, e[1].color = 0.68, (*light_col, 1)
    L.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    L.new(ramp.outputs["Color"], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.15
    L.new(noise.outputs["Fac"], bp.inputs["Height"])
    L.new(bp.outputs["Normal"], b.inputs["Normal"])

texture(rock,      (0.06, 0.05, 0.04), (0.24, 0.20, 0.16), 2.5, 0.9)
texture(rock2,     (0.10, 0.07, 0.05), (0.36, 0.28, 0.19), 2.5, 0.9)
texture(strata[0], (0.07, 0.05, 0.04), (0.23, 0.17, 0.12), 1.2, 1.0)
texture(strata[1], (0.16, 0.09, 0.05), (0.42, 0.28, 0.16), 1.2, 1.0)
texture(strata[2], (0.10, 0.08, 0.06), (0.30, 0.24, 0.19), 1.2, 1.0)
texture(grass,     (0.02, 0.05, 0.01), (0.13, 0.19, 0.05), 1.5, 0.8)
texture(dirt,      (0.07, 0.04, 0.02), (0.27, 0.17, 0.08), 1.8, 0.7)
texture(wood,      (0.07, 0.03, 0.01), (0.30, 0.15, 0.06), 5.0, 0.6)
texture(iron,      (0.16, 0.06, 0.02), (0.22, 0.22, 0.23), 4.0, 0.3)

# Break up the smooth mountain surface
mountain = bpy.data.objects["Mountain"]
sub = mountain.modifiers.new("Detail", "SUBSURF")
sub.subdivision_type = 'SIMPLE'
sub.levels = sub.render_levels = 3
clouds = bpy.data.textures.new("Crags", 'CLOUDS')
clouds.noise_scale = 1.3
disp = mountain.modifiers.new("Rough", "DISPLACE")
disp.texture, disp.strength, disp.mid_level = clouds, 0.45, 0.5

# Daylight: blue sky and warm sun
bg.inputs["Color"].default_value = (0.25, 0.45, 0.8, 1)
bg.inputs["Strength"].default_value = 0.6
sun = bpy.data.objects["Sun"]
sun.data.color, sun.data.energy, sun.data.angle = (1.0, 0.88, 0.7), 4.0, 0.02
bpy.data.objects["Fill"].data.energy = 120

# Show colours and the camera view straight away
for window in bpy.context.window_manager.windows:
    for area in window.screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.shading.type = 'RENDERED'
            area.spaces.active.region_3d.view_perspective = 'CAMERA'

# ---------- Longer tunnel with ore, lamps and ventilation pipe ----------
bpy.data.objects["TunnelBack"].location.y = 15
for s in (-1, 1):
    box("TunnelWall2", (s*2.3, 11.5, 1.8), (0.5, 7, 3.8), rock)
    box("Rail2", (s*0.65, 10.9, 0.12), (0.1, 8, 0.12), iron, bevel=0.01)
box("TunnelRoof2", (0, 11.5, 3.9), (5.1, 7, 0.6), rock)
for i in range(13):
    box("Sleeper2", (0, 7.8 + i*0.6, 0.02), (1.9, 0.22, 0.1), wood)
for y in (6.6, 8.8, 11.0, 13.2):
    for s in (-1, 1):
        box("Post2", (s*1.8, y, 1.6), (0.35, 0.35, 3.3), wood)
    box("Beam2", (0, y, 3.4), (4.5, 0.42, 0.4), wood)

copper = mat("Copper", (0.9, 0.32, 0.12), 0.35, 1.0)
crystal = mat("Crystal", (0.05, 0.45, 1.0), 0.15, glow=2.5)
for i in range(22):                      # ore veins in the walls
    s = -1 if i % 2 else 1
    y, z = 1 + i*0.62, random.uniform(0.7, 2.6)
    ore = random.choice([gold, copper, crystal])
    boulder((s*2.12, y, z), 0.3, rock2)
    for _ in range(7):
        boulder((s*1.95, y + random.uniform(-0.3, 0.3), z + random.uniform(-0.3, 0.3)),
                random.uniform(0.06, 0.13), ore)
for _ in range(70):                      # loose ore on the floor
    boulder((random.choice([-1, 1])*random.uniform(1.25, 1.95), random.uniform(0.5, 14.5), 0.08),
            random.uniform(0.07, 0.22), random.choice([rock, rock2, rock2, gold, copper]))

def pipe(name, loc, r, length, m):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=length,
                                        location=loc, rotation=(math.pi/2, 0, 0))
    return finish(bpy.context.object, m, name)

steel = mat("VentSteel", (0.45, 0.48, 0.5), 0.35, 0.8)
pipe("VentPipe", (1.05, 7.6, 2.92), 0.24, 14.6, steel)
for i in range(8):
    y = 0.4 + i*2.05
    pipe("VentJoint", (1.05, y, 2.92), 0.28, 0.12, iron)
    box("VentHanger", (1.05, y, 3.4), (0.05, 0.05, 0.45), iron)

lamps = []
for y in (1.1, 3.3, 5.5, 7.7, 9.9, 12.1, 14.1):
    box("LampCap", (-0.6, y, 3.52), (0.4, 0.4, 0.1), iron)
    box("LampBulb", (-0.6, y, 3.38), (0.22, 0.22, 0.18), flame)
    lamps.append(light("TunnelLamp", 'POINT', (-0.6, y, 3.15), 70, (1.0, 0.62, 0.28)))

# ---------- New timing: tunnel tour first, then the cart ----------
T = 264
scene.frame_end = T + 192
for o in [cart, cam, target] + wheels:
    o.animation_data_clear()
cam.data.animation_data_clear()

for f, y in ((1, start_y), (T+40, start_y), (T+170, end_y), (T+192, end_y)):
    cart.location = (0, y, 0)
    cart.keyframe_insert("location", frame=f)
    for w in wheels:
        w.rotation_euler = (-(y - start_y) / 0.3, math.pi/2, 0)
        w.keyframe_insert("rotation_euler", frame=f)

# frame, camera position, point it looks at, lens
for f, pos, look, lens in (
        (1,     (2.5, -13, 3.5), (0, 0, 2.8),      35),
        (48,    (0, -3, 2.4),    (0, 4, 2.0),      28),
        (96,    (0, 3, 2.5),     (-1.2, 8, 1.6),   22),
        (144,   (0, 7.5, 2.4),   (1.5, 11, 2.2),   22),
        (180,   (0, 10.5, 2.5),  (-0.8, 15, 1.7),  22),
        (225,   (0, -2, 2.6),    (0, 5, 2.0),      28),
        (T,     (7, -17, 5.5),   (0, 0, 2.8),      35),
        (T+192, (2.5, -13, 3.5), (0, 0, 2.8),      35)):
    cam.location, target.location, cam.data.lens = pos, look, lens
    cam.keyframe_insert("location", frame=f)
    target.keyframe_insert("location", frame=f)
    cam.data.keyframe_insert("lens", frame=f)

for o in list(scene.collection.all_objects):
    if o.name.startswith("Lantern") and o.type == 'LIGHT':
        for f in range(193, scene.frame_end + 1, 4):
            o.data.energy = random.uniform(55, 110)
            o.data.keyframe_insert("energy", frame=f)
scene.frame_set(1)

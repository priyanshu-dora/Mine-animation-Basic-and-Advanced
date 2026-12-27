import bpy, math, random
from mathutils import Vector, Matrix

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

# ========== Underground working area ==========
def cyl(name, loc, r, length, m, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=length, location=loc, rotation=rot)
    return finish(bpy.context.object, m, name)

def label(text, loc, size=0.55):
    bpy.ops.object.text_add(location=loc, rotation=(math.pi/2, 0, 0))
    t = bpy.context.object
    t.data.body, t.data.size, t.data.align_x = text, size, 'CENTER'
    t.data.materials.append(flame)

def drive(o, prop, index, expr):
    o.driver_add(prop, index).driver.expression = expr

yellow = mat("MachineYellow", (0.8, 0.45, 0.02), 0.45, 0.3)
green  = mat("TankGreen", (0.05, 0.22, 0.14), 0.4, 0.5)
belt   = mat("Belt", (0.015, 0.015, 0.015), 0.8)
suit   = mat("Suit", (0.9, 0.2, 0.02), 0.8)
skin   = mat("Skin", (0.35, 0.18, 0.1), 0.7)

# Make the mountain deeper so the hall sits inside it
for v in bpy.data.objects["Mountain"].data.vertices:
    if v.co.y > 1.2:
        v.co.y = 0.65 + (v.co.y - 0.65)*3
bpy.data.objects.remove(bpy.data.objects["TunnelBack"], do_unlink=True)

# The hall
box("HallFloor", (0, 25, -0.28), (16.5, 20, 0.5), dirt, bevel=0)
box("HallRoof", (0, 25, 6.3), (17, 20.5, 0.5), rock)
box("HallBack", (0, 35.2, 3), (17, 0.5, 6.5), rock)
for s in (-1, 1):
    box("HallSide", (s*8.3, 25, 3), (0.5, 20.5, 6.5), rock)
    box("HallFront", (s*5.25, 15, 3), (6.4, 0.5, 6.5), rock)
box("HallLintel", (0, 15, 4.9), (4.2, 0.5, 2.7), rock)
for _ in range(120):
    boulder((random.choice([-1, 1])*random.uniform(7.6, 8.1), random.uniform(15.5, 34.5),
             random.uniform(0, 5.8)), random.uniform(0.3, 0.8), random.choice([rock, rock2]))
for x in (-4, 4):
    for y in (19, 25, 31):
        light("HallLight", 'AREA', (x, y, 5.9), 260, (1.0, 0.82, 0.6)).data.size = 1.5
        box("HallLamp", (x, y, 6.0), (1.2, 0.5, 0.08), flame)

# Workers' gate with sliding doors
for s in (-1, 1):
    box("GatePost", (s*2.2, 16.2, 1.8), (0.3, 0.3, 3.6), yellow)
    door = box("GateDoor", (s*1.05, 16.2, 0.25), (2.0, 0.1, 0.12), yellow)
    bars = [box("Bar", (s*1.05 - 0.9 + i*0.36, 16.2, 1.5), (0.07, 0.07, 2.6), steel) for i in range(6)]
    bars.append(box("Rail", (s*1.05, 16.2, 2.8), (2.0, 0.1, 0.12), yellow))
    for o in [door] + bars:
        x0 = o.location.x
        for f, dx in ((1, 0), (140, 0), (175, s*2.1), (scene.frame_end + 300, s*2.1)):
            o.location.x = x0 + dx
            o.keyframe_insert("location", frame=f)
box("GateTop", (0, 16.2, 3.6), (4.7, 0.3, 0.3), yellow)
label("WORKERS GATE", (0, 16.0, 3.85), 0.45)

# Cart network: main line, two side lines and a cross line
for x in (-2.7, 0, 2.7):
    for s in (-1, 1):
        box("Track", (x + s*0.65, 24.5, 0.12), (0.1, 19, 0.12), iron, bevel=0.01)
    for i in range(31):
        box("Tie", (x, 15.3 + i*0.62, 0.02), (1.9, 0.22, 0.1), wood)
for s in (-1, 1):
    box("CrossTrack", (0, 27.5 + s*0.65, 0.13), (7.4, 0.1, 0.12), iron, bevel=0.01)

def copy_cart(x, phase):
    rig = bpy.data.objects.new("HallCart", None)
    scene.collection.objects.link(rig)
    for p in parts:
        c = p.copy()
        c.animation_data_clear()
        c.parent = rig
        scene.collection.objects.link(c)
    rig.location = (x, 25, 0)
    drive(rig, "location", 1, "25 + 7*sin(frame*0.025 + %f)" % phase)

copy_cart(-2.7, 0.0)
copy_cart(2.7, 2.5)

# 6. Lift shaft for workers
for x in (-6.6, -4.4):
    for y in (30.4, 32.6):
        box("ShaftPost", (x, y, 3), (0.18, 0.18, 6), yellow)
for z in (2, 4, 5.9):
    for y in (30.4, 32.6):
        box("ShaftBrace", (-5.5, y, z), (2.3, 0.1, 0.1), yellow)
cage = bpy.data.objects.new("LiftCage", None)
scene.collection.objects.link(cage)
for o in [box("CageFloor", (-5.5, 31.5, 0.1), (1.8, 1.8, 0.12), steel),
          box("CageRoof", (-5.5, 31.5, 2.3), (1.8, 1.8, 0.12), steel),
          box("CageBack", (-5.5, 32.35, 1.2), (1.8, 0.08, 2.2), iron),
          box("Cable", (-5.5, 31.5, 5.3), (0.06, 0.06, 6), steel)]:
    o.parent = cage
drive(cage, "location", 2, "1.4 - 1.4*cos(frame*0.03)")
label("LIFT SHAFT", (-5.5, 30.2, 4.6))

# Drill rig and loader
for x, y in ((-3.9, 34), (3.9, 33.2)):
    box("RigBody", (x, y, 0.8), (1.6, 1.4, 0.8), yellow)
    for s in (-1, 1):
        box("Tread", (x + s*0.9, y, 0.3), (0.35, 1.8, 0.55), belt)
    box("Arm", (x, y - 1.1, 1.5), (0.2, 1.6, 0.2), yellow, rot=(math.radians(-20), 0, 0))
    cyl("Drill", (x, y - 2.1, 1.8), 0.09, 1.2, steel, (math.pi/2, 0, 0))

# Workers with helmets
for x, y in ((-3.9, 18), (-4, 24), (4, 20.5), (4, 26.5), (-1.6, 30), (1.6, 17.5)):
    cyl("Body", (x, y, 0.85), 0.22, 0.9, suit)
    for s in (-1, 1):
        cyl("Leg", (x + s*0.11, y, 0.22), 0.08, 0.45, belt)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.18, location=(x, y, 1.5))
    finish(bpy.context.object, skin, "Head")
    cyl("Helmet", (x, y, 1.66), 0.21, 0.14, yellow)

# ---------- Longer tour, then the cart ----------
T = 490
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

for f, pos, look, lens in (
        (1,     (2.5, -13, 3.5), (0, 0, 2.8),     35),
        (48,    (0, -3, 2.4),    (0, 4, 2.0),     28),
        (100,   (0, 6, 2.5),     (-0.8, 11, 1.8), 22),
        (150,   (0, 13, 2.6),    (0, 18, 2.0),    22),
        (200,   (0, 17.5, 4.2),  (-5, 20, 1.5),   22),
        (250,   (0, 22, 4.2),    (-5.6, 26, 1.5), 22),
        (300,   (-0.5, 21, 4.8), (5.6, 22, 1.5),  22),
        (350,   (0, 25, 4.2),    (5.5, 30, 1.2),  22),
        (400,   (0, 26.5, 4.6),  (-5.5, 32, 2.5), 22),
        (440,   (0, 13, 3.0),    (0, 24, 2.0),    22),
        (468,   (0, -2, 2.6),    (0, 5, 2.0),     28),
        (T,     (7, -17, 5.5),   (0, 0, 2.8),     35),
        (T+192, (2.5, -13, 3.5), (0, 0, 2.8),     35)):
    cam.location, target.location, cam.data.lens = pos, look, lens
    cam.keyframe_insert("location", frame=f)
    target.keyframe_insert("location", frame=f)
    cam.data.keyframe_insert("lens", frame=f)

for o in list(scene.collection.all_objects):
    if o.name.startswith("Lantern") and o.type == 'LIGHT':
        for f in range(457, scene.frame_end + 1, 4):
            o.data.energy = random.uniform(55, 110)
            o.data.keyframe_insert("energy", frame=f)
scene.frame_set(1)

#  Processing plant beside the mine 
concrete = mat("Concrete", (0.22, 0.22, 0.21), 0.85)
brick    = mat("Brick", (0.28, 0.08, 0.04), 0.85)
water    = mat("Slurry", (0.12, 0.09, 0.05), 0.2)
molten   = mat("MoltenGold", (1.0, 0.45, 0.03), 0.3, glow=6)

# Shorten the old straight track, then curve it to the plant
for o in list(scene.collection.all_objects):
    if o.name.startswith("Rail") and abs(o.location.y + 1.5) < 0.1:
        o.scale.y, o.location.y = 14/17, 0
    elif o.name.startswith("Sleeper") and o.location.y < -7.2:
        bpy.data.objects.remove(o, do_unlink=True)

ARC = 5*math.pi/2
LENGTH = 13 + ARC + 12
def path(d):                      # position and heading at distance d
    if d <= 13:
        return 0.0, start_y - d, 0.0
    if d <= 13 + ARC:
        a = (d - 13)/5
        return 5 - 5*math.cos(a), -7 - 5*math.sin(a), a
    return 5 + (d - 13 - ARC), -12.0, math.pi/2

d = 13.0
while d < LENGTH + 0.5:
    x, y, h = path(min(d, LENGTH))
    for side in (-0.65, 0.65):
        box("PlantRail", (x + side*math.cos(h), y + side*math.sin(h), 0.12),
            (0.1, 0.56, 0.12), iron, rot=(0, 0, h), bevel=0.01)
    box("PlantTie", (x, y, 0.02), (1.9, 0.22, 0.1), wood, rot=(0, 0, h))
    d += 0.5

# Building (open front so the work can be seen)
box("YardFloor", (24, -11, -0.29), (22, 13, 0.5), concrete, bevel=0)
box("PlantBack", (24, -7, 2.6), (20, 0.4, 5.2), brick)
box("PlantSide", (34, -9.5, 2.6), (0.4, 5.4, 5.2), brick)
for x in (14.2, 21, 27.5, 33.8):
    box("PlantPost", (x, -9, 2.7), (0.25, 0.25, 5.4), steel)
box("PlantRoof", (24, -8.2, 5.4), (20.6, 2.8, 0.25), iron)
cyl("PlantChimney", (32, -6.2, 5), 0.6, 10, brick)
label("GOLD PROCESSING PLANT", (24, -9.7, 5.35), 0.9)
for x in (18, 24, 30):
    light("PlantLight", 'AREA', (x, -11, 5), 250, (1.0, 0.9, 0.75)).data.size = 2

# 1. Ore bin beside the track
for dx in (-1.1, 1.1):
    box("BinSide", (17 + dx, -10.4, 0.3), (0.12, 1.4, 0.6), yellow)
box("BinBack", (17, -9.7, 0.3), (2.3, 0.12, 0.6), yellow)
label("1. UNLOADING", (17, -9, 3.0), 0.4)

# 2. Crusher and conveyor
box("Crusher", (19, -10, 0.9), (1.5, 1.5, 1.8), yellow)
fly = cyl("PlantFlywheel", (19, -10.9, 1.1), 0.6, 0.15, iron, (math.pi/2, 0, 0))
drive(fly, "rotation_euler", 1, "frame*0.2")
box("FlySpoke", (19, -11, 1.1), (1.0, 0.04, 0.12), yellow).rotation_mode = 'XYZ'
drive(bpy.data.objects["FlySpoke"], "rotation_euler", 1, "frame*0.2")
box("PlantBelt", (21.2, -10, 1.0), (3.0, 1.0, 0.12), belt)
for x in (20.2, 22.2):
    box("BeltLeg", (x, -10, 0.5), (0.15, 0.8, 1.0), steel)
for k in range(10):
    g = boulder((20, -10 + random.uniform(-0.25, 0.25), 1.18), 0.13, rock2)
    drive(g, "location", 0, "19.9 + fmod(frame*0.04 + %f, 2.7)" % (k*0.27))
label("2. CRUSHING", (20, -9, 3.0), 0.4)

# 3. Ball mill
mill = cyl("PlantMill", (23.8, -10, 1.4), 1.0, 2.2, green, (0, math.pi/2, 0))
mill.rotation_mode = 'YXZ'
drive(mill, "rotation_euler", 0, "frame*0.1")
for dx in (-0.8, 0.8):
    cyl("PlantMillRing", (23.8 + dx, -10, 1.4), 1.07, 0.16, steel, (0, math.pi/2, 0))
    box("PlantMillStand", (23.8 + dx, -10, 0.25), (0.35, 1.9, 0.5), iron)
label("3. GRINDING", (23.8, -9, 3.0), 0.4)

# 4. Leaching tank  5. Recovery cell
cyl("PlantTank", (26.4, -10, 0.9), 1.0, 1.8, green)
cyl("PlantSlurry", (26.4, -10, 1.82), 0.93, 0.05, water)
stir = box("PlantStirrer", (26.4, -10, 1.9), (1.7, 0.12, 0.08), steel)
drive(stir, "rotation_euler", 2, "frame*0.12")
label("4. LEACHING", (26.4, -9, 3.0), 0.4)
box("Cell", (28.9, -10, 0.55), (1.7, 1.2, 1.1), steel)
for i in range(5):
    box("Cathode", (28.3 + i*0.3, -10, 1.3), (0.08, 0.9, 0.6), gold)
label("5. GOLD RECOVERY", (28.9, -9, 3.0), 0.32)

# 6. Furnace, pouring crucible and gold bars
def show(o, first, last=None):
    for f, hidden in ((1, True), (first, False)) + (((last, True),) if last else ()):
        o.hide_viewport = o.hide_render = hidden
        o.keyframe_insert("hide_viewport", frame=f)
        o.keyframe_insert("hide_render", frame=f)

box("PlantFurnace", (31.3, -9.4, 1.3), (1.5, 1.4, 2.6), brick)
box("PlantMouth", (31.3, -10.13, 1.6), (0.7, 0.05, 0.5), flame)
cup = cyl("Crucible", (31.3, -10.8, 1.5), 0.4, 0.55, iron)
for f, a in ((1, 0), (T+495, 0), (T+510, 1.0), (T+555, 1.0), (T+570, 0)):
    cup.rotation_euler = (0, a, 0)
    cup.keyframe_insert("rotation_euler", frame=f)
show(cyl("Pour", (31.75, -10.8, 0.9), 0.05, 1.1, molten), T+510, T+555)
box("Mould", (31.9, -10.8, 0.2), (1.0, 0.5, 0.25), iron)
show(box("HotGold", (31.9, -10.8, 0.34), (0.8, 0.34, 0.05), molten), T+520, T+565)
for i in range(6):
    show(box("FinalBar", (32.9, -11.3 + (i % 3)*0.42, 0.14 + (i//3)*0.2), (0.7, 0.34, 0.18), gold), T+565 + i*5)
label("6. SMELTING", (31.5, -9.3, 3.3), 0.4)
light("PourGlow", 'POINT', (31.5, -11.4, 1.2), 60, (1.0, 0.4, 0.05))

# ---------- Cart journey and unloading ----------
T = 490
scene.frame_end = T + 600
for o in [cart, cam, target] + wheels:
    o.animation_data_clear()
cam.data.animation_data_clear()

tipper = bpy.data.objects.new("CartTipper", None)
scene.collection.objects.link(tipper)
tipper.parent = cart
tipper.location = (0.65, 0, 0.75)
for p in parts:
    if p not in wheels:
        p.parent = tipper
        p.matrix_parent_inverse = Matrix.Translation((-0.65, 0, -0.75))

for f in [1] + list(range(T, T+201, 4)):
    u = max(0.0, min(1.0, (f - T)/200))
    d = LENGTH*u*u*(3 - 2*u)
    x, y, h = path(d)
    cart.location, cart.rotation_euler = (x, y, 0), (0, 0, h)
    cart.keyframe_insert("location", frame=f)
    cart.keyframe_insert("rotation_euler", frame=f)
    for w in wheels:
        w.rotation_euler = (d/0.3, math.pi/2, 0)
        w.keyframe_insert("rotation_euler", frame=f)
for f, a in ((1, 0), (T+210, 0), (T+235, 0.8), (T+270, 0.8), (T+295, 0)):
    tipper.rotation_euler = (0, a, 0)
    tipper.keyframe_insert("rotation_euler", frame=f)

load = [p for p in parts if p.data.materials and p.data.materials[0] == gold]
for i, p in enumerate(load):
    go = T + 222 + i//2
    for f, hidden in ((1, False), (go, True)):
        p.hide_viewport = p.hide_render = hidden
        p.keyframe_insert("hide_viewport", frame=f)
        p.keyframe_insert("hide_render", frame=f)
    c = p.copy()
    c.animation_data_clear()
    c.parent = None
    scene.collection.objects.link(c)
    x = 17 + random.uniform(-0.6, 0.6)
    for f, pos in ((go, (x, -11.4, 1.2)), (go+8, (x, -10.9, 1.25)),
                   (go+18, (x, -10.4 + random.uniform(-0.4, 0.4), random.uniform(0.1, 0.4)))):
        c.location = pos
        c.keyframe_insert("location", frame=f)
    show(c, go)

for f, pos, look, lens in (
        (1,     (2.5, -13, 3.5), (0, 0, 2.8),     35),
        (48,    (0, -3, 2.4),    (0, 4, 2.0),     28),
        (100,   (0, 6, 2.5),     (-0.8, 11, 1.8), 22),
        (150,   (0, 13, 2.6),    (0, 18, 2.0),    22),
        (200,   (0, 17.5, 4.2),  (-4, 22, 1.5),   22),
        (270,   (0, 22, 4.5),    (-4, 30, 1.5),   22),
        (340,   (0, 24, 4.6),    (-5.5, 32, 2.5), 22),
        (400,   (0, 25, 4.2),    (4, 33, 1.0),    22),
        (440,   (0, 13, 3.0),    (0, 24, 2.0),    22),
        (468,   (0, -2, 2.6),    (0, 5, 2.0),     28),
        (T,     (9, -25, 8),     (0, -3, 1.5),    35),
        (T+90,  (4, -23, 7),     (1, -8, 1.0),    35),
        (T+200, (14, -23, 6),    (17, -11, 1.0),  35),
        (T+270, (16, -19, 5),    (17, -11, 0.8),  35),
        (T+330, (20, -19, 5),    (20, -10, 1.2),  35),
        (T+380, (23, -18, 4.5),  (23.8, -10, 1.4),35),
        (T+425, (26, -18, 5),    (26.4, -10, 1.4),35),
        (T+465, (28.5, -17, 4.5),(28.9, -10, 1.2),35),
        (T+500, (31, -17, 4),    (31.6, -10, 1.2),35),
        (T+600, (32.5, -15, 3),  (32, -10.8, 0.7),35)):
    cam.location, target.location, cam.data.lens = pos, look, lens
    cam.keyframe_insert("location", frame=f)
    target.keyframe_insert("location", frame=f)
    cam.data.keyframe_insert("lens", frame=f)

for o in list(scene.collection.all_objects):
    if o.name.startswith("Lantern") and o.type == 'LIGHT':
        for f in range(685, scene.frame_end + 1, 4):
            o.data.energy = random.uniform(55, 110)
            o.data.keyframe_insert("energy", frame=f)
scene.frame_set(1)

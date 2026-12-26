"""Renders the app's icon: an old board shack at night, leaning and shored up, lit by its porch light.
Blender as a Python module (pip install bpy):  python icon.py OUT.png [SAMPLES] [SIZE]"""
import math, random, sys
import bpy
from mathutils import Matrix, Vector

OUT, SAMPLES, SIZE = sys.argv[1], int((sys.argv[2:] or [96])[0]), int((sys.argv[3:] or [1024])[0])
random.seed(7)
R = random.uniform
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
LEAN = Matrix(((1, 0, .15, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))     # it is slowly falling to the right
W, WALL, PEAK, DEPTH = 1.5, 1.85, 3.15, 2.6
SLOPE = (PEAK - WALL) / W


# --- materials ---
def material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree.nodes
    return m, n, m.node_tree.links, n["Principled BSDF"]


def ramp(n, *stops):
    r = n.new("ShaderNodeValToRGB")
    while len(r.color_ramp.elements) < len(stops):
        r.color_ramp.elements.new(.5)
    for e, (p, c) in zip(r.color_ramp.elements, stops):
        e.position, e.color = p, (*c, 1)
    return r


def wood(name, dark, mid, light):
    m, n, l, b = material(name)
    uv, info = n.new("ShaderNodeUVMap"), n.new("ShaderNodeObjectInfo")
    grainmap = n.new("ShaderNodeMapping")
    grainmap.inputs["Scale"].default_value = (1, .045, 1)
    grain = n.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value, grain.inputs["Detail"].default_value, grain.inputs["Distortion"].default_value = 75, 9, .6
    stain = n.new("ShaderNodeTexNoise")
    stain.inputs["Scale"].default_value, stain.inputs["Detail"].default_value = 2.6, 6
    colors = ramp(n, (.3, dark), (.5, mid), (.72, light))
    stains = ramp(n, (.32, (.25, .22, .2)), (.62, (1, 1, 1)))
    mix = n.new("ShaderNodeMixRGB")
    mix.blend_type, mix.inputs[0].default_value = "MULTIPLY", .8
    hue = n.new("ShaderNodeHueSaturation")
    val = n.new("ShaderNodeMapRange")
    val.inputs["To Min"].default_value, val.inputs["To Max"].default_value = .55, 1.25
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .7, .012
    l.new(uv.outputs[0], grainmap.inputs[0])
    l.new(grainmap.outputs[0], grain.inputs["Vector"])
    l.new(uv.outputs[0], stain.inputs["Vector"])
    l.new(grain.outputs[0], colors.inputs[0])
    l.new(stain.outputs[0], stains.inputs[0])
    l.new(colors.outputs[0], mix.inputs[1])
    l.new(stains.outputs[0], mix.inputs[2])
    l.new(info.outputs["Random"], val.inputs[0])
    l.new(val.outputs[0], hue.inputs["Value"])
    l.new(mix.outputs[0], hue.inputs["Color"])
    l.new(hue.outputs[0], b.inputs["Base Color"])
    l.new(grain.outputs[0], bump.inputs["Height"])
    l.new(bump.outputs[0], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = .88
    b.inputs["Specular IOR Level"].default_value = .2
    return m


def rusty(name, metal, amount):
    m, n, l, b = material(name)
    co = n.new("ShaderNodeTexCoord")
    noise, fine = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 2.4, 10
    fine.inputs["Scale"].default_value, fine.inputs["Detail"].default_value = 26, 8
    where = ramp(n, (amount - .08, (0, 0, 0)), (amount + .08, (1, 1, 1)))
    rust = ramp(n, (.3, (.09, .028, .012)), (.55, (.27, .09, .032)), (.75, (.42, .19, .08)))
    mix = n.new("ShaderNodeMixRGB")
    mix.inputs[1].default_value = (*metal, 1)
    dull = n.new("ShaderNodeMapRange")
    dull.inputs["To Min"].default_value, dull.inputs["To Max"].default_value = .75, 0
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .4, .006
    for t in (noise, fine):
        l.new(co.outputs["Object"], t.inputs["Vector"])
    l.new(noise.outputs[0], where.inputs[0])
    l.new(fine.outputs[0], rust.inputs[0])
    l.new(where.outputs[0], mix.inputs[0])
    l.new(rust.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], b.inputs["Base Color"])
    l.new(where.outputs[0], dull.inputs[0])
    l.new(dull.outputs[0], b.inputs["Metallic"])
    l.new(fine.outputs[0], bump.inputs["Height"])
    l.new(bump.outputs[0], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = .6
    return m


def plain(name, color, rough=.8, metal=0, glow=0):
    m, _n, _l, b = material(name)
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    if glow:
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*color, 1), glow
    return m


OLD = wood("old", (.045, .037, .032), (.19, .165, .145), (.42, .385, .345))
DOOR = wood("door", (.03, .018, .012), (.12, .07, .042), (.23, .145, .09))
NEWER = wood("newer", (.1, .068, .042), (.32, .235, .155), (.52, .41, .285))
TIN, STRAP = rusty("tin", (.36, .37, .38), .47), rusty("strap", (.3, .31, .33), .56)
BLACK, GLASS = plain("black", (.004, .004, .005), 1), plain("glass", (.01, .013, .018), .08)
IRON, STONE = plain("iron", (.018, .02, .022), .45, .6), rusty("stone", (.2, .19, .18), .9)


# --- building ---
def add(name, verts, faces, mat, uvs=None, lean=True, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(LEAN @ Vector(v)) if lean else tuple(v) for v in verts], [], faces)
    if uvs:
        layer = me.uv_layers.new()
        for loop in me.loops:
            layer.data[loop.index].uv = uvs[loop.vertex_index]
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    return o


def board(a, b, width, thick, mat, face=(0, -1, 0), lean=True, wobble=.004, bevel=.005):
    """a plank from a to b, its broad side looking toward `face`; slightly uneven along its length"""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    n = (Vector(face) - d * Vector(face).dot(d)).normalized()
    s = d.cross(n)
    steps, verts, uvs, faces = 7, [], [], []
    u0, v0 = R(0, 50), R(0, 50)
    for i in range(steps + 1):
        c = a.lerp(b, i / steps) + s * R(-wobble, wobble) + n * R(-wobble, wobble)
        w, v = width / 2 + R(-wobble, wobble), v0 + (b - a).length * i / steps
        for k, (x, y) in enumerate(((-1, 0), (1, 0), (1, 1), (-1, 1))):
            verts.append(c + s * w * x + n * thick * y)
            uvs.append((u0 + (0, width, width + thick, -thick)[k], v))
    for i in range(steps):
        for k in range(4):
            j = (k + 1) % 4
            faces.append((i * 4 + k, i * 4 + j, i * 4 + 4 + j, i * 4 + 4 + k))
    faces += [(3, 2, 1, 0), tuple(steps * 4 + k for k in range(4))]
    o = add("board", verts, faces, mat, uvs, lean)
    if bevel:
        mod = o.modifiers.new("b", "BEVEL")
        mod.width, mod.segments, mod.limit_method = bevel, 2, "ANGLE"
    return o


def box(lo, hi, mat, lean=True):
    v = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    return add("box", v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat, lean=lean)


def nail(p, r=.011, lean=True):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=r, location=LEAN @ Vector(p) if lean else p)
    o = bpy.context.object
    o.scale = (1, .45, 1)
    o.data.materials.append(IRON)


def nailed(a, b, width, thick, mat, y):
    """a plank nailed flat on the front, two nails at each end"""
    board((a[0], y, a[1]), (b[0], y, b[1]), width, thick, mat, wobble=.0022)
    d = (Vector(b) - Vector(a)).normalized()
    for end, sign in ((Vector(a), 1), (Vector(b), -1)):
        for side in (-1, 1):
            p = end + d * sign * .05 + Vector((-d.y, d.x)) * side * width * .24
            nail((p.x, y - thick - .003, p.y))


# front and right wall: upright boards with gaps, darkness behind
x = -W
while x < W - .03:
    w = min(R(.13, .2), W - x)
    mid = x + w / 2
    top = PEAK - abs(mid) * SLOPE - .02
    board((mid, R(-.006, .006), R(.02, .07)), (mid + R(-.008, .008), R(-.006, .006), top), w - R(.006, .016), .022, OLD)
    x += w
y = 0
while y < DEPTH:
    w = R(.13, .2)
    board((W, y + w / 2, R(.02, .07)), (W, y + w / 2, WALL), w - R(.006, .016), .022, OLD, face=(1, 0, 0))
    y += w
add("dark", [(-W + .02, .03, 0), (W - .02, .03, 0), (W - .02, .03, WALL), (0, .03, PEAK - .05), (-W + .02, .03, WALL),
             (W - .02, DEPTH, 0), (W - .02, DEPTH, WALL)], [(0, 1, 2, 3, 4), (1, 5, 6, 2)], BLACK)
for cx in (-W + .05, W - .05):                                              # corner boards
    board((cx, -.022, .01), (cx, -.022, WALL + .02), .11, .025, OLD)
board((W + .022, .05, .01), (W + .022, .05, WALL), .1, .025, OLD, face=(1, 0, 0))

# door
box((-.44, -.03, .1), (.44, -.02, 1.86), BLACK)
for i in range(5):
    cx = -.35 + i * .175
    board((cx, -.03, .12), (cx, -.03, 1.84), .168, .02, DOOR)
for z in (.42, 1.55):
    board((-.41, -.05, z), (.41, -.05, z + .01), .13, .02, DOOR)
board((-.36, -.05, .5), (.36, -.05, 1.47), .11, .018, DOOR)
for cx in (-.48, .48):
    board((cx, -.022, .08), (cx, -.022, 1.95), .1, .045, OLD)
board((-.56, -.022, 1.93), (.56, -.022, 1.915), .12, .05, OLD)
for z in (.42, 1.55):                                                       # strap hinges
    board((-.44, -.072, z + .005), (-.12, -.072, z + .005), .04, .006, STRAP, wobble=0, bevel=.002)
    for hx in (-.38, -.27, -.16):
        nail((hx, -.08, z + .005), .01)
board((.33, -.075, .93), (.33, -.075, 1.1), .024, .03, IRON, wobble=0)

# boarded-up windows
for cx, lines in ((-.98, (((-.36, 1.38), (.33, 1.45), .15), ((-.33, 1.2), (.36, 1.14), .14), ((-.34, .98), (.32, 1.02), .13))),
                  (.98, (((-.34, 1.44), (.35, 1.36), .14), ((-.35, 1.02), (.34, 1.2), .15)))):
    box((cx - .24, -.028, .92), (cx + .24, -.024, 1.52), GLASS)
    for sx in (-.26, .26):
        board((cx + sx, -.022, .88), (cx + sx, -.022, 1.56), .07, .035, OLD)
    for z in (.88, 1.55):
        board((cx - .31, -.022, z), (cx + .31, -.022, z), .075, .04, OLD)
    board((cx, -.028, .9), (cx, -.028, 1.54), .03, .015, OLD)
    for i, (a, b, w) in enumerate(lines):
        nailed((cx + a[0], a[1]), (cx + b[0], b[1]), w, .022, NEWER if i != 1 else OLD, -.064)

# shored up: a long repair plank, steel straps round the corner, an upright post and beam under the low eave
nailed((.6, .4), (1.46, .36), .15, .025, NEWER, -.05)
nailed((-1.46, .55), (-.6, .5), .14, .025, NEWER, -.05)
for z in (.68, 1.7):
    board((1.12, -.05, z), (1.56, -.05, z), .055, .006, STRAP, wobble=0, bevel=.002)
    board((1.55, -.05, z), (1.55, .5, z), .055, .006, STRAP, face=(1, 0, 0), wobble=0, bevel=.002)
    for hx in (1.17, 1.28, 1.39):
        nail((hx, -.058, z), .014)
px, ptop = 1.98, 1.42
board((px, -.12, .19), (px, -.12, ptop), .15, .15, NEWER, lean=False, wobble=.003, bevel=.012)
board((px, -.34, ptop - .01), (px + .01, 1.5, ptop - .01), .15, .14, NEWER, face=(0, 0, 1), lean=False, wobble=.003, bevel=.012)
box((px - .19, -.38, 0), (px + .19, -.02, .19), STONE, lean=False).modifiers.new("b", "BEVEL").width = .015
for z in (1.24, 1.34):
    nail((px, -.275, z), .017, lean=False)


# roof: rusty corrugated sheets on rafters
def sheet(side, y0, y1, lift, reach):
    verts, faces, nu, nv = [], [], 90, 5
    for i in range(nu + 1):
        yy = y0 + (y1 - y0) * i / nu
        for j in range(nv + 1):
            t = -.01 + reach * j / nv
            z = PEAK + .07 + lift - t * SLOPE + .016 * math.sin(yy * 2 * math.pi / .085) - (.03 * (j / nv) ** 3 * math.sin(yy * 3 + side))
            verts.append((side * t, yy, z))
    for i in range(nu):
        for j in range(nv):
            a = i * (nv + 1) + j
            faces.append((a, a + 1, a + nv + 2, a + nv + 1))
    o = add("tin", verts, faces, TIN, smooth=True)
    mod = o.modifiers.new("s", "SOLIDIFY")
    mod.thickness = .008


for side in (-1, 1):
    for i, (y0, y1) in enumerate(((-.42, .5), (.44, 1.4), (1.34, 2.3), (2.24, 3))):
        sheet(side, y0, y1, .012 * (i % 2), 1.86 + R(-.03, .03))
    for y in (-.36, -.03):                                                  # barge board and first rafter
        board((0, y, PEAK - .02), (side * 1.8, y, PEAK - .02 - 1.8 * SLOPE), .15, .035, OLD)
board((0, -.44, PEAK + .1), (0, 3, PEAK + .1), .2, .012, STRAP, face=(0, 0, 1))

# step and ground
for i, z in enumerate((.1,)):
    board((-.6, -.1, z), (.62, -.12, z), .02, .02, NEWER, lean=False)
board((-.62, -.27, .1), (.62, -.29, .1), .34, .045, NEWER, face=(0, 0, 1), lean=False)
for sx in (-.5, .5):
    box((sx - .08, -.4, 0), (sx + .08, -.12, .1), STONE, lean=False)


def height(gx, gy):
    return .03 * math.sin(gx * 2.1 + 1) * math.sin(gy * 1.7) - .015


n, verts, faces = 80, [], []
for i in range(n + 1):
    for j in range(n + 1):
        gx, gy = -8 + 16 * i / n, -5 + 14 * j / n
        verts.append((gx, gy, height(gx, gy)))
faces = [(i * (n + 1) + j, (i + 1) * (n + 1) + j, (i + 1) * (n + 1) + j + 1, i * (n + 1) + j + 1) for i in range(n) for j in range(n)]
dirt, dn, dl, db = material("dirt")
dt = dn.new("ShaderNodeTexNoise")
dt.inputs["Scale"].default_value, dt.inputs["Detail"].default_value = 9, 12
dr = ramp(dn, (.35, (.02, .014, .008)), (.7, (.085, .06, .034)))
dbump = dn.new("ShaderNodeBump")
dbump.inputs["Distance"].default_value = .05
dc = dn.new("ShaderNodeTexCoord")
dl.new(dc.outputs["Object"], dt.inputs["Vector"])
dl.new(dt.outputs[0], dr.inputs[0])
dl.new(dr.outputs[0], db.inputs["Base Color"])
db.inputs["Specular IOR Level"].default_value = .1
dl.new(dt.outputs[0], dbump.inputs["Height"])
dl.new(dbump.outputs[0], db.inputs["Normal"])
add("ground", verts, faces, dirt, lean=False, smooth=True)
for color in ((.09, .1, .03), (.15, .125, .05), (.05, .065, .02)):          # dry and green grass, thin on the path
    verts, faces = [], []
    for _ in range(26000):
        gx, gy = R(-4.5, 5), R(-3.2, 4)
        if (-1.55 < gx < 1.6 and gy > -.02) or (abs(gx) < .75 + R(-.2, .3) and gy < 0 and R(0, 1) < .93):
            continue
        h = R(.04, .13) * (1.9 if -.35 < gy < .3 or 1.4 < gx < 2.4 else 1)
        t, bend = R(0, math.pi), h * .6
        g = Vector((gx, gy, height(gx, gy)))
        s = Vector((math.cos(t), math.sin(t), 0)) * .005
        k = len(verts)
        verts += [g - s, g + s, g + Vector((R(-bend, bend), R(-bend, bend), h))]
        faces.append((k, k + 1, k + 2))
    add("grass", verts, faces, plain("grass", color, .9), lean=False)

# the porch light: a barn lamp on a gooseneck, hanging straight although the wall does not
foot = LEAN @ Vector((0, -.03, 2.5))
lamp = foot + Vector((0, -.4, -.02))
curve = bpy.data.curves.new("neck", "CURVE")
curve.dimensions, curve.bevel_depth = "3D", .017
sp = curve.splines.new("BEZIER")
sp.bezier_points.add(2)
for p, c in zip(sp.bezier_points, (foot, foot + Vector((0, -.24, .2)), lamp + Vector((0, 0, .02)))):
    p.co, p.handle_left_type, p.handle_right_type = c, "AUTO", "AUTO"
neck = bpy.data.objects.new("neck", curve)
curve.materials.append(IRON)
scene.collection.objects.link(neck)
bpy.ops.mesh.primitive_cylinder_add(radius=.06, depth=.03, location=foot, rotation=(math.pi / 2, 0, 0))
bpy.context.object.data.materials.append(IRON)
profile, verts, faces = ((.035, .05), (.045, -.02), (.08, -.05), (.17, -.1), (.215, -.15), (.22, -.165)), [], []
for r, z in profile:
    for i in range(48):
        a = i * math.pi / 24
        verts.append(lamp + Vector((r * math.cos(a), r * math.sin(a), z)))
for k in range(len(profile) - 1):
    for i in range(48):
        faces.append((k * 48 + i, k * 48 + (i + 1) % 48, k * 48 + 48 + (i + 1) % 48, k * 48 + 48 + i))
shade = add("shade", verts, faces, IRON, lean=False, smooth=True)
shade.modifiers.new("s", "SOLIDIFY").thickness = .006
bpy.ops.mesh.primitive_uv_sphere_add(radius=.075, location=lamp + Vector((0, 0, -.15)))
bulb = bpy.context.object
bulb.data.materials.append(plain("bulb", (1, .72, .36), .3, 0, 45))
bulb.visible_shadow = False


def light(kind, name, energy, color, loc, size=.1, aim=None):
    d = bpy.data.lights.new(name, kind)
    d.energy, d.color = energy, color
    if kind == "SUN":
        d.angle = size
    elif kind == "AREA":
        d.size = size
    else:
        d.shadow_soft_size = size
    o = bpy.data.objects.new(name, d)
    o.location = loc
    if aim:
        o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(o)


light("POINT", "lamp", 170, (1, .68, .36), lamp + Vector((0, -.02, -.17)), .07)
light("SUN", "moon", .5, (.5, .66, 1), (6, -3, 7), .02, (0, 0, 0))
light("AREA", "post", 14, (1, .72, .45), (3.4, -2.6, 1.6), .5, (2, 0, .9))      # so the post shows
light("AREA", "rim", 420, (.42, .58, 1), (-5, 5.5, 5), 3, (0, 1, 2))

# night sky: a little lighter toward the ground
world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wc, ws = wn.new("ShaderNodeTexCoord"), wn.new("ShaderNodeSeparateXYZ")
wr = ramp(wn, (.0, (.05, .075, .13)), (.18, (.022, .036, .075)), (.6, (.006, .01, .025)))
wl.new(wc.outputs["Generated"], ws.inputs[0])
wl.new(ws.outputs["Z"], wr.inputs[0])
wl.new(wr.outputs[0], wn["Background"].inputs[0])

cam = bpy.data.cameras.new("c")
cam.lens = 61
co = bpy.data.objects.new("c", cam)
co.location = (2.5, -6.9, 1.45)
co.rotation_euler = (Vector((.4, 0, 1.6)) - co.location).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(co)
scene.camera = co

scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
for kind in ("OPTIX", "CUDA"):
    try:
        prefs.compute_device_type = kind
        prefs.get_devices()
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = True
            scene.cycles.device = "GPU"
            break
    except TypeError:
        pass
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.render.resolution_x = scene.render.resolution_y = SIZE
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = .5
scene.render.filepath = OUT
bpy.ops.render.render(write_still=True)

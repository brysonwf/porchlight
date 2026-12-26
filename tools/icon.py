"""Renders Porchlight's icon: an ancient porch that somebody looks after, square and sound, its wood worn and oiled. It is night,
its door stands open, light falls out, and it shines between the slats of the shutters. Its outline is that of the other icons on the dock
(the hard drive, Doorman): narrow above, wide below, a thick front, seen by the hard drive's camera. Blender as a Python module
(pip install bpy), the scans named in icon_materials.py in tex/:
  python icon.py OUT.png [SAMPLES] [SIZE]      then  sh tools/icon.sh OUT.png
Space, in pixels of the 256 pixel icon: x to the right, h up, z towards you; the front edge is z = 170."""
import math, random, sys
import bpy
from mathutils import Vector
from icon_materials import lamplight, lit_glass, plain, scan

OUT, SAMPLES, SIZE = sys.argv[1], int((sys.argv[2:] or [96])[0]), int((sys.argv[3:] or [1024])[0])
random.seed(5)
R = random.uniform
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

DOOR_H = 54                                      # how high the doorway is; it is 21 wide
# the camera looks down past the roof's edge, so a higher door needs a lower floor and a wall nearer to you to show whole
FLOOR, WALL_Z, W = 26 - (DOOR_H - 44) / 5, 136 + (DOOR_H - 44), 80      # the porch floor, the front wall, half its width
UPW, FWD = FLOOR + DOOR_H - 70, WALL_Z - 138     # what belongs to the wall moves along with it
EAVE_H, EAVE_Z, EAVE_X = 105, 166, 97             # the roof's lower edge
RIDGE_H, RIDGE_Z, RIDGE_X = 123.8, 128, 71        # and its ridge: seen by this camera its top is at y = 34, like the hard drive's

WALL = scan("wall", "rough_wood", 1.5, (.94, .74, .56), .75, .12, .55, 1.2)
SHAKE = scan("shake", "rough_wood", 1.3, (.94, .8, .68), .72, .24, .8, 1.25)
BEAM = scan("beam", "rough_wood", 1.5, (1, .74, .52), .95, .1, .5, 1.05)
DECK = scan("deck", "rough_wood", 1.5, (.94, .78, .62), .8, .12, .5, 1.05)
DOOR = scan("door", "rough_wood", 1.5, (1, .6, .36), 1, .05, .5, 1.05)
BRICK = scan("brick", "rust_coarse_01", 1.4, (.72, .46, .4), .7, .2, .6, 1.3)
BLACK = plain("black", (.002, .002, .003), 1)
IRON = plain("iron", (.03, .034, .04), .4, .8)
BRASS = plain("brass", (.8, .5, .16), .25, 1)


def at(p):
    x, h, z = p
    return Vector((x / 100, -z / 100, h / 100))


def add(name, verts, faces, mat, uvs=None, smooth=False, bevel=0, thick=0):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(at(v)) for v in verts], [], faces)
    if uvs:
        layer = me.uv_layers.new()
        for loop in me.loops:
            layer.data[loop.index].uv = uvs[loop.vertex_index]
    elif len(verts) == 4:
        layer, u, v = me.uv_layers.new(), R(0, 9), R(0, 9)
        for loop in me.loops:
            layer.data[loop.index].uv = (u + (0, .4, .4, 0)[loop.vertex_index], v + (0, 0, .5, .5)[loop.vertex_index])
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    if thick:
        o.modifiers.new("s", "SOLIDIFY").thickness = thick / 100
    if bevel:
        m = o.modifiers.new("b", "BEVEL")
        m.width, m.segments, m.limit_method = bevel / 100, 3, "ANGLE"
    return o


def board(a, b, width, thick, mat, face=(0, 0, 1), warp=None, bevel=.6, wobble=.05):
    """a plank from a to b, its broad side looking toward `face`"""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    n = (Vector(face) - d * Vector(face).dot(d)).normalized()
    s = d.cross(n)
    steps, verts, uvs, faces = 6, [], [], []
    u0, v0 = R(0, 50), R(0, 50)
    for i in range(steps + 1):
        c = a.lerp(b, i / steps) + s * R(-wobble, wobble)
        w, v = width / 2 + R(-wobble, wobble), v0 + (b - a).length * i / steps / 100
        for k, (x, y) in enumerate(((-1, 0), (1, 0), (1, 1), (-1, 1))):
            q = c + s * w * x + n * thick * y
            verts.append(warp(tuple(q)) if warp else tuple(q))
            uvs.append((u0 + (0, width, width + thick, -thick)[k] / 100, v))
    for i in range(steps):
        for k in range(4):
            j = (k + 1) % 4
            faces.append((i * 4 + k, i * 4 + j, i * 4 + 4 + j, i * 4 + 4 + k))
    faces += [(3, 2, 1, 0), tuple(steps * 4 + k for k in range(4))]
    return add("board", verts, faces, mat, uvs, bevel=bevel)


def quad(p, mat, warp=None):
    return add("quad", [warp(q) if warp else q for q in p], [tuple(range(len(p)))], mat)


def nail(p):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=.012, location=at(p))
    bpy.context.object.data.materials.append(IRON)


# --- the porch floor: the thick front every icon on the dock has ---
prof = []
for i in range(9):                               # rounded lower corners, like the hard drive's
    a = math.pi / 2 * i / 8
    prof.append((94 - 11 + 11 * math.sin(a), 11 - 11 * math.cos(a)))
prof = [(-x, h) for x, h in prof[::-1]] + prof + [(94, FLOOR - 3), (-94, FLOOR - 3)]
n = len(prof)
add("slab", [(x, h, 170) for x, h in prof] + [(x, h, 40) for x, h in prof],
    [tuple(range(n))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], BEAM,
    [(x / 260 + 3, h / 100) for x, h in prof] * 2, bevel=1)
for i in range(14):                              # skirting boards between the rounded corners, under one long sill
    board((-76.4 + i * 11.75, .6, 169.6), (-76.4 + i * 11.75, FLOOR - 8, 169.6), 11.2, 1.6, BEAM)
board((-94, FLOOR - 5.6, 169.4), (94, FLOOR - 5.6, 169.4), 6.4, 3.4, BEAM, bevel=1)
for i in range(16):                              # floor boards
    board((-88 + i * 11.75, FLOOR - 3, 60), (-88 + i * 11.75, FLOOR - 3, 173), 11.3, 3, DECK, (0, 1, 0), bevel=.7)

# --- the front wall ---
DX0, DX1, TOP = 1.5, 22.5, FLOOR + DOOR_H        # the doorway
h = FLOOR + 4
while h < 106:                                   # clapboards, each lapping over the one below
    for a, b in ((-W, DX0 - 4), (DX1 + 4, W)) if h < TOP + 4 else ((-W, W),):
        board((a, h, WALL_Z), (b, h, WALL_Z), 8.6, 2, WALL, (0, -.16, 1), bevel=.4)
    h += 7.4
for a, b in ((-W, DX0 - 2), (DX1 + 2, W)):
    quad([(a, FLOOR, WALL_Z - .6), (b, FLOOR, WALL_Z - .6), (b, 107, WALL_Z - .6), (a, 107, WALL_Z - .6)], BLACK)
for s in (-1, 1):                                # side walls
    quad([(s * W, FLOOR, WALL_Z), (s * W, 100, WALL_Z), (s * W, 88, 82), (s * W, FLOOR, 82)], WALL)
for a, b in (((-34, 82), (62, 82)), ((-34, 82), (-34, WALL_Z - 1)), ((62, WALL_Z - 1), (62, 82))):           # the room behind it
    quad([(a[0], FLOOR, a[1]), (b[0], FLOOR, b[1]), (b[0], 88 if b[1] == 82 else 104, b[1]), (a[0], 88 if a[1] == 82 else 104, a[1])], DECK)
for i in range(int((WALL_Z - 77) / 7.6)):        # its floor runs across, or it would look like a shut door
    board((-34, FLOOR - 3, 84 + i * 7.6), (62, FLOOR - 3, 84 + i * 7.6), 7.3, 3, DECK, (0, 1, 0), None)
for x in (DX0 - 2.5, DX1 + 2.5):
    board((x, FLOOR, WALL_Z + 2), (x, TOP + 2, WALL_Z + 2), 5, 3.4, BEAM)
board((DX0 - 7, TOP + 2.1, WALL_Z + 2), (DX1 + 7, TOP + 2.1, WALL_Z + 2), 5, 4, BEAM)

board((DX0 - 4, FLOOR + 1, WALL_Z + 1), (DX1 + 4, FLOOR + 1, WALL_Z + 1), 10, 3.4, BEAM, (0, 1, 0))         # the doorstep

# the door, half open: it opens inwards, so its outer face shows; a frame around two panels, a knob
turn = math.radians(52)
nrm = (math.sin(turn), 0, math.cos(turn))
LEAF, LOW = DX1 - DX0 - 1, FLOOR + .8
LOCK = LOW + .47 * (TOP - LOW)                   # the middle rail; the knob is a little below it


def leaf(u, h, out=0):
    """a point on the door: u from its hinges, h up, `out` from its face"""
    return DX0 + .5 + math.cos(turn) * u + nrm[0] * out, h, WALL_Z - math.sin(turn) * u + nrm[2] * out


quad([leaf(0, LOW), leaf(LEAF, LOW), leaf(LEAF, TOP), leaf(0, TOP)], DOOR)
for u in (2, LEAF - 2):                          # upright parts, then the rails between them
    board(leaf(u, LOW), leaf(u, TOP), 4, 2.4, DOOR, nrm, bevel=.4)
for h, wide in ((LOW + 3, 6), (LOCK, 4.6), (TOP - 2.4, 4.8)):
    board(leaf(4, h), leaf(LEAF - 4, h), wide, 2.2, DOOR, nrm, bevel=.4)
for lo, hi in ((LOW + 6, LOCK - 2.3), (LOCK + 2.3, TOP - 4.8)):                                 # the panels, raised in the middle
    board(leaf(LEAF / 2, lo + 1.6), leaf(LEAF / 2, hi - 1.6), LEAF - 11.2, 1.5, DOOR, nrm, bevel=.8)
board(leaf(LEAF - 2.2, LOCK - 7.4, 2.3), leaf(LEAF - 2.2, LOCK + .4, 2.3), 2.8, .5, IRON, nrm, bevel=.2)
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=.018, location=at(leaf(LEAF - 2.2, LOCK - 3, 4.4)))
bpy.context.object.data.materials.append(BRASS)

# windows with fitted shutters; someone is at home
for cx in (-51, 61):
    quad([(cx - 13, 45 + UPW, WALL_Z + 2.3), (cx + 13, 45 + UPW, WALL_Z + 2.3), (cx + 13, 72 + UPW, WALL_Z + 2.3), (cx - 13, 72 + UPW, WALL_Z + 2.3)],
         lamplight("inside%d" % cx, at((cx, 58 + UPW, WALL_Z + 2.3)), .26, (1, .3, .03), (.4, .04, .002), 1.1))
    for x in (cx - 14.5, cx + 14.5):
        board((x, 41 + UPW, WALL_Z + 2), (x, 74 + UPW, WALL_Z + 2), 4.6, 4, BEAM)
    board((cx - 17, 73 + UPW, WALL_Z + 2), (cx + 17, 73 + UPW, WALL_Z + 2), 5, 4.2, BEAM)
    board((cx - 18.5, 43 + UPW, WALL_Z + 2), (cx + 18.5, 43 + UPW, WALL_Z + 2), 4, 6.5, BEAM)                   # the sill
    for i in range(4):                           # fitted slats, light between them
        board((cx - 12.6, 48.4 + UPW + i * 6.6, WALL_Z + 3.6), (cx + 12.6, 48.4 + UPW + i * 6.6, WALL_Z + 3.6), 4.9, 1.4, WALL, bevel=.5)

# --- the porch's posts and front beam ---
for s in (-1, 1):
    x = s * 86
    board((x, FLOOR, 160), (x, EAVE_H - 4, 160), 8, 8, BEAM, bevel=1.2)
    board((x, FLOOR, 159), (x, FLOOR + 5, 159), 11, 10, BEAM, bevel=1)
    board((x - s * 2, EAVE_H - 27, 162), (x - s * 21, EAVE_H - 6, 162), 5, 4.5, BEAM, bevel=1)
    for a, h in ((4.2, EAVE_H - 24.5), (18.6, EAVE_H - 8.6)):                                        # the pegs that hold the brace
        nail((x - s * a, h, 166.8))
board((-93, EAVE_H - 6, 159), (93, EAVE_H - 6, 159), 8, 7, BEAM, bevel=1)


# --- the roof: hipped, so its outline is the hard drive's ---
def eave(t):
    """along the lower edge, t from -1 to 1"""
    return EAVE_X * t, EAVE_H, EAVE_Z


def ridge(t):
    return RIDGE_X * t, RIDGE_H, RIDGE_Z


def slope(t, v, up=0):
    a, b = eave(t), ridge(t)
    return tuple(p + (q - p) * v + (up if i == 1 else 0) for i, (p, q) in enumerate(zip(a, b)))


UP = (0, EAVE_Z - RIDGE_Z, RIDGE_H - EAVE_H)              # the way the front slope faces
quad([slope(-1, 0, -1), slope(1, 0, -1), slope(1, 1, -1), slope(-1, 1, -1)], BLACK)
quad([(-RIDGE_X, RIDGE_H - 1, RIDGE_Z), (RIDGE_X, RIDGE_H - 1, RIDGE_Z), (W, 89, 80), (-W, 89, 80)], BLACK)      # the back, out of sight
ROWS = 7
for row in range(ROWS):                          # split shingles, row over row, every one in its place
    v, t = row / ROWS, -1
    while t < .995:
        w = min(R(.055, .085), 1 - t)
        w = 1 - t if 1 - t - w < .03 else w
        m, wide = t + w / 2, w * (EAVE_X + (RIDGE_X - EAVE_X) * v) - .45
        board(slope(m, v - .035 + R(-.006, .006), 2.4), slope(m, min(1, v + 1.5 / ROWS), .3), wide, 1.5, SHAKE, UP, bevel=.35)
        t += w
for s in (-1, 1):                                # a board along both edges and the ridge
    a, b = eave(s), ridge(s)
    board((a[0], a[1] + 1, a[2] + 2), (b[0], b[1] + 2.5, b[2]), 6, 2.6, BEAM, (s * .3, 1, .5), bevel=.8)
board((-RIDGE_X - 1, RIDGE_H + 1.5, RIDGE_Z + 3), (RIDGE_X + 1, RIDGE_H + 1.5, RIDGE_Z + 3), 7, 2.6, BEAM, (0, .5, 1), bevel=.8)
board((-RIDGE_X - 1, RIDGE_H + 4.5, RIDGE_Z), (RIDGE_X + 1, RIDGE_H + 4.5, RIDGE_Z), 7, 2.2, BEAM, (0, 1, .1), bevel=.8)
board((-EAVE_X, EAVE_H - 2.5, EAVE_Z - 2), (EAVE_X, EAVE_H - 2.5, EAVE_Z - 2), 6, 2.6, BEAM, bevel=.7)

# --- a dormer and a chimney ---
bx, bh, bz = slope(.2, .2)
w, tall = 16.5, 14.5
peak = tall + w * .72


def put(p):
    return bx + p[0], bh + p[1], bz + p[2]


quad([put(q) for q in ((-w, -6, 0), (w, -6, 0), (w, tall, 0), (0, peak, 0), (-w, tall, 0))], BLACK)
for i in range(7):                               # its clapboards, shorter towards the peak
    h = -3 + i * 5
    half = min(w, (peak - h - 2) / .72)
    board(put((-half, h, 0)), put((half, h, 0)), 5.6, 1.4, WALL, (0, -.16, 1), bevel=.3)
quad([put(q) for q in ((-8, 1, 2.2), (8, 1, 2.2), (8, 16, 2.2), (-8, 16, 2.2))],
     lamplight("attic", at(put((0, 7, 2.2))), .16, (1, .3, .03), (.7, .1, .006), 1.25))
for x, wide in ((-9, 3), (0, 1.4), (9, 3)):
    board(put((x, 0, 2)), put((x, 17, 2)), wide, 1.8, BEAM, bevel=.3)
for h, wide, half in ((0, 3, 11), (8.5, 1.4, 8), (17, 3, 11)):
    board(put((-half, h, 2)), put((half, h, 2)), wide, 2, BEAM, bevel=.3)
for s in (-1, 1):
    n = Vector((s * .72, 1, 0))
    under = [(0, peak + 1, 4), (s * (w + 4), peak + 1 - (w + 4) * .72, 4), (s * (w + 4), peak + 1 - (w + 4) * .72, -31), (0, peak + 1, -31)]
    quad([put(q) for q in under], SHAKE)
    for i in range(5):                           # its roof: long shingles laid like the big one's
        a, b = (1 - (i + .1) / 5) * (w + 5), (1 - (i + 1.35) / 5) * (w + 5)
        for k in range(4):
            z = 6 - k * 10 - (i % 2) * 1.5
            lo, hi = (put((s * a, peak + 2.6 - a * .72, z - 4.6)), put((s * max(b, 0), peak + 1.6 - max(b, 0) * .72, z - 4.6)))
            board(lo, hi, 9.6, 1.4, SHAKE, n, bevel=.3)
    board(put((0, peak + .4, 5)), put((s * (w + 5), peak + .4 - (w + 5) * .72, 5)), 3.8, 2, BEAM, bevel=.4)
board(put((0, peak + 4, 7)), put((0, peak + 4, -32)), 4.6, 1.6, BEAM, (0, 1, 0), bevel=.6)
for i in range(6):                               # bricks in their courses, and a cap
    h, wide = 116 + i * 4.4, 9 if i == 5 else 7
    for j in range(3 if i % 2 else 2):
        edge = [-wide, -wide / 3, wide / 3, wide] if i % 2 else [-wide, 0, wide]
        lo, hi = -48 + edge[j] + .2, -48 + edge[j + 1] - .2
        v = [(a, b, c) for a in (lo, hi) for b in (h, h + 4.1) for c in (136 - wide, 136 + wide)]
        add("brick", v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], BRICK, bevel=.4)

# --- the porch light: a small caged lantern, tucked up under the roof ---
lx, lh, lz = -26, EAVE_H - 19, 160
bpy.ops.mesh.primitive_cylinder_add(radius=.005, depth=.16, location=at((lx, lh + 13, lz)))
bpy.context.object.data.materials.append(IRON)
for r, top, low in ((4.2, 6.6, 4.8), (2.5, 8.2, 6.6), (2.6, -5.2, -6.4)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r / 100, depth=(top - low) / 100, vertices=48, location=at((lx, lh + (top + low) / 2, lz)))
    bpy.context.object.data.materials.append(IRON)
for spin in (.35, 1.4, 2.45, None):              # its wire cage
    bpy.ops.mesh.primitive_torus_add(major_radius=.055, minor_radius=.003, major_segments=48, location=at((lx, lh, lz)),
                                     rotation=(0, 0, 0) if spin is None else (math.pi / 2, 0, spin))
    bpy.context.object.data.materials.append(IRON)
bpy.ops.mesh.primitive_uv_sphere_add(radius=.049, segments=48, ring_count=24, location=at((lx, lh, lz)))
bulb = bpy.context.object
bulb.data.materials.append(lit_glass("bulb", (1, .62, .17), (1, .16, .008), 2.2))
bulb.visible_shadow = False
for f in bulb.data.polygons:
    f.use_smooth = True


def light(kind, energy, color, p, size, aim=None, wide=80):
    d = bpy.data.lights.new("l", kind)
    d.energy, d.color = energy, color
    if kind == "AREA":
        d.size = size
    else:
        d.shadow_soft_size = size
    if kind == "SPOT":
        d.spot_size, d.spot_blend = math.radians(wide), .6
    o = bpy.data.objects.new("l", d)
    o.location = at(p)
    if aim:
        o.rotation_euler = (at(aim) - at(p)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(o)


light("POINT", 1.6, (1, .52, .17), (lx, lh - 1, lz - 4 + FWD / 2), .06)
light("SPOT", 40, (1, .48, .13), (lx, lh - 7, lz - 4 + FWD / 2), .05, (lx - 6, FLOOR, 150 + FWD / 2), 88)     # its pool on the boards
light("POINT", 21, (1, .42, .1), (24, 72 + UPW, 112 + FWD), .06)                                   # the room: it falls out through the door
light("SPOT", 330, (1, .42, .1), (21, 82 + UPW, 104 + FWD), .035, (18, FLOOR, 150 + FWD), 84)
light("AREA", 210, (.74, .83, 1), (-200, 480, 260), 1.2, (0, 70, 110))                 # the moon, high on the left
light("AREA", 230, (.5, .68, 1), (120, 360, -260), 2.4, (0, 100, 90))                  # and its cold edge from behind
light("AREA", 80, (.72, .8, 1), (330, 200, 420), 3, (0, 40, 140))

world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (.4, .5, .68, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = .1

# the hard drive's camera: h 482, z 660, 563 pixels of focal length, upright, shifted down
cam = bpy.data.cameras.new("c")
cam.sensor_width, cam.lens, cam.shift_y = 36, 36 * 563 / 256, -(335.6 + 128) / 256
co = bpy.data.objects.new("c", cam)
co.location, co.rotation_euler = at((0, 482, 660)), (math.pi / 2, 0, 0)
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
scene.cycles.samples, scene.cycles.use_denoising = SAMPLES, True
scene.render.film_transparent = True
scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGBA"
scene.render.resolution_x = scene.render.resolution_y = SIZE
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = .8
scene.render.filepath = OUT
bpy.ops.render.render(write_still=True)

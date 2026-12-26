"""Renders Porchlight's icon: a frightening old house, cold, black and crooked - and yet its porch light is on and its door stands
open. Its outline is that of the other icons on the dock (the hard drive, Doorman): narrow above, wide below, a thick front,
seen by the hard drive's camera. Blender as a Python module (pip install bpy), the scans named in icon_materials.py in tex/:
  python icon.py OUT.png [SAMPLES] [SIZE]      then  sh tools/icon.sh OUT.png
Space, in pixels of the 256 pixel icon: x to the right, h up, z towards you; the front edge is z = 170."""
import math, os, random, sys
import bpy
from mathutils import Vector
from icon_materials import lamplight, lit_glass, plain, scan

OUT, SAMPLES, SIZE = sys.argv[1], int((sys.argv[2:] or [96])[0]), int((sys.argv[3:] or [1024])[0])
LOOK = os.environ.get("ICON_LOOK", "")             # who is at home: "figure" behind the boards, "eyes" in it too, or nobody
random.seed(5)
R = random.uniform
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

FLOOR, WALL_Z, W = 26, 138, 80                   # the porch floor, the front wall, half its width
EAVE_H, EAVE_Z, EAVE_X = 105, 166, 97             # the roof's lower edge
RIDGE_H, RIDGE_Z, RIDGE_X = 136, 104, 70          # and its ridge

OLD = scan("old", "rough_wood", 1.5, (.62, .68, .78), .5, .38, .55, 1.3)
DECK = scan("deck", "rough_wood", 1.5, (.82, .76, .72), .62, .3, .8, 1.3)
DOOR = scan("door", "rough_wood", 1.5, (1, .2, .13), .9, .15, 1, 1.2)
NEWER = scan("newer", "rough_wood", 1.7, (1, .88, .72), 1.05, .2, .9, 1.2)
TIN = scan("tin", "rusty_metal_04", .8, (.62, .68, .8), .8, .12, .7, 1, .55, (.25, .8))
RUST = scan("rust", "rust_coarse_01", .9, (.95, .62, .48), .7, .1, 1, 1, .1, (.5, 1))
BRICK = scan("brick", "rust_coarse_01", 1.4, (.6, .4, .38), .55, .35, .9, 1.4)
BLACK, GLASS = plain("black", (.002, .002, .003), 1), plain("glass", (.02, .03, .045), .06)
EYES = plain("eyes", (1, .5, .2), .3, 0, .22)
IRON = plain("iron", (.03, .034, .04), .4, .8)


def at(p):
    x, h, z = p
    return Vector((x / 100, -z / 100, h / 100))


def crooked(p):
    """what stands on the porch leans a little, and the right side has sunk"""
    x, h, z = p
    up = max(0, h - FLOOR)
    return x + up * .07 * math.sin(h / 23), h - .045 * x * min(1, up / 60), z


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


def board(a, b, width, thick, mat, face=(0, 0, 1), warp=crooked, bevel=.5, wobble=.25):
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


def quad(p, mat, warp=crooked):
    return add("quad", [warp(q) if warp else q for q in p], [tuple(range(len(p)))], mat)


def nail(p):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=.012, location=at(crooked(p)))
    bpy.context.object.data.materials.append(IRON)


def nailed(x0, h0, x1, h1, width, mat, z):
    board((x0, h0, z), (x1, h1, z), width, 2, mat)
    d = Vector((x1 - x0, h1 - h0)).normalized()
    for x, h, s in ((x0, h0, 4), (x1, h1, -4)):
        nail((x + d.x * s, h + d.y * s, z + 2.2))


# --- the porch floor: the thick front every icon on the dock has ---
prof = []
for i in range(9):                               # rounded lower corners, like the hard drive's
    a = math.pi / 2 * i / 8
    prof.append((94 - 11 + 11 * math.sin(a), 11 - 11 * math.cos(a)))
prof = [(-x, h) for x, h in prof[::-1]] + prof + [(94, FLOOR - 3), (-94, FLOOR - 3)]
n = len(prof)
add("slab", [(x, h, 170) for x, h in prof] + [(x, h, 40) for x, h in prof],
    [tuple(range(n))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], OLD,
    [(x / 260 + 3, h / 100) for x, h in prof] * 2, bevel=1)
x = -83
while x < 82:                                    # skirting boards between the rounded corners
    w = min(R(9, 13), 83 - x)
    board((x + w / 2, R(.3, 1.6), 169.6), (x + w / 2, FLOOR - 3, 169.6), w - .7, 1.8, OLD, warp=None, wobble=.12, bevel=.35)
    x += w
x = -94
while x < 93:                                    # floor boards; two have fallen through
    w = min(R(11, 14), 94 - x)
    gone = {-1: (150, 161), 1: (146, 158)}.get(1 if 56 < x < 69 else -1 if -70 < x < -57 else 0)
    for z0, z1 in ((60, gone[0]), (gone[1], 171.5)) if gone else ((60, 171.5 + R(-.6, .8)),):
        board((x + w / 2, FLOOR - 3, z0), (x + w / 2 + R(-.3, .3), FLOOR - 3, z1), w - .9, 3, DECK, (0, 1, 0), None)
    if gone:
        quad([(x, FLOOR - 2.5, gone[0] - 4), (x + w, FLOOR - 2.5, gone[0] - 4), (x + w, FLOOR - 2.5, gone[1] + 4), (x, FLOOR - 2.5, gone[1] + 4)], BLACK, None)
    x += w

# --- the front wall ---
DX0, DX1, TOP = -14, 36, 90                      # the doorway
x = -W
while x < W - 1:
    w = min(R(9.5, 12.5), W - x)
    if x < DX1 and x + w > DX0:                  # over the door only
        board((x + w / 2, TOP, WALL_Z), (x + w / 2, 107, WALL_Z), w - .9, 2, OLD)
    else:
        board((x + w / 2, FLOOR + R(0, 1.5), WALL_Z + R(-.4, .4)), (x + w / 2, 107, WALL_Z + R(-.4, .4)), w - .9, 2, OLD)
    x += w
for a, b in ((-W, DX0 - 2), (DX1 + 2, W)):
    quad([(a, FLOOR, WALL_Z - .6), (b, FLOOR, WALL_Z - .6), (b, 107, WALL_Z - .6), (a, 107, WALL_Z - .6)], BLACK)
for s in (-1, 1):                                # side walls
    quad([(s * W, FLOOR, WALL_Z), (s * W, 100, WALL_Z), (s * W, 100, 50), (s * W, FLOOR, 50)], OLD)
for a, b in (((-34, 82), (62, 82)), ((-34, 82), (-34, 137)), ((62, 137), (62, 82))):           # the room behind it
    quad([(a[0], FLOOR, a[1]), (b[0], FLOOR, b[1]), (b[0], 104, b[1]), (a[0], 104, a[1])], NEWER, None)
for i in range(8):                               # its floor runs across, or it would look like a shut door
    board((-34, FLOOR - 3, 84 + i * 7.6), (62, FLOOR - 3, 84 + i * 7.6), 7, 3, NEWER, (0, 1, 0), None)
for x in (DX0 - 3, DX1 + 3):
    board((x, FLOOR, WALL_Z + 1.5), (x, TOP + 2, WALL_Z + 1.5), 6.5, 3, DECK)
board((DX0 - 8, TOP + 3, WALL_Z + 1.5), (DX1 + 8, TOP + 1.5, WALL_Z + 1.5), 7, 3.5, DECK)

board((DX0 - 4, FLOOR + 1, WALL_Z + 1), (DX1 + 4, FLOOR + 1, WALL_Z + 1), 9, 3.2, OLD, (0, 1, 0))         # the doorstep

# the door, ajar: it opens inwards
turn = math.radians(64)
ux, uz = math.cos(turn), -math.sin(turn)
nrm = (math.sin(turn), 0, math.cos(turn))
for i in range(4):
    u = 6 + i * 12
    board((DX0 + ux * u, FLOOR + .5, WALL_Z + uz * u), (DX0 + ux * u, TOP, WALL_Z + uz * u), 11.6, 1.8, DOOR, nrm)
for h in (38, 72):
    board((DX0 + ux + nrm[0] * 1.8, h, WALL_Z + uz + nrm[2] * 1.8), (DX0 + ux * 46.5 + nrm[0] * 1.8, h, WALL_Z + uz * 46.5 + nrm[2] * 1.8), 7, 1.6, DOOR, nrm)

# windows, smashed and boarded up; someone is at home
def someone(cx, foot, size, z, eyes):
    """body, shoulders and head, dark against the light, perhaps with a glint of eyes"""
    before = random.getstate()                   # the rest of the house stays the same with or without them
    head = [(4.1 * math.cos(math.radians(a)), 24 + 5.4 * math.sin(math.radians(a))) for a in range(0, 360, 20)]
    for k, part in enumerate(([(-8, 0), (8, 0), (8, 13), (-8, 13)], [(-8, 13), (8, 13), (6.4, 16), (2.2, 18), (-2.2, 18), (-6.4, 16)],
                              [(-2, 17), (2, 17), (2, 21), (-2, 21)], head)):
        quad([(cx + x * size, foot + h * size, z + k * .05) for x, h in part], BLACK, None)
    for x in (-1.5, 1.5) if eyes else ():
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=.0033 * size, location=at((cx + x * size, foot + 25.6 * size, z + .3)))
        bpy.context.object.data.materials.append(EYES)
    random.setstate(before)


for cx, planks in ((-50, ((-69, 77, -31, 73, DECK), (-69, 48, -32, 52, DECK), (-67, 51, -33, 75, DECK))),
                   (60, ((44, 74, 78, 79, DECK), (45, 73, 75, 49, DECK)))):
    quad([(cx - 14, 45, WALL_Z + 2.3), (cx + 14, 45, WALL_Z + 2.3), (cx + 14, 80, WALL_Z + 2.3), (cx - 14, 80, WALL_Z + 2.3)],
         lamplight("inside%d" % cx, at((cx + 3, 58, WALL_Z + 2.3)), .26, (1, .3, .03), (.4, .04, .002), .85))
    if LOOK in ("figure", "eyes") and cx < 0:
        someone(-54.5, 36.5, 1.15, WALL_Z + 2.6, LOOK == "eyes")
    for x in (cx - 15.5, cx + 15.5):
        board((x, 42, WALL_Z + 2), (x, 83, WALL_Z + 2), 5, 2.5, DECK)
    for h in (43, 82):
        board((cx - 18, h, WALL_Z + 2), (cx + 18, h, WALL_Z + 2), 5, 3, DECK)
    for tri in (((-14, 45), (-14, 62), (-6, 45)), ((14, 45), (3, 45), (14, 56))):
        quad([(cx + a, h, WALL_Z + 2.8) for a, h in tri], GLASS)
    for i, (x0, h0, x1, h1, mat) in enumerate(planks):
        nailed(x0, h0, x1, h1, 8, mat, WALL_Z + 5 + i * 1.6 * (i > 1))
nailed(45, 34, 76, 37, 7.5, DECK, WALL_Z + 2.4)

# --- the porch's posts and front beam ---
for x, tip in ((-88, 6), (87, 6)):
    board((x, FLOOR, 162), (x + tip, EAVE_H - x * .05, 162), 7.5, 7, DECK, warp=None)
    s = -1 if x > 0 else 1
    board((x + tip + s * 2, EAVE_H - 24, 164), (x + tip + s * 22, EAVE_H - 3, 164), 5, 4, DECK, warp=None)


# --- the roof: hipped, so its outline is the hard drive's ---
def eave(t):
    """along the lower edge, t from -1 to 1: it sags in the middle and has sunk at the right"""
    return EAVE_X * t, EAVE_H - 4.5 * math.cos(t * math.pi / 2) - 5 * t, EAVE_Z


def ridge(t):
    return RIDGE_X * t - 2, RIDGE_H - 6 * math.cos(t * math.pi / 2) - 4 * t, RIDGE_Z


def slope(t, v, up=0):
    a, b = eave(t), ridge(t)
    return tuple(p + (q - p) * v + (up if i == 1 else 0) for i, (p, q) in enumerate(zip(a, b)))


def sheet(t0, t1, v0, v1, mat, lift=0, holes=(), ribs=21):
    """corrugated tin on the front slope; holes: (t, v, size)"""
    verts, faces, nu, nv = [], [], int(170 * (t1 - t0)), 26
    for i in range(nu + 1):
        t = t0 + (t1 - t0) * i / nu
        for j in range(nv + 1):
            verts.append(slope(t, v0 + (v1 - v0) * j / nv, lift + 1.2 * math.sin(t * math.pi * ribs)))
    for i in range(nu):
        for j in range(nv):
            t, v = t0 + (t1 - t0) * (i + .5) / nu, v0 + (v1 - v0) * (j + .5) / nv
            if any(math.hypot((t - a) * 1.25, v - b) < c * (1 + .3 * math.sin(5 * math.atan2(v - b, t - a) + a * 9)) for a, b, c in holes):
                continue
            k = i * (nv + 1) + j
            faces.append((k, k + nv + 1, k + nv + 2, k + 1))
    u0, w0 = R(0, 9), R(0, 9)
    uvs = [(u0 + (t0 + (t1 - t0) * i / nu) * .95, w0 + (v0 + (v1 - v0) * j / nv) * .8) for i in range(nu + 1) for j in range(nv + 1)]
    add("tin", verts, faces, mat, uvs, smooth=True, thick=.9)
    for v in (.1, .52, .93):                     # screws
        for k in range(int((t1 - t0) * ribs / 2)):
            t = (math.floor(t0 * ribs / 2) + k + 1.25) * 2 / ribs
            if t0 < t < t1 and v0 < v < v1 and not any(math.hypot((t - a) * 1.25, v - b) < c * 1.4 for a, b, c in holes):
                bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=5, radius=.009, location=at(slope(t, v, lift + 1.7)))
                bpy.context.object.data.materials.append(IRON)


HOLE = ((-.52, .42, .13),)
sheet(-1, -.2, -.03, 1.01, TIN, holes=HOLE)
sheet(-.23, .3, -.045, 1.01, TIN, .8)
sheet(.27, .62, -.02, 1.01, RUST, 0)
sheet(.59, 1, -.04, 1.01, TIN, .8)
quad([slope(-.72, .15, -5), slope(-.32, .15, -5), slope(-.32, .7, -5), slope(-.72, .7, -5)], BLACK, None)
for t in (-.6, -.46):
    board(slope(t, .05, -4), slope(t, .8, -4), 4, 2.5, NEWER, (0, 1, .5), None)
for s in (-1, 1):                                # a cap along every edge
    a, b = eave(s), ridge(s)
    board((a[0], a[1] + 1.2, a[2]), (b[0], b[1] + 1.2, b[2]), 5.5, 1.4, TIN, (s * .5, 1, .5), None, wobble=.1)
caps = [ridge(-1 + i / 4) for i in range(9)]
for a, b in zip(caps, caps[1:]):
    board((a[0], a[1] + .8, a[2]), (b[0] + .5, b[1] + .8, b[2]), 7, 1.8, TIN, (0, 1, .4), None, wobble=.1)
rim = [eave(-1 + i / 4) for i in range(9)]
for a, b in zip(rim, rim[1:]):                   # the board along the front
    board((a[0], a[1] - 5, a[2] - 3), (b[0], b[1] - 5, b[2] - 3), 8, 3, DECK, (0, 0, 1), None, wobble=0, bevel=.3)

# --- two dormers and a chimney, each crooked its own way ---
def dormer(cx, v, tip, w, tall, plank):
    bx, bh, bz = slope(cx, v)
    a = math.radians(tip)

    def put(p):
        x, h, z = p
        return bx + x * math.cos(a) + h * math.sin(a), bh + h * math.cos(a) - x * math.sin(a), bz + z
    peak = tall + w * .72
    n = 5
    for i in range(n):
        x = -w + 2 * w * (i + .5) / n
        board((x, -6, 0), (x, tall + (peak - tall) * (1 - abs(x) / w) - 1, 0), 2 * w / n - .7, 1.6, OLD, warp=put)
    quad([(-w, -6, -.5), (w, -6, -.5), (w, tall, -.5), (0, peak, -.5), (-w, tall, -.5)], BLACK, put)
    ww, h0, h1 = w * .5, tall * .2, tall * .95
    quad([(-ww, h0, 2), (ww, h0, 2), (ww, h1, 2), (-ww, h1, 2)], BLACK, put)
    quad([(-ww, h0, 2.3), (-ww * .1, h0, 2.3), (-ww, h0 + tall * .4, 2.3)], GLASS, put)
    for x in (-ww - 1.2, ww + 1.2):
        board((x, h0 - 2, 1.6), (x, h1 + 2, 1.6), 2.8, 1.8, DECK, warp=put)
    for h in (h0 - 1, h1 + 1):
        board((-ww - 3, h, 1.6), (ww + 3, h, 1.6), 2.8, 2, DECK, warp=put)
    board((*plank[:2], 4), (*plank[2:], 4), 4.6, 1.5, NEWER, warp=put)
    for s in (-1, 1):
        verts = [(0, peak + 1.5, 6), (s * (w + 5), tall - 3.2, 6), (s * (w + 5), tall - 3.2, -46), (0, peak + 1.5, -46)]
        add("top", [put(p) for p in verts], [(0, 1, 2, 3)], TIN, thick=1.4, bevel=.2)
        board((0, peak - .5, 5), (s * (w + 4.5), tall - 5, 5), 3.4, 1.6, DECK, warp=put, wobble=.1)


dormer(-.04, .34, 10, 17, 17, (-13, 17, 11, 6))
dormer(.7, .46, -13, 11, 12, (-9, 5, 9, 12))
for i in range(6):                               # shifted brick by brick
    x, h = -46 + (0, .5, -.4, .6, 1.3, .8, 1.8, 1.4)[i] - i * .5, 112 + i * 4.6
    for j in range(2):
        q = x - 4.6 + j * 9.2 + (1.6 if i % 2 else -1.6)
        lo, hi = (x - 9 if j == 0 else q - 4.6 + .3), (q + 4.6 - .3 if j == 0 else x + 9)
        v = [(a, b, c) for a in (lo, hi) for b in (h, h + 4.3) for c in (92, 108)]
        add("brick", v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], BRICK, bevel=.5)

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


light("POINT", 1.6, (1, .52, .17), (lx, lh - 1, lz - 4), .06)
light("SPOT", 40, (1, .48, .13), (lx, lh - 7, lz - 4), .05, (lx - 6, FLOOR, 150), 88)     # its pool on the boards
light("POINT", 13, (1, .42, .1), (30, 72, 118), .06)                                   # the room: it falls out through the door
light("SPOT", 185, (1, .42, .1), (14, 84, 90), .035, (12, FLOOR, 150), 84)
light("AREA", 210, (.6, .74, 1), (-200, 480, 260), 1.2, (0, 70, 110))                 # the moon, high on the left
light("AREA", 230, (.5, .68, 1), (120, 360, -260), 2.4, (0, 100, 90))                  # and its cold edge from behind
light("AREA", 46, (.55, .68, 1), (330, 200, 420), 3, (0, 40, 140))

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

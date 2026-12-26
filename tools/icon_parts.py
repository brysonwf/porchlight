"""The parts icon.py builds its house from, in inches: x to the right, h up, z towards you."""
import math
import random
import bpy
from mathutils import Vector
from icon_materials import cloth, lit_glass, pane, plain, scan

random.seed(5)
R = random.uniform
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

WALL = scan("wall", "rough_wood", 1.5, (.94, .76, .58), .85, .1, .55, 1.1)
SHAKE = scan("shake", "rough_wood", 1.3, (.94, .8, .68), .72, .24, .8, 1.25)
BEAM = scan("beam", "rough_wood", 1.5, (1, .74, .52), .95, .1, .5, 1.05)
TRIM = scan("trim", "rough_wood", 1.5, (1, .8, .6), 1.25, .06, .5, .8)
DECK = scan("deck", "rough_wood", 1.5, (.94, .78, .62), .8, .12, .5, 1.05)
DOOR = scan("door", "rough_wood", 1.5, (1, .5, .28), 1.05, .05, .5, .8)
BRICK = scan("brick", "rust_coarse_01", 1.4, (.72, .46, .4), .7, .2, .6, 1.3)
BLACK = plain("black", (.002, .002, .003), 1)
IRON = plain("iron", (.03, .034, .04), .4, .8)
BRASS = plain("brass", (.8, .5, .16), .25, 1)
GLASS = pane("glass")
CURTAIN = cloth("curtain", (.85, .74, .56))


def at(p):
    x, h, z = p
    return Vector((x / 100, -z / 100, h / 100))


def add(name, verts, faces, mat, uvs=None, smooth=False, bevel=0):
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
    if bevel:
        m = o.modifiers.new("b", "BEVEL")
        m.width, m.segments, m.limit_method = bevel / 100, 3, "ANGLE"
    return o


def board(a, b, width, thick, mat, face=(0, 0, 1), bevel=.3, wobble=.03):
    """a plank from a to b, its back on that line, its broad side looking toward `face`"""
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
            verts.append(tuple(c + s * w * x + n * thick * y))
            uvs.append((u0 + (0, width, width + thick, -thick)[k] / 100, v))
    for i in range(steps):
        for k in range(4):
            j = (k + 1) % 4
            faces.append((i * 4 + k, i * 4 + j, i * 4 + 4 + j, i * 4 + 4 + k))
    faces += [(3, 2, 1, 0), tuple(steps * 4 + k for k in range(4))]
    return add("board", verts, faces, mat, uvs, bevel=bevel)


def box(x0, x1, h0, h1, z0, z1, mat, bevel=.2):
    v = [(x, h, z) for x in (x0, x1) for h in (h0, h1) for z in (z0, z1)]
    o = add("box", v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat, bevel=bevel)
    layer, long, u, w = o.data.uv_layers.new(), sorted(range(3), key=(x0 - x1, h0 - h1, z0 - z1).__getitem__), R(0, 9), R(0, 9)
    for face, flat in zip(o.data.polygons, (0, 0, 1, 1, 2, 2)):              # the grain runs along each side's longer edge
        along, across = [k for k in long if k != flat]
        for i in face.loop_indices:
            p = v[o.data.loops[i].vertex_index]
            layer.data[i].uv = u + p[across] / 100, w + p[along] / 100
    return o


def quad(p, mat):
    return add("quad", p, [tuple(range(len(p)))], mat)


def ball(p, r, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=r / 100, location=at(p))
    bpy.context.object.data.materials.append(mat)
    for f in bpy.context.object.data.polygons:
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


def casing(x0, x1, h0, h1, z, wide=3.5):
    """the trim around an opening: two sides, and a head board with a small cap"""
    for a, b in ((x0 - wide, x0), (x1, x1 + wide)):
        box(a, b, h0, h1, z, z + 1.8, TRIM)
    box(x0 - wide - .6, x1 + wide + .6, h1, h1 + 3.6, z, z + 2.1, TRIM)
    box(x0 - wide - 1.4, x1 + wide + 1.4, h1 + 3.6, h1 + 4.5, z, z + 3, TRIM)


def door(x, floor, z, wide=36, high=80, opened=62):
    """a four panel door in its frame, hinged on the left, opening inwards; x is its left edge, z the face of the wall"""
    casing(x, x + wide, floor, floor + high, z)
    for a, b in ((x - 1, x), (x + wide, x + wide + 1)):                      # the jambs, as deep as the wall
        box(a, b, floor, floor + high, z - 5, z + .5, TRIM)
    box(x, x + wide, floor + high, floor + high + 1, z - 5, z + .5, TRIM)
    box(x - 1, x + wide + 1, floor, floor + 1, z - 5, z + 3, BEAM)           # the doorstep
    turn = math.radians(opened)
    nrm = (math.sin(turn), 0, math.cos(turn))
    leaf = wide - .4

    def on(u, h, out=0):
        """a point on the door: u from its hinges, h above the floor, `out` from its face"""
        return x + .2 + math.cos(turn) * u + nrm[0] * out, floor + h, z - 5 - math.sin(turn) * u + nrm[2] * out

    core = [on(u, h, o) for u in (0, leaf) for h in (1.2, high - .2) for o in (-1.4, -.5)]
    add("core", core, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], DOOR)
    half = leaf / 2
    for u, w in ((2.4, 4.8), (leaf - 2.4, 4.8), (half, 4.2)):                # stiles and the middle post
        board(on(u, 1.2, -.5), on(u, high - .2, -.5), w, .9, DOOR, nrm, .15)
    for h, w in ((5.6, 8.8), (36, 7.5), (high - 2.7, 5)):                    # bottom, lock and top rail
        for a, b in ((4.8, half - 2.1), (half + 2.1, leaf - 4.8)):
            board(on(a, h, -.5), on(b, h, -.5), w, .86, DOOR, nrm, .15)
    for a, b in ((4.8, half - 2.1), (half + 2.1, leaf - 4.8)):               # raised panels
        for lo, hi in ((10, 32.2), (39.8, high - 5.2)):
            board(on((a + b) / 2, lo + 1.2, -.5), on((a + b) / 2, hi - 1.2, -.5), b - a - 2.4, .6, DOOR, nrm, .4)
    board(on(leaf - 2.6, 32, .3), on(leaf - 2.6, 39, .3), 2.4, .25, BRASS, nrm, .1)
    board(on(leaf - 2.6, 36, .4), on(leaf - 2.6, 36.8, .4), .8, 1.6, BRASS, nrm, .1)
    ball(on(leaf - 2.6, 36.4, 2.6), 1.25, BRASS)


def window(x, low, z, wide=30, high=48):
    """a sash window, two panes over two in each sash, with curtains; x is its left edge, low its sill"""
    casing(x, x + wide, low, low + high, z)
    box(x - 5, x + wide + 5, low - 1.6, low, z - 4, z + 3.6, TRIM)           # the sill and the board under it
    box(x - 3.5, x + wide + 3.5, low - 5, low - 1.6, z, z + 1.4, TRIM)
    for a, b in ((x - 1, x), (x + wide, x + wide + 1)):
        box(a, b, low, low + high, z - 4, z + .5, TRIM)
    mid = low + high / 2
    for h0, h1, zz in ((mid - .8, low + high, z - 1.8), (low, mid + .8, z - 3.4)):                          # the upper sash stands outside
        for a, b in ((x, x + 2), (x + wide - 2, x + wide), (x + wide / 2 - .5, x + wide / 2 + .5)):
            box(a, b, h0, h1, zz, zz + 1.4, TRIM, .1)
        for a, b in ((h0, h0 + (2.6 if h0 == low else 1.6)), (h1 - 1.6, h1), ((h0 + h1) / 2 - .5, (h0 + h1) / 2 + .5)):
            box(x, x + wide, a, b, zz + .05, zz + 1.35, TRIM, .1)
        o = quad([(x, h0, zz + .7), (x + wide, h0, zz + .7), (x + wide, h1, zz + .7), (x, h1, zz + .7)], GLASS)
        o.visible_shadow = False
    for s, edge in ((1, x - 1), (-1, x + wide + 1)):                         # two curtains, drawn aside
        verts, n = [], 40
        for i in range(n + 1):
            for h, w in ((low + high + 1, 13), (mid, 10.5), (low + 10, 7.5), (low - 2, 9)):
                verts.append((edge + s * w * i / n, h, z - 8 + 1.1 * math.sin(i * .95)))
        add("curtain", verts, [(i * 4 + k, i * 4 + 4 + k, i * 4 + 5 + k, i * 4 + 1 + k) for i in range(n) for k in range(3)], CURTAIN, smooth=True)


def lantern(x, h, z):
    """a wall lantern, 6 x 12 inches, h its middle, z the face of the wall"""
    box(x - 2, x + 2, h - 4, h + 4, z, z + .8, IRON)                         # plate and arm
    box(x - .5, x + .5, h + 4.4, h + 5.2, z, z + 5, IRON)
    box(x - .5, x + .5, h + 1, h + 5, z + .6, z + 1.4, IRON)
    c = z + 5
    for a in (-2.6, 2.6):
        for b in (-2.6, 2.6):
            box(x + a - .4, x + a + .4, h - 5, h + 3, c + b - .4, c + b + .4, IRON, .05)
    box(x - 3, x + 3, h - 5.8, h - 5, c - 3, c + 3, IRON)
    box(x - 3.2, x + 3.2, h + 3, h + 3.6, c - 3.2, c + 3.2, IRON)
    roof = [(x - 3.2, h + 3.6, c - 3.2), (x + 3.2, h + 3.6, c - 3.2), (x + 3.2, h + 3.6, c + 3.2), (x - 3.2, h + 3.6, c + 3.2), (x, h + 6.4, c)]
    add("cap", roof, [(0, 1, 2, 3), (0, 4, 1), (1, 4, 2), (2, 4, 3), (3, 4, 0)], IRON)
    lit = box(x - 2.4, x + 2.4, h - 5, h + 3, c - 2.4, c + 2.4, lit_glass("lamp", (1, .62, .17), (1, .3, .03), 1.3), 0)
    lit.visible_shadow = False

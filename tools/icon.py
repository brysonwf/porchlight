"""Renders Porchlight's icon: an old porch that somebody looks after, square and sound, its wood worn and oiled. It is night,
its door stands open and light falls out, and there is light behind the windows. Built in real sizes, in inches: a 36 x 80 door, 30 x 48
sash windows, a porch 8 feet high and 9 deep. One camera sees all of it, 67 feet away and 24 feet up, so the roof's edge hides the top of
the door. Its outline is that of the other icons on the dock (the hard drive, Doorman): narrow above, wide below, a thick front.
Blender as a Python module (pip install bpy), the scans named in icon_materials.py in tex/:
  python icon.py OUT.png [SAMPLES] [SIZE]      then  sh tools/icon.sh OUT.png
Space: x to the right, h up from the ground, z towards you; the porch's front edge is z = 0. All parts are made for this icon."""
import math
import sys
import bpy
from icon_parts import BEAM, BLACK, BRICK, DECK, R, SHAKE, TRIM, WALL, at, board, box, door, lantern, light, quad, add, scene, window
from icon_materials import lamplight

OUT, SAMPLES, SIZE = sys.argv[1], int((sys.argv[2:] or [96])[0]), int((sys.argv[3:] or [1024])[0])

FLOOR, CEILING = 13, 13 + 96                     # the porch floor, and the underside of the beam 8 feet above it
WALL_Z, BACK = -108, -226                        # the porch is 9 feet deep; the room behind it
W = 98                                           # half the house's width
DOOR_X, DOOR_W, HEAD = -8, 36, FLOOR + 80        # the door's left edge and width; door and windows end at one height
WINDOWS = (-69, 49)                              # their left edges
EAVE_H, EAVE_Z, EAVE_X = 118, 9, 101             # the roof's lower edge
RIDGE_H, RIDGE_Z, RIDGE_X = 150, -110, 79.8        # and its ridge: its top is at y = 34 of 256 in the icon, like the hard drive's

# --- the porch floor: the thick front every icon on the dock has ---
prof = []
for i in range(9):                               # rounded lower corners, like the hard drive's
    a = math.pi / 2 * i / 8
    prof.append((100 - 10 + 10 * math.sin(a), 10 - 10 * math.cos(a)))
prof = [(-x, h) for x, h in prof[::-1]] + prof + [(100, FLOOR - 1.3), (-100, FLOOR - 1.3)]
n = len(prof)
add("slab", [(x, h, -1.5) for x, h in prof] + [(x, h, WALL_Z) for x, h in prof],
    [tuple(range(n))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], BEAM,
    [(x / 260 + 3, h / 100) for x, h in prof] * 2, bevel=.6)
for i in range(30):                              # skirting boards between the rounded corners
    board((-79.75 + i * 5.5, .4, -1.7), (-79.75 + i * 5.5, FLOOR - 4, -1.7), 5.3, 1, BEAM)
board((-100, FLOOR - 3, -1.8), (100, FLOOR - 3, -1.8), 3.6, 1.6, BEAM)
for i in range(36):                              # floor boards, 5 1/2 inches wide
    board((-98 + i * 5.6, FLOOR - 1.2, WALL_Z - 2), (-98 + i * 5.6, FLOOR - 1.2, 1), 5.45, 1.2, DECK, (0, 1, 0), .2)

# --- the front wall, with holes where the door and the windows are ---
holes = [(DOOR_X, DOOR_X + DOOR_W, FLOOR, HEAD)] + [(x, x + 30, HEAD - 48, HEAD) for x in WINDOWS]


def solid(low, high):
    """the pieces of wall between the holes, from left to right"""
    x = -W
    for a, b, lo, hi in sorted(holes):
        if lo < high and hi > low:
            yield x, a
            x = b
    yield x, W


for low, high in ((FLOOR - 1, HEAD - 48), (HEAD - 48, HEAD), (HEAD, 122)):
    for a, b in solid(low, high):
        box(a - (a > -W), b + (b < W), low, high, WALL_Z - 5, WALL_Z - .6, BLACK, 0)
h = FLOOR + 2.5
while h < 118:                                   # clapboards, 5 inches showing, each lapping over the one below
    for a, b in solid(h - 1.5, h + 1.5):
        board((a, h, WALL_Z - .6), (b, h, WALL_Z - .6), 5.8, 1, WALL, (0, .2, 1), .1)
    h += 5
door(DOOR_X, FLOOR, WALL_Z + .5, DOOR_W)
for x in WINDOWS:
    window(x, HEAD - 48, WALL_Z + .5)
lantern(-24, FLOOR + 62, WALL_Z + .5)

# --- the room behind it ---
box(-W, W, -2, FLOOR - 1.3, BACK, WALL_Z - 1, BLACK, 0)
box(-W, W, FLOOR + 104, FLOOR + 106, BACK, WALL_Z - 1, TRIM, 0)
for s in (-1, 1):
    box(s * W - 1, s * W + 1, 0, 118, BACK, WALL_Z, WALL, 0)
for i in range(22):
    board((-W + 4.5 + i * 9, FLOOR, BACK), (-W + 4.5 + i * 9, FLOOR + 104, BACK), 8.8, 1, TRIM)
box(-W, W, FLOOR, FLOOR + 6, BACK, BACK + 2, TRIM)
for i in range(20):
    board((-W, FLOOR - 1.2, WALL_Z - 5 - i * 6), (W, FLOOR - 1.2, WALL_Z - 5 - i * 6), 5.9, 1.2, DECK, (0, 1, 0))

# --- the porch's posts, 6 x 6 inches, and the beam they carry ---
for s in (-1, 1):
    x = s * 94
    box(x - 3, x + 3, FLOOR, CEILING, -9, -3, BEAM, .4)
    box(x - 4, x + 4, FLOOR, FLOOR + 7, -10, -2, BEAM, .4)
    box(x - 4, x + 4, CEILING - 4, CEILING, -10, -2, BEAM, .4)
    board((x - s * 2, CEILING - 19, -8), (x - s * 20, CEILING - 1, -8), 3.6, 3.6, BEAM)
box(-99, 99, CEILING, CEILING + 8, -10, -2, BEAM, .4)
quad([(-W, CEILING + 7, WALL_Z), (W, CEILING + 7, WALL_Z), (W, CEILING + 7, -3), (-W, CEILING + 7, -3)], TRIM)    # the porch's ceiling


# --- the roof: hipped, so its outline is the hard drive's ---
def slope(t, v, up=0):
    """a point on the front slope: t from -1 to 1 across, v from the lower edge to the ridge"""
    a, b = (EAVE_X * t, EAVE_H, EAVE_Z), (RIDGE_X * t, RIDGE_H, RIDGE_Z)
    return tuple(p + (q - p) * v + (up if i == 1 else 0) for i, (p, q) in enumerate(zip(a, b)))


UP = (0, EAVE_Z - RIDGE_Z, RIDGE_H - EAVE_H)     # the way the front slope faces
FAR = 2 * RIDGE_Z - EAVE_Z
quad([slope(-1, 0, -1), slope(1, 0, -1), slope(1, 1, -1), slope(-1, 1, -1)], BLACK)
quad([(-RIDGE_X, RIDGE_H - 1, RIDGE_Z), (RIDGE_X, RIDGE_H - 1, RIDGE_Z), (EAVE_X, EAVE_H, FAR), (-EAVE_X, EAVE_H, FAR)], BLACK)
for s in (-1, 1):
    quad([(s * EAVE_X, EAVE_H, EAVE_Z), (s * RIDGE_X, RIDGE_H - 1, RIDGE_Z), (s * EAVE_X, EAVE_H, FAR)], BLACK)
ROWS = 12
for row in range(ROWS):                          # split shingles, 9 inches of each row showing
    v, t = row / ROWS, -1
    while t < .998:
        w = min(R(.045, .085), 1 - t)
        w = 1 - t if 1 - t - w < .025 else w
        m, wide = t + w / 2, w * (EAVE_X + (RIDGE_X - EAVE_X) * v) - .3
        board(slope(m, v - .015 + R(-.004, .004), 1.7), slope(m, min(1, v + 1.5 / ROWS), .2), wide, 1, SHAKE, UP, .2)
        t += w
for s in (-1, 1):                                # a board along both hips and the ridge
    a, b = slope(s, 0), slope(s, 1)
    board((a[0], a[1] + .6, a[2] + 1), (b[0], b[1] + 1.4, b[2]), 5, 1.6, BEAM, (s * .3, 1, .4))
board((-RIDGE_X - 1, RIDGE_H + .6, RIDGE_Z + 2), (RIDGE_X + 1, RIDGE_H + .6, RIDGE_Z + 2), 5, 1.6, BEAM, (0, .5, 1))
board((-RIDGE_X - 1, RIDGE_H + 2.4, RIDGE_Z), (RIDGE_X + 1, RIDGE_H + 2.4, RIDGE_Z), 5.5, 1.4, BEAM, (0, 1, .1))
board((-EAVE_X, EAVE_H - 2.4, EAVE_Z - 2.4), (EAVE_X, EAVE_H - 2.4, EAVE_Z - 2.4), 5, 1.4, BEAM)               # the fascia

# --- a dormer above the door, its window 20 x 16 inches ---
bx, bh, bz = slope(0, .12)
bx = DOOR_X + DOOR_W / 2
half, tall, pitch = 16, 19, .56
peak = tall + half * pitch


def put(x, h, z=0):
    return bx + x, bh + h, bz + z


add("dormer", [put(x, h, z) for z in (-.5, -110) for x, h in ((-half, -8), (half, -8), (half, tall), (0, peak), (-half, tall))],
    [(0, 1, 2, 3, 4), (1, 6, 7, 2), (0, 4, 9, 5), (2, 7, 8, 3), (3, 8, 9, 4)], BLACK)
h = -3
while h < peak - 3:                              # its clapboards, shorter towards the peak
    wide = min(half, (peak - h - 2.4) / pitch)
    board(put(-wide, h, -.5), put(wide, h, -.5), 5.6, 1, WALL, (0, .2, 1), .1)
    h += 4.8
quad([put(-10, 2, 2), put(10, 2, 2), put(10, 18, 2), put(-10, 18, 2)],
     lamplight("attic", at(put(0, 8, 2)), .17, (1, .4, .08), (.5, .1, .01), .8))
for x, wide in ((-11.4, 3), (0, 1.1), (11.4, 3)):
    board(put(x, .4, 1.4), put(x, 19.6, 1.4), wide, 1.4, TRIM, bevel=.1)
for h, wide, reach in ((.6, 2.8, 14), (10, 1.1, 10), (19.2, 2.8, 13)):
    board(put(-reach, h, 1.4), put(reach, h, 1.4), wide, 1.6, TRIM, bevel=.1)
for s in (-1, 1):                                # its roof
    out = half + 4
    for i in range(4):
        a, b = out * (1 - i / 4), max(0, out * (1 - (i + 1.4) / 4))
        for k in range(16):
            z = 3 - k * 7 - (i % 2) * 2
            board(put(s * a, peak + 1.8 - a * pitch, z), put(s * b, peak + 1 - b * pitch, z), 6.8, .9, SHAKE, (s * pitch, 1, 0), .15)
    board(put(0, peak - .4, 4.5), put(s * out, peak - .4 - out * pitch, 4.5), 3.4, 1.3, TRIM)
board(put(0, peak + 2.4, 6.5), put(0, peak + 2.4, -100), 3.6, 1.2, BEAM, (0, 1, 0))

# --- the chimney: 24 x 20 inches of brick ---
for i in range(20):
    lo, x0 = 113.6 + i * 2.7, -60
    cuts = [0, 8, 16, 24] if i % 2 else [0, 4, 12, 20, 24]
    grow = 1.2 if i > 17 else 0
    for a, b in zip(cuts, cuts[1:]):
        box(x0 + a + .15 - grow * (a == 0), x0 + b - .15 + grow * (b == 24), lo, lo + 2.45, -126 - grow, -106 + grow, BRICK, .2)
box(-59.6, -36.4, 113.6, 167.2, -125.6, -106.4, BLACK, 0)

# --- light ---
WARM = (1, .46, .14)
light("POINT", 11, (1, .52, .17), (-24, FLOOR + 60, WALL_Z + 17), .03)                 # the lantern
light("POINT", 60, WARM, (0, FLOOR + 88, WALL_Z - 63), .08)                                   # the room: it falls out through door and windows
light("SPOT", 260, WARM, (24, FLOOR + 90, WALL_Z - 53), .04, (8, FLOOR, -56), 70)             # and lies on the porch floor
light("AREA", 260, (.74, .83, 1), (-240, 480, 300), 1.2, (0, 90, -40))                 # the moon, high on the left
light("AREA", 260, (.5, .68, 1), (120, 380, -460), 2.4, (0, 120, -80))                 # and its cold edge from behind
light("AREA", 110, (.72, .8, 1), (330, 200, 420), 3, (0, 60, -40))
world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (.4, .5, .68, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = .1

# the one camera: 290 inches up, 800 before the porch, looking level, so what is upright stays upright. At the porch's front edge an inch is
# 1.08 pixels of the 256; the ground there is at y = 218.2 and the vanishing point at x = 128, y = -95
EYE, AWAY, SCALE, GROUND = 290, 800, 1.08, 218.2
cam = bpy.data.cameras.new("c")
cam.sensor_width, cam.lens, cam.shift_y = 36, 36 * AWAY * SCALE / 256, (GROUND - EYE * SCALE - 128) / 256
co = bpy.data.objects.new("c", cam)
co.location, co.rotation_euler = at((0, EYE, AWAY)), (math.pi / 2, 0, 0)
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

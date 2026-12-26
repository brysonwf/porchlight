"""Draws Porchlight's icon: an old shack that leans, shored up, windows boarded, the door ajar and the porch light on.
One 3D model seen by one camera, flat faces with soft shading - the look of Doorman's icon.
  python3 tools/icon.py  ->  org.altbryson.Porchlight.svg
Space: x to the right, h up, z towards you; the front wall is z = 0, the porch floor h = 0."""
import math, os

LEAN = .15
CAM_H, CAM_Z = 470, 640
W, WALL, PEAK, DEPTH = 62, 76, 128, 62          # half the width, wall and roof height, how far back it goes
PITCH = (PEAK - WALL) / W
SCALE, DX, DY = 1.27, 117, -330
out = []


def see(p, lean=True):
    x, h, z = p
    k = SCALE * 563 / (CAM_Z - z)
    return DX + (x + (LEAN * h if lean else 0)) * k, DY + (CAM_H - h) * k


def d(points, lean=True, close=True):
    return "M" + "L".join("%.1f %.1f" % see(p, lean) for p in points) + ("z" if close else "")


def face(points, color, lean=True, o=1):
    out.append('<path d="%s" fill="%s"%s/>' % (d(points, lean), color, "" if o == 1 else ' opacity="%g"' % o))


def line(points, color, w, lean=True, o=1):
    out.append('<path d="%s" fill="none" stroke="%s" stroke-width="%g" stroke-linecap="round" stroke-linejoin="round"%s/>'
               % (d(points, lean, False), color, w, "" if o == 1 else ' opacity="%g"' % o))


def dot(p, r, color, lean=True):
    out.append('<circle cx="%.1f" cy="%.1f" r="%g" fill="%s"/>' % (*see(p, lean), r, color))


def block(x0, h0, z0, x1, h1, z1, top, front, lean=True, edge="#fff3da"):
    """a box: the upper side and the front are what the camera sees"""
    face([(x0, h1, z0), (x1, h1, z0), (x1, h1, z1), (x0, h1, z1)], top, lean)
    face([(x0, h1, z1), (x1, h1, z1), (x1, h0, z1), (x0, h0, z1)], front, lean)
    line([(x0 + .5, h1, z1), (x1 - .5, h1, z1)], edge, 1.1, lean, .8)


def plank(x0, h0, x1, h1, wide, color, z=2.5):
    """a board nailed flat on the front: its shadow, itself, a light upper edge, a nail at each end"""
    n = math.hypot(x1 - x0, h1 - h0)
    ux, uh = (x1 - x0) / n, (h1 - h0) / n
    sx, sh = -uh * wide / 2, ux * wide / 2
    q = [(x0 + sx, h0 + sh, z), (x1 + sx, h1 + sh, z), (x1 - sx, h1 - sh, z), (x0 - sx, h0 - sh, z)]
    face([(x + .8, h - 1.8, 0) for x, h, _ in q], "#2c1c10", o=.45)
    face(q, color)
    line(q[:2], "#fff0d2", 1, o=.85)
    line(q[2:], "#6d4c2e", .9, o=.8)
    for x, h, s in ((x0, h0, 1), (x1, h1, -1)):
        dot((x + ux * s * 3, h + uh * s * 3, z), 1.05, "#4a3725")


def roof_h(x):
    return PEAK - abs(x) * PITCH


def gradient(name, *stops, kind="linear", at='x1="0" y1="0" x2="0" y2="1"'):
    return '<%sGradient id="%s" %s>%s</%sGradient>' % (kind, name, at if kind == "linear" else "", "".join(
        '<stop offset="%g" stop-color="%s"%s/>' % (s[0], s[1], ' stop-opacity="%g"' % s[2] if len(s) > 2 else "") for s in stops), kind)


DEFS = [gradient("b0", (0, "#d9bf97"), (1, "#a98a61")), gradient("b1", (0, "#cbb089"), (1, "#987951")), gradient("b2", (0, "#e0c9a4"), (1, "#b19169")),
        gradient("new", (0, "#f0d9ae"), (1, "#d2ae78")), gradient("trim", (0, "#b8956a"), (1, "#8d6c46")),
        gradient("door", (0, "#9a6238"), (1, "#6f4223")), gradient("deck", (0, "#a98a62"), (1, "#d3b88d")),
        gradient("deckfront", (0, "#9a7a50"), (1, "#6f5433")),
        gradient("roofl", (0, "#c9744a"), (1, "#9a4b2c")), gradient("roofr", (0, "#a9552f"), (1, "#7a381f")), gradient("tin", (0, "#b9bec8"), (1, "#868c98")),
        gradient("barge", (0, "#a5835a"), (1, "#7b5c3a")), gradient("shade", (0, "#4d5262"), (1, "#2a2d37")),
        gradient("inside", (0, "#ffe9a6"), (.6, "#ffc04d"), (1, "#f08a24")),
        gradient("ground", (0, "#000", .42), (1, "#000", 0), kind="radial"),
        gradient("glow", (0, "#fff2b8", .95), (.35, "#ffd257", .55), (1, "#ffb52e", 0), kind="radial"),
        gradient("spill", (0, "#fff0b0", .95), (1, "#ffc24a", .15))]

# the ground's shadow and the porch it stands on
gx, gy = see((8, -13, 34), False)
out.append('<ellipse cx="%.1f" cy="%.1f" rx="118" ry="13" fill="url(#ground)"/>' % (gx, gy + 3))
block(-72, -13, -10, 90, 0, 34, "url(#deck)", "url(#deckfront)", False)
for x in range(-58, 88, 14):
    line([(x, 0, 2), (x, 0, 33)], "#7d6140", 1, False, .75)
    line([(x, -1, 34), (x, -12, 34)], "#59422a", 1, False, .7)

# front wall: old upright boards
face([(-W, 0, 0), (W, 0, 0), (W, WALL, 0), (0, PEAK, 0), (-W, WALL, 0)], "#3a2818")
n = 10
for i in range(n):
    a, b = -W + 2 * W * i / n + .45, -W + 2 * W * (i + 1) / n - .45
    low = (.6, 0, 1.6, .3, 1)[i % 5]
    pts = [(a, low, 0), (b, low, 0), (b, roof_h(b), 0)] + ([(0, PEAK, 0)] if a < 0 < b else []) + [(a, roof_h(a), 0)]
    face(pts, "url(#b%d)" % ((i * 2 + i // 3) % 3))
    m = a + (b - a) * (.3 + .4 * (i % 2))
    line([(m, 10 + 5 * (i % 4), 0), (m + .8, 28 + 6 * (i % 3), 0)], "#7f6240", .8, o=.55)
face([(-W, 0, 0), (W, 0, 0), (W, 5, 0), (-W, 5, 0)], "#2c1c10", o=.28)
gl = see((0, 100, 8))
out.append('<circle cx="%.1f" cy="%.1f" r="50" fill="url(#glow)"/>' % (gl[0], gl[1] + 5))
face([(-W, WALL, 0), (0, PEAK, 0), (W, WALL, 0), (W, WALL - 11, 0), (0, PEAK - 12, 0), (-W, WALL - 11, 0)], "#2c1c10", o=.38)

# windows, boarded up
for cx in (-41, 41):
    face([(cx - 14, 32, 1), (cx + 14, 32, 1), (cx + 14, 63, 1), (cx - 14, 63, 1)], "url(#trim)")
    line([(cx - 14, 63, 1), (cx + 14, 63, 1)], "#fff0d2", 1, o=.7)
    face([(cx - 10.5, 35.5, 1), (cx + 10.5, 35.5, 1), (cx + 10.5, 59.5, 1), (cx - 10.5, 59.5, 1)], "url(#shade)")
plank(-58, 57, -24, 54, 7.5, "url(#new)")
plank(-58, 37, -25, 40, 7.5, "url(#b2)")
plank(-57, 40.5, -25, 55, 7.5, "url(#new)", 4)
plank(24, 55, 58, 58, 7.5, "url(#b2)")
plank(24, 40, 58, 49, 7.5, "url(#new)", 4)
# repairs near the floor
plank(-60, 17, -24, 14.5, 8.5, "url(#new)")
plank(24, 13.5, 61, 17, 8.5, "url(#new)")

# doorway: a warm room behind it, the door swung into it, light across the porch
L, R_, TOP = -17, 17, 72
face([(L - 5, 0, 1), (R_ + 5, 0, 1), (R_ + 5, TOP + 6, 1), (L - 5, TOP + 6, 1)], "url(#trim)")
line([(L - 5, TOP + 6, 1), (R_ + 5, TOP + 6, 1)], "#fff0d2", 1.2, o=.85)
face([(L, 0, 1), (R_, 0, 1), (R_, TOP, 1), (L, TOP, 1)], "url(#inside)")
face([(L + 6, 0, 1), (R_, 0, 1), (R_ + 16, 0, 33), (L + 22, 0, 33)], "url(#spill)", False)
turn, wide = math.radians(50), R_ - L
ex, ez = L + wide * math.cos(turn), 1 - wide * math.sin(turn)


def leaf(u, h, off=0):
    """a point on the door: u from the hinge (0) to its free edge (1)"""
    return L + (ex - L) * u + off * math.sin(turn), h, 1 + (ez - 1) * u + off * math.cos(turn)


hole = [(L, 0, 1), (R_, 0, 1), (R_, TOP, 1), (L, TOP, 1)]
out.append('<clipPath id="hole"><path d="%s"/></clipPath><g clip-path="url(#hole)">' % d(hole))
face([(L, 0, 1), (R_, 0, 1), (R_, 0, -34), (L, 0, -34)], "#c9813a")                                             # the floor inside
face([(ex, 0, ez), (L, 0, 1), (L + 9, 0, 1), (ex + 7, 0, ez)], "#5a3014", o=.45)
face([leaf(0, 1.5), leaf(1, 1.5), leaf(1, TOP - 1), leaf(0, TOP - 1)], "url(#door)")
for u in (.25, .5, .75):
    line([leaf(u, 2.5), leaf(u, TOP - 2)], "#4d2c15", 1.1, o=.85)
for h in (15, 57):
    face([leaf(.04, h - 4, 1), leaf(.96, h - 4, 1), leaf(.96, h + 4, 1), leaf(.04, h + 4, 1)], "#b57a4a")
    line([leaf(.04, h + 4, 1), leaf(.96, h + 4, 1)], "#f0c79a", 1, o=.8)
face([leaf(.06, 19, 1), leaf(.3, 19, 1), leaf(.94, 53, 1), leaf(.7, 53, 1)], "#a86e40")
line([leaf(1, 1.5), leaf(1, TOP - 1)], "#fff0b8", 1.8)                           # its edge against the light
dot(leaf(.86, 35, 2), 2.3, "#4a3725")
dot(leaf(.85, 35.6, 2), 1.1, "#f7e3ae")
face([(L, TOP, 1), (R_, TOP, 1), (R_, TOP - 4, 1), (L, TOP - 4, 1)], "#2c1c10", o=.3)
out.append("</g>")

# roof: rusty sheets, one newer one, and the boards along its front
FRONT, EAVE = 14, W + 15
for side, look in ((-1, "url(#roofl)"), (1, "url(#roofr)")):
    def on(t, z, up=6):
        return side * EAVE * t, PEAK + up - EAVE * t * PITCH, z
    face([on(0, FRONT), on(1, FRONT), on(1, -DEPTH), on(0, -DEPTH)], look)
    if side == 1:
        face([on(.52, FRONT), on(1, FRONT), on(1, -DEPTH * .38), on(.52, -DEPTH * .38)], "url(#tin)")
    for i in range(1, 9):
        z = FRONT - (FRONT + DEPTH) * i / 9
        line([on(.02, z), on(.985, z)], "#5f2a16", 1.3, o=.5)
        line([on(.02, z - 2.4), on(.985, z - 2.4)], "#ffd9bd", .9, o=.4)
    face([on(0, FRONT), on(1, FRONT), on(1, FRONT, -3.5), on(0, FRONT, -3.5)], "url(#barge)")
    line([on(0, FRONT, 5.6), on(1, FRONT, 5.6)], "#ffe2c4", 1.6, o=.95)
line([(0, PEAK + 6, FRONT), (0, PEAK + 6, -DEPTH)], "#f3c4a2", 2.6)

# the porch light hangs straight, whatever the wall does
bx, by = see((0, 107, 12))
out.append('<path d="M%.1f %.1fv7" stroke="#2f333e" stroke-width="3"/>' % (bx, by - 10))
out.append('<circle cx="%.1f" cy="%.1f" r="26" fill="url(#glow)"/>' % (bx, by + 9))
out.append('<circle cx="%.1f" cy="%.1f" r="6.8" fill="#fffbe3"/>' % (bx, by + 8.5))
out.append('<path d="M%.1f %.1fc1-8 6-11 13-11s12 3 13 11z" fill="url(#shade)"/>' % (bx - 13, by + 7))
out.append('<path d="M%.1f %.1fh26" stroke="#8b909c" stroke-width="1.6" stroke-linecap="round"/>' % (bx - 13, by + 7))

# shored up: a straight post on a block, with a beam under the low side of the roof
low = PEAK + 2 - EAVE * PITCH
px = EAVE + LEAN * low - 7
block(px - 8, 0, 4, px + 8, 7, 20, "#cfd3da", "url(#tin)", False)
face([(px - 5, 7, 14), (px + 5, 7, 14), (px + 5, low - 9, 14), (px - 5, low - 9, 14)], "url(#new)", False)
face([(px + 2, 7, 14), (px + 5, 7, 14), (px + 5, low - 9, 14), (px + 2, low - 9, 14)], "#8d6c46", False, .45)
line([(px - 4.6, 7.5, 14), (px - 4.6, low - 9, 14)], "#fff3da", 1, False, .8)
face([(px - 11, low - 9, 15), (px + 9, low - 9, 15), (px + 9, low, 15), (px - 11, low, 15)], "url(#b2)", False)
line([(px - 11, low, 15), (px + 9, low, 15)], "#fff3da", 1.1, False, .8)
for s in (-6.5, 4.5):
    dot((px + s, low - 4.5, 15), 1.2, "#4a3725", False)

# one worn step
block(-20, -13, 34, 30, -6, 44, "url(#deck)", "url(#deckfront)", False)
face([(5, -6, 34), (30, -6, 34), (30, -6, 44), (9, -6, 44)], "#ffdf8a", False, .5)

svg = '<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">\n<defs>\n%s\n</defs>\n%s\n</svg>\n' % (
    "\n".join(DEFS), "\n".join(out))
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "org.altbryson.Porchlight.svg"), "w", newline="\n") as f:
    f.write(svg)

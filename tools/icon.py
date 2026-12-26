"""Draws Porchlight's icon: a dangerous old shack, rooms piled on rooms, every one crooked its own way; a wide covered porch,
windows boarded or smashed, holes in the roof and floor, the door ajar and the porch light on.
One 3D model seen by one camera, flat faces with soft shading - the look of Doorman's icon, from lower down.
  python3 tools/icon.py  ->  org.altbryson.Porchlight.svg
Space: x to the right, h up, z towards you; the ground floor's front wall is z = 0, the porch floor h = 0."""
import math, os

CAM_H, CAM_Z = 225, 640
SCALE, DX, DY = 1.1, 126, 0
FRAMES = {                                       # each room: where it stands (x, h, z) and how far it tips to the right (degrees)
    "ground": (0, 0, 0, -1.5), "middle": (12, 96, 6, 5), "top": (-4, 146, -10, -8), "side": (77, 106, -4, -10), "chimney": (-55, 96, -16, -5)}
room = "ground"
out = []


def see(p, tipped=True):
    x, h, z = p
    if tipped:
        px, ph, pz, a = FRAMES[room]
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        x, h, z = px + x * c + h * s, ph + h * c - x * s, z + pz
    k = SCALE * 563 / (CAM_Z - z)
    return DX + x * k, DY + (CAM_H - h) * k


def d(points, lean=True, close=True):
    return "M" + "L".join("%.1f %.1f" % see(p, lean) for p in points) + ("z" if close else "")


def face(points, color, lean=True, o=1):
    out.append('<path d="%s" fill="%s"%s/>' % (d(points, lean), color, "" if o == 1 else ' opacity="%g"' % o))


def line(points, color, w, lean=True, o=1):
    out.append('<path d="%s" fill="none" stroke="%s" stroke-width="%g" stroke-linecap="round" stroke-linejoin="round"%s/>'
               % (d(points, lean, False), color, w, "" if o == 1 else ' opacity="%g"' % o))


def dot(p, r, color, lean=True):
    out.append('<circle cx="%.1f" cy="%.1f" r="%g" fill="%s"/>' % (*see(p, lean), r, color))


def block(x0, h0, z0, x1, h1, z1, top, front, lean=True, edge="#c9b594"):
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
    face([(x + .8, h - 1.8, 0) for x, h, _ in q], "#0b0809", o=.55)
    face(q, color)
    line(q[:2], "#d8c6a4", .9, o=.7)
    line(q[2:], "#1d1512", .9, o=.8)
    for x, h, s in ((x0, h0, 1), (x1, h1, -1)):
        dot((x + ux * s * 3, h + uh * s * 3, z), 1.05, "#120d0c")


def wall(w, high, peak, n, broken=(), seed=0):
    """old upright boards, dark behind them; broken: board number -> (left, right) height where it snapped off"""
    broken = dict(broken)

    def top(x):
        return high + (peak - high) * (1 - abs(x) / w)
    face([(-w, 0, 0), (w, 0, 0), (w, high, 0), (0, peak, 0), (-w, high, 0)], DARK)
    for i in range(n):
        a, b = -w + 2 * w * i / n + .5, -w + 2 * w * (i + 1) / n - .5
        low = (.6, 0, 1.6, .3, 1)[i % 5]
        pts = [(a, low, 0), (b, low, 0), (b, top(b), 0)] + ([(0, peak, 0)] if a < 0 < b else []) + [(a, top(a), 0)]
        if i in broken:
            l, q = broken[i]
            pts = pts[:2] + [(b, q, 0), (b - 2.6, q + 5, 0), ((a + b) / 2, min(l, q) - 3, 0), (a + 2, l + 3, 0), (a, l, 0)]
        face(pts, "url(#b%d)" % ((i * 2 + i // 3 + seed) % 3))
        m, far = a + (b - a) * (.3 + .4 * (i % 2)), min(top(a), top(b))
        line([(m, far * (.1 + .05 * (i % 4)), 0), (m + .8, far * (.4 + .1 * (i % 3)), 0)], "#1d1817", .8, o=.6)
    face([(-w, high, 0), (0, peak, 0), (w, high, 0), (w, high - 9, 0), (0, peak - 11, 0), (-w, high - 9, 0)], DARK, o=.5)


def window(x0, h0, x1, h1, smashed=False):
    face([(x0 - 3.5, h0 - 3.5, 1), (x1 + 3.5, h0 - 3.5, 1), (x1 + 3.5, h1 + 3.5, 1), (x0 - 3.5, h1 + 3.5, 1)], "url(#trim)")
    line([(x0 - 3.5, h1 + 3.5, 1), (x1 + 3.5, h1 + 3.5, 1)], EDGE, 1, o=.6)
    face([(x0, h0, 1), (x1, h0, 1), (x1, h1, 1), (x0, h1, 1)], DARK)
    if smashed:                                  # a few teeth of glass left
        w, t = x1 - x0, h1 - h0
        for shard in (((0, 1), (.36, 1), (.14, .5), (0, .64)), ((1, 1), (1, .42), (.8, .76), (.66, 1)),
                      ((0, 0), (0, .3), (.26, 0)), ((.6, 0), (.84, .27), (1, 0))):
            face([(x0 + w * u, h0 + t * v, 1) for u, v in shard], "#7f8b99", o=.75)


def roof(w, high, peak, depth, rust=None):
    """a steep tin roof with the boards along its front; rust: (side, from, to) of a sheet that rusted through"""
    pitch, eave = (peak - high) / w, w + 8
    for side, look in ((-1, "url(#roofl)"), (1, "url(#roofr)")):
        def on(t, z, up=6):
            return side * eave * t, peak + up - eave * t * pitch, z
        face([on(0, 8), on(1, 8), on(1, -depth), on(0, -depth)], look)
        if rust and rust[0] == side:
            face([on(rust[1], 8), on(rust[2], 8), on(rust[2], -depth), on(rust[1], -depth)], "url(#rust)")
        for i in range(1, 6):
            z = 8 - (8 + depth) * i / 6
            line([on(.02, z), on(.985, z)], "#140e12", 1.1, o=.7)
        face([on(0, 8), on(1, 8), on(1, 8, -2.5), on(0, 8, -2.5)], "url(#barge)")
        line([on(0, 8, 5.6), on(1, 8, 5.6)], EDGE, 1.2, o=.8)
    line([(0, peak + 6, 8), (0, peak + 6, -depth)], "#8f7d82", 2)


def gradient(name, *stops, kind="linear", at='x1="0" y1="0" x2="0" y2="1"'):
    return '<%sGradient id="%s" %s>%s</%sGradient>' % (kind, name, at if kind == "linear" else "", "".join(
        '<stop offset="%g" stop-color="%s"%s/>' % (s[0], s[1], ' stop-opacity="%g"' % s[2] if len(s) > 2 else "") for s in stops), kind)


DEFS = [
    gradient("b0", (0, "#6f6a69"), (1, "#3d3837")), gradient("b1", (0, "#5d5858"), (1, "#322d2e")), gradient("b2", (0, "#7d7672"), (1, "#47403d")),
    gradient("new", (0, "#a08a6c"), (1, "#6d5a43")), gradient("trim", (0, "#4d443f"), (1, "#2c2524")),
    gradient("door", (0, "#5c2a22"), (1, "#331512")), gradient("deck", (0, "#4a403a"), (1, "#74655a")), gradient("deckfront", (0, "#4d423b"), (1, "#2a2321")),
    gradient("roofl", (0, "#54444a"), (1, "#33282e")), gradient("roofr", (0, "#3f3339"), (1, "#241c21")), gradient("rust", (0, "#8a4a30"), (1, "#5c2e1e")),
    gradient("porch", (0, "#3c3137"), (1, "#66545a")), gradient("barge", (0, "#5b5049"), (1, "#352d2a")), gradient("post", (0, "#6b5d52"), (1, "#40362f")),
    gradient("brick", (0, "#6e4238"), (1, "#3f2520")), gradient("lamp", (0, "#4d5262"), (1, "#1d2028")),
    gradient("inside", (0, "#ffe08a"), (.6, "#ffae35"), (1, "#e06a18")),
    gradient("ground", (0, "#000", .5), (1, "#000", 0), kind="radial"),
    gradient("glow", (0, "#fff2b8", .95), (.35, "#ffc648", .5), (1, "#ff9a2e", 0), kind="radial"),
    gradient("wash", (0, "#ffc35a", .6), (.5, "#e88a2c", .25), (1, "#e88a2c", 0), kind="radial"),
    gradient("spill", (0, "#ffe39a", .95), (1, "#ffb53a", .1))]
DARK, EDGE = "#0b0809", "#c9b594"
FRONT = 56                                       # how far the porch comes out

# the ground's shadow and the porch floor
gx, gy = see((0, -12, FRONT), False)
out.append('<ellipse cx="%.1f" cy="%.1f" rx="122" ry="11" fill="url(#ground)"/>' % (gx, gy + 3))
block(-101, -12, -4, 104, 0, FRONT, "url(#deck)", "url(#deckfront)", False)
for x in range(-88, 104, 13):
    line([(x, 0, 1), (x, 0, FRONT - 1)], "#241c1a", 1, False, .8)
    line([(x, -1, FRONT), (x, -11, FRONT)], "#171110", 1, False, .8)

for x, z0, z1 in ((-62, 20, 46), (56, 8, 37)):                                       # floor boards that fell through
    gap = [(x - 6, 0, z0), (x + 1, 0, z0 - 5), (x + 7, 0, z0 + 3), (x + 7, 0, z1 - 4), (x + 1, 0, z1 + 3), (x - 6, 0, z1 - 2)]
    face(gap, DARK, False)
    line(gap[3:], EDGE, 1, False, .55)

# the ground floor
W = 84
wall(W, 108, 109, 15)

# ground floor windows, boarded up, and repairs near the floor
for cx in (-54, 54):
    window(cx - 14, 32, cx + 14, 62)
plank(-77, 60, -32, 56, 8, "url(#new)")
plank(-76, 35, -33, 39, 8, "url(#b2)")
plank(-75, 39, -34, 59, 8, "url(#new)", 4)
plank(32, 55, 77, 60, 8, "url(#b2)")
plank(33, 49, 70, 29, 8, "url(#new)", 4)                                            # one end has let go
plank(-81, 15, -36, 12, 8, "url(#b2)")
plank(30, 11.5, 62, 14, 8, "url(#new)")

# doorway: a warm room, the door swung into it, light across the porch
L, R_, TOP = -17, 17, 68
face([(L - 5, 0, 1), (R_ + 5, 0, 1), (R_ + 5, TOP + 6, 1), (L - 5, TOP + 6, 1)], "url(#trim)")
line([(L - 5, TOP + 6, 1), (R_ + 5, TOP + 6, 1)], EDGE, 1.1, o=.7)
hole = [(L, 0, 1), (R_, 0, 1), (R_, TOP, 1), (L, TOP, 1)]
face(hole, "url(#inside)")
face([(L + 7, 0, 1), (R_, 0, 1), (R_ + 24, 0, FRONT), (L + 16, 0, FRONT)], "url(#spill)", False)
turn, wide = math.radians(50), R_ - L
ex, ez = L + wide * math.cos(turn), 1 - wide * math.sin(turn)


def leaf(u, h, off=0):
    """a point on the door: u from the hinge (0) to its free edge (1)"""
    return L + (ex - L) * u + off * math.sin(turn), h, 1 + (ez - 1) * u + off * math.cos(turn)


out.append('<clipPath id="hole"><path d="%s"/></clipPath><g clip-path="url(#hole)">' % d(hole))
face([(L, 0, 1), (R_, 0, 1), (R_, 0, -34), (L, 0, -34)], "#a85f24")                # the floor inside
face([leaf(0, .5), leaf(1, .5), leaf(1, TOP + 2), leaf(0, TOP + 2)], "url(#door)")
for u in (.25, .5, .75):
    line([leaf(u, 1), leaf(u, TOP)], "#1c0a08", 1.1, o=.85)
for h in (14, 54):
    face([leaf(.03, h - 4, 1), leaf(.97, h - 4, 1), leaf(.97, h + 4, 1), leaf(.03, h + 4, 1)], "#7a3b2f")
    line([leaf(.03, h + 4, 1), leaf(.97, h + 4, 1)], "#c98d78", .9, o=.7)
face([leaf(.06, 18, 1), leaf(.3, 18, 1), leaf(.94, 50, 1), leaf(.7, 50, 1)], "#6e332a")
line([leaf(1, .5), leaf(1, TOP + 2)], "#fff0b8", 1.8)                               # its edge against the light
dot(leaf(.85, 34, 2), 2, "#d9b36a")
face([(L, TOP, 1), (R_, TOP, 1), (R_, TOP - 4, 1), (L, TOP - 4, 1)], DARK, o=.35)
out.append("</g>")

# a chimney that has shifted, brick by brick
room = "chimney"
for i in range(10):
    x, h = (0, .8, -.6, .5, 1.6, .4, 2, 1, 2.6, 1.8)[i], 4 + i * 7.6
    face([(x - 9, h, 0), (x + 9, h, 0), (x + 9, h + 7.2, 0), (x - 9, h + 7.2, 0)], "url(#brick)")
    for j in (-4.5, 1.5) if i % 2 else (-1.5, 4.5):
        line([(x + j, h + 1, 0), (x + j, h + 6.4, 0)], "#1c100e", .9, o=.8)
    line([(x - 8.6, h + 7.2, 0), (x + 8.6, h + 7.2, 0)], "#a87a6c", .7, o=.6)
block(-10.5, 80, -9, 14.5, 85, 2, "url(#deck)", "url(#deckfront)")

# a shed-roofed room stuck on at the right, tipping the other way
room = "side"
wall(25, 36, 37, 6, seed=1)
window(-9, 14, 8, 27, True)
face([(-32, 48, 8), (33, 31, 8), (33, 31, -34), (-32, 48, -34)], "url(#roofr)")
face([(-32, 48, 8), (33, 31, 8), (33, 26, 8), (-32, 43, 8)], "url(#barge)")
line([(-32, 48, 8), (33, 31, 8)], EDGE, 1.2, o=.8)

# the top room
room = "top"
wall(29, 40, 62, 7, {5: (47, 41)}, 2)
window(-9, 21, 8, 39)
plank(-14, 35, 13, 25, 6, "url(#new)", 4)
roof(29, 40, 62, 40, (1, .35, .7))

# the middle room, sticking out over the porch
room = "middle"
wall(54, 36, 62, 11, {2: (28, 21), 3: (22, 30), 8: (37, 33)})
window(-15, 17, 6, 37, True)
plank(-19, 38, 3, 17, 6.5, "url(#new)", 4)                                          # hanging by one nail
roof(54, 36, 62, 44, (-1, .5, .78))
room = "ground"

# under the porch roof: shadow above, the lamp's light on the wall and the floor
face([(-W, 106, 2), (W, 106, 2), (W, 80, 2), (-W, 80, 2)], DARK, o=.5)
wx, wy = see((2, 62, 2))
out.append('<clipPath id="wall"><path d="%s"/></clipPath>' % d([(-W, 0, 0), (W, 0, 0), (W, 92, 0), (-W, 92, 0)]))
out.append('<ellipse cx="%.1f" cy="%.1f" rx="84" ry="62" fill="url(#wash)" clip-path="url(#wall)"/>' % (wx, wy))

# the porch roof: a wide lean-to on two posts, every line a little off
A, B, C, D = (-88, 116, 2), (101, 107, 2), (112, 86, FRONT + 6), (-105, 97, FRONT + 6)          # back left, back right, front right, front left
for foot, head in (((-94, 0), (-89, 95)), ((96, 0), (102, 86))):
    (x0, h0), (x1, h1) = foot, head
    z = FRONT - 5
    face([(x0 - 4, h0, z), (x0 + 4, h0, z), (x1 + 4, h1, z), (x1 - 4, h1, z)], "url(#post)", False)
    s = 1 if x0 < 0 else -1                                                         # the side towards the lamp
    line([(x0 + 3.6 * s, h0 + 1, z), (x1 + 3.6 * s, h1 - 3, z)], "#ffc777", 1.2, False, .75)
    face([(x1 - 2 + 2 * s, h1 - 24, z), (x1 + 2 + 2 * s, h1 - 21, z), (x1 + 24 * s, h1 - 2, z), (x1 + 17 * s, h1 - 2, z)], "url(#barge)", False)


def mid(p, q, t, sag=0):
    return tuple(a + (b - a) * t - (sag * math.sin(math.pi * t) if i == 1 else 0) for i, (a, b) in enumerate(zip(p, q)))


SAG, STEPS = 3.5, 12
rim = [mid(D, C, i / STEPS, SAG) for i in range(STEPS + 1)]
face([A, B] + rim[::-1], "url(#porch)", False)
face([mid(A, B, .66), mid(A, B, .8), mid(D, C, .8, SAG), mid(D, C, .66, SAG)], "url(#rust)", False)
for i in range(1, 24):
    line([mid(A, B, i / 24), mid(D, C, i / 24, SAG)], "#140e12", 1.1, False, .7)
    line([mid(A, B, i / 24 + .012), mid(D, C, i / 24 + .012, SAG)], "#b09ca2", .7, False, .35)


def tin(u, v):
    """a point on the porch roof: u from left to right, v from the wall to the front"""
    return mid(mid(A, B, u), mid(D, C, u, SAG), v)


hole = [tin(*q) for q in ((.17, .3), (.21, .16), (.27, .27), (.335, .2), (.35, .5), (.315, .6), (.325, .78), (.25, .7), (.2, .8), (.185, .55))]
face(hole, DARK, False)                                                             # rusted through: two rafters show
for u in (.225, .29):
    line([tin(u, .3), tin(u, .68)], "#5b4a3f", 2.6, False)
line(hole + hole[:1], "#a8583a", 1.3, False, .9)
face([tin(.335, .2), tin(.39, .14), tin(.4, .42), tin(.35, .5)], "#8d7a80", False)   # and a sheet's corner bent up
face(rim + [(x, h - 7, z) for x, h, z in rim[::-1]], "url(#barge)", False)
line(rim, EDGE, 1.3, False, .85)
line([(x, h - 7, z) for x, h, z in rim[1:-1]], "#ffb75e", 1, False, .55)           # lit from below

# the porch light, hung from the front beam where everyone can see it
bx, by = see((4, 79, FRONT + 6), False)
out.append('<circle cx="%.1f" cy="%.1f" r="34" fill="url(#glow)"/>' % (bx, by + 15))
out.append('<path d="M%.1f %.1fv8" stroke="#15171c" stroke-width="2.6"/>' % (bx, by - 3))
out.append('<circle cx="%.1f" cy="%.1f" r="8" fill="#fffbe3"/>' % (bx, by + 15))
out.append('<path d="M%.1f %.1fc1-7 6-10.500 14-10.500s13 3.500 14 10.500z" fill="url(#lamp)"/>' % (bx - 14, by + 14))
out.append('<path d="M%.1f %.1fh28" stroke="#9a9fab" stroke-width="1.600" stroke-linecap="round"/>' % (bx - 14, by + 14))

# the step has split in two
for (x0, h0, x1, h1), look in (((-22, -6, 3, -8.5), "url(#deck)"), ((7, -9, 32, -5.5), "url(#deck)")):
    z0, z1 = FRONT, FRONT + 11
    face([(x0, h0, z0), (x1, h1, z0), (x1 + (2 if x0 < 0 else 0), h1, z1), (x0 - (0 if x0 < 0 else 3), h0, z1)], look, False)
    face([(x0 - (0 if x0 < 0 else 3), h0, z1), (x1 + (2 if x0 < 0 else 0), h1, z1), (x1, -13, z1), (x0, -13, z1)], "url(#deckfront)", False)
    line([(x0, h0, z1), (x1, h1, z1)], EDGE, 1, False, .75)

svg = '<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">\n<defs>\n%s\n</defs>\n%s\n</svg>\n' % (
    "\n".join(DEFS), "\n".join(out))
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "org.altbryson.Porchlight.svg"), "w", newline="\n") as f:
    f.write(svg)

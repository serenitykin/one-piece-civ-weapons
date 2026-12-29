"""Starter flintlock pistol. Original design: One Piece's chunky inked flintlocks with a hint of Sea of Thieves.
blender -b --factory-startup -P flintlock.py                      builds texture, Flintlock.blend, export/, report.json
blender -b Flintlock.blend -P flintlock.py -- <job,job>           jobs: side close left scale ready aim ring fire check
1 unit = 1 stud. +X muzzle, +Z up, -Y lock side (the right). Every moving part has its origin on its pivot."""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "..", "weapons", "source"))
import kit as B
B.ROOT = os.path.normpath(os.path.join(HERE, "..")); B.INKW = .017
TAU, T = math.tau, Matrix.Translation
SIZE = .88      # drawn at 1, worn at this size
HAND, MUZZLE, PAN = V((-.10, 0, -.02)) * SIZE, V((2.36, 0, .54)) * SIZE, V((.79, -.29, .50)) * SIZE
HAMMER, FRIZZEN, TRIGGER = V((.27, -.285, .41)), V((1.0, -.285, .475)), V((.36, 0, .22))
COCKED, FIRED, OPEN, PULL = -34, 24, 62, 16      # degrees about +Y; + tips the top towards the muzzle

# ---------------------------------------------------------------- colour: every material has shadow, base, light, shine
MATS = dict(wood=((80, 43, 38), (128, 71, 43), (166, 99, 58), (205, 138, 84)), steel=((52, 56, 82), (92, 102, 130), (138, 153, 180), (222, 234, 244)),
            bright=((92, 100, 128), (158, 170, 190), (204, 214, 226), (255, 255, 255)), brass=((156, 92, 44), (226, 163, 58), (252, 206, 96), (255, 243, 188)),
            rope=((160, 122, 88), (222, 194, 144), (244, 224, 180), (255, 246, 218)), flint=((40, 38, 54), (66, 62, 82), (104, 98, 122), (160, 154, 176)), dark=((30, 26, 38),) * 4, ink=(B.INK,) * 4)
NAMES = list(MATS)
def cell(mat, tone): return (NAMES.index(mat) + .5) / 8, .75 + (tone + .5) / 16
def tone_of(n): l = n.z * .95 - n.x * .22; return 3 if l > .87 else 2 if l > .38 else 1 if l > -.42 else 0

def paint():
    """three strips from the bottom: wood, barrel, brass (U along, V around from the underside); top quarter: flat cells"""
    n = 2048; img = np.zeros((n, n, 3), np.float32)
    for i, m in enumerate(NAMES):
        for t in range(4): img[3*n//4 + t*n//16:3*n//4 + (t+1)*n//16, i*n//8:(i+1)*n//8] = MATS[m][t]
    yy, xx = np.mgrid[0:n//4, 0:n]; U, W = (xx + .5) / n, (yy + .5) / (n // 4); e = -np.cos(TAU * W); side = np.where(W < .5, 1, -1)
    A = img[:n//4]; sh, ba, li, hi = MATS["wood"]; A[:] = ba
    A[e < -.50 + .10 * np.sin(U * 21 + side)] = sh; A[e > .50 + .12 * np.sin(U * 13 + 1 + side)] = li
    def stroke(u0, u1, at, w, c, bend=.05):      # one pen stroke, pointed at both ends
        t = np.clip((U - u0) / (u1 - u0), 0, 1); A[(np.abs(e - at - bend * np.sin(U * 17)) < w * np.sin(math.pi * t)) & (U > u0) & (U < u1)] = c
    for u0, u1, at, w in ((.52, .80, .10, .055), (.60, .93, -.18, .05), (.70, .90, .30, .035), (.16, .34, .02, .04), (.38, .50, -.22, .04)): stroke(u0, u1, at, w, sh)
    for u0, u1, at, w in ((.50, .74, .74, .05), (.78, .92, .72, .035)): stroke(u0, u1, at, w, hi, .03)
    A = img[n//4:n//2]; sh, ba, li, hi = MATS["steel"]; A[:] = ba; A[e < -.35] = sh; A[(e < -.80)] = ba; A[e > .42 + .05 * np.sin(U * 9)] = li
    stroke(.02, .70, .70, .085, hi, .0); stroke(.74, .90, .70, .07, hi, .0)
    A = img[n//2:3*n//4]; sh, ba, li, hi = MATS["brass"]; A[:] = ba; A[e < -.45] = sh; A[e < -.90] = ba; A[e > .40] = li; stroke(.22, .80, .74, .10, hi, .0)
    out = img.reshape(1024, 2, 1024, 2, 3).mean((1, 3)) / 255; im = bpy.data.images.new("Flintlock_Color", 1024, 1024, alpha=False)
    im.pixels.foreach_set(np.concatenate([out, np.ones((1024, 1024, 1), np.float32)], -1).astype(np.float32).ravel()); im.filepath_raw = B.OUT("textures", "Flintlock_Color.png"); im.file_format = "PNG"; im.save(); im.pack(); return im

# ---------------------------------------------------------------- shapes
def curve(pts, k=5): return B.smooth(pts, k)
def closed(pts, k=4):
    n = len(pts); p = np.array(pts, float); out = []
    for i in range(n):
        a, b, c, d = p[i-1], p[i], p[(i+1) % n], p[(i+2) % n]
        for t in np.arange(k) / k: out.append(tuple(.5 * (2*b + (c-a)*t + (2*a - 5*b + 4*c - d)*t*t + (3*b - a - 3*c + d)*t**3)))
    return out
def stroke2(path, k=5, ends=(True, True)):
    """outline of a brush stroke through (x, z, half width)"""
    q = np.array(curve(path, k)); d = np.gradient(q[:, :2], axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; nn = np.stack([-d[:, 1], d[:, 0]], 1); L = q[:, :2] + nn * q[:, 2:]; Rr = q[:, :2] - nn * q[:, 2:]
    cap = lambda i, s: [tuple(q[i, :2] + q[i, 2] * (s * d[i] * math.sin(a) + nn[i] * math.cos(a) * s)) for a in np.linspace(0, math.pi, 7)[1:-1]]
    return [tuple(v) for v in L] + (cap(-1, 1) if ends[1] else []) + [tuple(v) for v in Rr[::-1]] + (cap(0, -1) if ends[0] else [])
def round_(x, z, r, n=18): return [(x + r * math.cos(TAU*i/n), z + r * math.sin(TAU*i/n)) for i in range(n)]

class Gun(B.Mesh):
    def add(s, idx, mat, smooth=False, ink=True, tone=None):
        a = V()
        for i in range(len(idx)): a += s.v[idx[i]].cross(s.v[idx[(i+1) % len(idx)]])
        s.face(tuple(idx), [cell(mat, tone_of(a.normalized()) if tone is None else tone)] * len(idx), smooth, ink)
    def skin(s, rings, mat, row=None, smooth=True, caps=True, us=None, hole=None):
        """rings of points joined into a closed body; row = 0 wood, 1 barrel, 2 brass, None = flat tones; rings after `hole` line a dark hole"""
        o, m, n = len(s.v), len(rings), len(rings[0]); s.v += [p for r in rings for p in r]
        for j in range(m - 1):
            for i in range(n):
                k = (i+1) % n; idx = (o+j*n+i, o+j*n+k, o+(j+1)*n+k, o+(j+1)*n+i)
                if hole is not None and j >= hole: s.add(idx, "dark", smooth, False)
                elif row is None: s.add(idx, mat, smooth)
                else: f = lambda a, b: (min(.997, max(.003, us[a])), row * .25 + .003 + .244 * b / n); s.face(idx, [f(j, i), f(j, i+1), f(j+1, i+1), f(j+1, i)], smooth, True)
        if caps: s.add([o+i for i in range(n-1, -1, -1)], mat); s.add([o+(m-1)*n+i for i in range(n)], mat if hole is None else "dark", ink=hole is None)
    def sweep(s, path, mat, n=20, p=2.5, row=None, k=1):
        """bar along (x, z, half height, half width); section starts underneath"""
        q = path if k == 1 else curve(path, k); m = len(q); C = [V((a[0], 0, a[1])) for a in q]; rings = []; L = [0]
        for i in range(1, m): L.append(L[-1] + (C[i] - C[i-1]).length)
        for i, c in enumerate(q):
            d = (C[min(i+1, m-1)] - C[max(i-1, 0)]).normalized(); f = lambda t: math.copysign(abs(t) ** (2/p), t)
            up = V((-d.z, 0, d.x)) * (1 if d.x > 0 else -1); y = V((0, 1 if d.x > 0 else -1, 0)); rings.append([C[i] + y * (f(math.sin(TAU*j/n)) * -c[3]) + up * (f(math.cos(TAU*j/n)) * -c[2]) for j in range(n)])
        a, b, c = rings[0][0], rings[0][1], rings[1][0]; ctr = C[0]
        if (b - a).cross(c - a).dot(a - ctr) < 0: rings = [[r[0]] + r[:0:-1] for r in rings]
        s.skin(rings, mat, row, True, True, [l / L[-1] for l in L])
    def lathe(s, prof, mat, z, n=20, row=None, turn=0, smooth=True, hole=None):
        """round body along X from (x, radius)"""
        x0, x1 = prof[0][0], max(p[0] for p in prof); s.skin([[V((x, r * math.sin(TAU*(j+turn)/n), z - r * math.cos(TAU*(j+turn)/n))) for j in range(n)] for x, r in prof], mat, row, smooth, True, [(x - x0) / (x1 - x0) for x, _ in prof], hole)
    def plate(s, pts, y0, y1, mat, bevel=.014):
        """thick piece cut from a side-view outline, edges chamfered"""
        a2 = sum(a[0]*b[1] - b[0]*a[1] for a, b in zip(pts, pts[1:] + pts[:1])); q = np.array(pts if a2 > 0 else pts[::-1]); n = len(q)
        e = np.roll(q, -1, 0) - q; e /= np.linalg.norm(e, axis=1)[:, None] + 1e-9; en = np.stack([e[:, 1], -e[:, 0]], 1); vn = en + np.roll(en, 1, 0); vn /= np.maximum(np.linalg.norm(vn, axis=1)[:, None], .5); inn = q - vn * bevel
        o = len(s.v)
        for r, y in ((inn, y0), (q, y0 + bevel), (q, y1 - bevel), (inn, y1)): s.v += [V((a, y, b)) for a, b in r]
        s.add([o+i for i in range(n)], mat); s.add([o+3*n+i for i in range(n-1, -1, -1)], mat)
        for j in range(3):
            for i in range(n): k = (i+1) % n; s.add((o+j*n+k, o+j*n+i, o+(j+1)*n+i, o+(j+1)*n+k), mat, False)
    def screw(s, x, z, y, r=.05, mat="brass", side=-1):
        s.plate(round_(x, z, r, 14), *sorted((y, y + side * .035)), mat, .012); s.plate([(x - r*.62, z - .012), (x + r*.62, z - .012), (x + r*.62, z + .012), (x - r*.62, z + .012)], *sorted((y + side * .02, y + side * .040)), "ink", .002)

def model():
    b = Gun()
    # one long swept piece of wood from the muzzle end to the pommel
    b.sweep([(1.98, .385, .05, .09), (1.92, .385, .10, .15), (1.60, .38, .125, .178), (1.10, .37, .155, .198), (.62, .36, .185, .208), (.27, .315, .205, .208), (.05, .18, .19, .198), (-.08, -.02, .165, .178), (-.17, -.24, .150, .165), (-.24, -.43, .155, .165), (-.28, -.55, .17, .175)], "wood", row=0, k=4)
    b.sweep([(-.245, -.455, .185, .192), (-.265, -.505, .190, .197)], "brass"); b.sweep(curve([(-.27, -.52, .185, .190), (-.300, -.590, .215, .208), (-.332, -.675, .238, .226), (-.362, -.755, .218, .202), (-.385, -.815, .140, .128)], 4), "brass", 28, row=2)      # pommel
    b.lathe([(.10, .175), (.13, .190), (1.02, .185), (1.05, .172)], "steel", .54, 8, turn=.5, smooth=False)                      # eight-sided breech
    b.lathe([(1.02, .172), (1.04, .202), (1.11, .202), (1.13, .172)], "brass", .54)
    b.lathe([(1.10, .166), (1.95, .140), (2.12, .152), (2.25, .200), (2.30, .218), (2.30, .150), (2.11, .118)], "steel", .54, row=1, hole=5)                         # barrel opening into a flared mouth
    b.lathe([(2.28, .215), (2.29, .240), (2.345, .240), (2.36, .222), (2.36, .148), (2.12, .112)], "brass", .54, 24, hole=4)
    b.sweep([(1.60, .455, .245, .205), (1.615, .455, .262, .220), (1.735, .455, .255, .214), (1.75, .455, .240, .198)], "brass", 24, 2.7)      # barrel band
    for i in range(4): x = 1.25 + i * .062; b.sweep([(x - .031, .452, .240, .205), (x - .017, .452, .262, .226), (x + .017, .452, .262, .226), (x + .031, .452, .240, .205)], "rope", 24, 2.6)      # sailor's lashing
    b.lathe([(1.0, .034), (2.06, .034)], "rope", .225, 10); b.lathe([(2.04, .034), (2.06, .052), (2.14, .058), (2.17, .040)], "brass", .225, 12)      # ramrod
    b.plate(stroke2([(2.21, .72, .030), (2.215, .785, .034)]), -.028, .028, "brass", .008)                      # bead sight
    b.plate([(.17, .71), (.30, .71), (.28, .79), (.24, .775), (.19, .80)], -.07, .07, "steel", .010)                              # rear sight
    # lock, right side
    b.plate(closed([(-.06, .335), (.06, .50), (.32, .575), (.75, .56), (1.08, .525), (1.27, .435), (1.10, .335), (.72, .285), (.30, .235), (.05, .225)]), -.245, -.17, "steel", .024)
    b.screw(1.13, .43, -.24, .042); b.screw(.05, .335, -.24, .036)
    b.plate(closed([(.66, .465), (.69, .39), (.79, .355), (.89, .39), (.92, .465)], 3), -.345, -.225, "brass", .018)               # powder pan
    b.plate(stroke2([(1.13, .345, .014), (1.0, .375, .020), (.93, .365, .018)]), -.30, -.235, "bright", .006)                      # frizzen spring
    # left side: brass scroll and two screws
    b.plate(stroke2([(1.02, .40, .030), (.80, .36, .050), (.55, .40, .055), (.30, .36, .050), (.12, .22, .030)]), .185, .235, "brass", .014); b.screw(.80, .365, .23, .040, "bright", 1); b.screw(.30, .355, .23, .040, "bright", 1)
    b.sweep(curve([(.02, -.03, .024, .055), (.10, -.11, .026, .055), (.26, -.165, .028, .055), (.45, -.15, .028, .055), (.60, -.04, .026, .055), (.66, .12, .026, .055), (.72, .20, .034, .06), (.90, .205, .024, .055), (.98, .185, .014, .04)], 4), "brass", 10)      # trigger guard
    parts = {"Flintlock": (b, V())}; at = lambda P, pts: [(P.x + p[0], P.z + p[1], *p[2:]) for p in pts]
    h = Gun(); y = (-.325, -.250); H = lambda *p: at(HAMMER, p)
    h.plate(stroke2(H((.0, -.02, .100), (-.035, .09, .082), (-.045, .19, .062), (.0, .285, .056), (.09, .325, .048), (.215, .335, .034))), *y, "bright")      # swan neck into the lower jaw
    h.plate(stroke2(H((-.02, .20, .050), (-.075, .31, .046), (-.16, .385, .040), (-.255, .385, .032), (-.285, .315, .020))), -.32, -.255, "bright")             # curled thumb spur
    h.plate(H((.06, .378), (.27, .384), (.345, .412), (.27, .440), (.05, .438)), -.335, -.240, "flint", .012)
    h.plate(stroke2(H((-.005, .470, .040), (.10, .474, .040), (.225, .468, .026))), *y, "bright"); h.plate(H((.045, .33), (.095, .33), (.095, .55), (.045, .55)), -.305, -.27, "bright", .006); h.plate([p[:2] for p in round_(HAMMER.x + .07, HAMMER.z + .575, .058, 14)], -.325, -.250, "brass", .018)
    h.screw(HAMMER.x, HAMMER.z - .01, -.322, .052); parts["Hammer"] = (h, HAMMER)
    f = Gun(); F = lambda *p: at(FRIZZEN, p)
    f.plate(stroke2(F((.075, .045, .022), (.02, .0, .042), (-.12, .012, .030), (-.33, .014, .024))), -.350, -.225, "bright", .010)      # pan cover
    f.plate(stroke2(F((-.215, .015, .038), (-.235, .12, .034), (-.225, .23, .034), (-.170, .33, .036), (-.095, .385, .024))), -.350, -.225, "bright", .012)      # striking plate
    f.screw(FRIZZEN.x, FRIZZEN.z, -.348, .030); parts["Frizzen"] = (f, FRIZZEN)
    t = Gun(); t.sweep(curve([(.36, .24, .030, .032), (.375, .13, .028, .032), (.35, .03, .024, .030), (.30, -.05, .018, .026)], 4), "bright", 10); parts["Trigger"] = (t, TRIGGER)
    for g, _ in parts.values(): g.v = [v * SIZE for v in g.v]
    return {n: (g, q * SIZE) for n, (g, q) in parts.items()}

# ---------------------------------------------------------------- scenes
def turn(a): return Matrix.Rotation(math.radians(a), 4, "Y")
def add(G, col, tag, M, state=(COCKED, 0, 0), shadow=True):
    out = {}
    for name, (me, sh, piv) in G.items():
        root = out.get("Flintlock"); o = B.obj(("" if name == "Flintlock" else "Flintlock_") + name + tag, me, col, root, M if root is None else T(piv) @ turn(dict(Hammer=state[0], Frizzen=state[1], Trigger=state[2])[name]))
        B.obj(o.name + "_Ink", sh, col, o).visible_shadow = False; o.visible_shadow = shadow and name == "Flintlock"; out[name] = o
    for n, p in (("Grip", HAND), ("Muzzle", MUZZLE), ("Pan", PAN)): B.empty("Flintlock" + tag + "_" + n, col, out["Flintlock"], p)
    return out
def aim(f, up, loc): f = V(f).normalized(); return B.axes(f, B.perp(up, f), loc) @ T(-HAND)

def make():
    bpy.ops.wm.read_factory_settings(use_empty=True); first = bpy.context.scene; bpy.context.preferences.filepaths.save_version = 0; ink = B.ink_mat(); rep = {}; im = paint(); mats = (B.toon("Flintlock_Cel", im, shade=(.76, .74, .88)), ink)
    G = {n: (*m.make("Flintlock" if n == "Flintlock" else "Flintlock_" + n, mats, p), p) for n, (m, p) in model().items()}
    for me, sh, _ in G.values():
        me.calc_loop_triangles(); e = {}
        for p in me.polygons:
            for q in p.edge_keys: e[q] = e.get(q, 0) + 1
        vol = sum(me.vertices[t.vertices[0]].co.dot(me.vertices[t.vertices[1]].co.cross(me.vertices[t.vertices[2]].co)) for t in me.loop_triangles) / 6
        rep[me.name] = dict(triangles=len(me.loop_triangles), ink=sum(len(p.vertices) - 2 for p in sh.polygons), open_edges=sum(c != 2 for c in e.values()), volume=round(vol, 4), size=[round(max(v.co[i] for v in me.vertices) - min(v.co[i] for v in me.vertices), 3) for i in range(3)])
    SKY, SAND, SUN = (149, 196, 238), (232, 205, 165), (-.45, -.75, .8); fl = bpy.data.meshes.new("Sand"); fl.from_pydata([(-900, -900, 0), (900, -900, 0), (900, 900, 0), (-900, 900, 0)], [], [(0, 1, 2, 3)]); fl.materials.append(B.toon("Sand", color=SAND)); rig = B.load_r6(ink)
    def scene(n, sun=SUN, floor=True, sky=SKY): s = B.new_scene(n, sky, sun); floor and B.obj("Sand", fl, s.collection); return s, s.collection
    s, c = scene("1 Gun", floor=False, sky=(236, 214, 176)); add(G, c, "", T((0, 0, 0)), shadow=False); B.camera(s, "Right", (.85, -12, .1), (.85, 0, .02), ortho=2.95)
    s, c = scene("2 Scale"); B.place_r6(rig, c, "_Scale", {}); add(G, c, "_Scale", T((2.7, 0, 2.6))); B.camera(s, "Front", (1.4, -26, 3.3), (1.4, 0, 2.6), ortho=8.4)
    s, c = scene("3 Ready"); J = B.place_r6(rig, c, "_Ready", dict(RightArm=(-.55, -.50, .72), LeftArm=(.45, -.10, -1), RightLeg=(-.20, -.12, -1), LeftLeg=(.22, .05, -1))); A = J["RightArm"]; d = A.to_3x3() @ V((0, 0, -1)); add(G, c, "_Ready", aim((-.62, -.12, .78), (.78, 0, .62), A @ V((0, 0, -1.12)))); B.camera(s, "Hero", (-2.6, -14, 4.6), (-.7, 0, 3.4), lens=48)
    s, c = scene("4 Aim", (-.75, -.35, .8)); J = B.place_r6(rig, c, "_Aim", dict(RightArm=(-.05, -1, .02), RightLeg=(-.1, -.28, -1), LeftLeg=(.1, .22, -1))); A = J["RightArm"]; d = A.to_3x3() @ V((0, 0, -1)); add(G, c, "_Aim", aim(d, (0, 0, 1), A @ V((0, 0, -1.14)))); B.camera(s, "Side", (-11.5, -8, 4.8), (-.8, -1.3, 3.1), lens=50)
    s, c = scene("5 Fire", floor=False, sky=(236, 214, 176)); s.frame_start, s.frame_end = 1, 60; s.render.fps = 24; o = add(G, c, "_Fire", T((0, 0, 0)), shadow=False); B.camera(s, "Side", (.85, -12, .3), (.85, 0, .2), ortho=3.2)
    def key(ob, fr):
        for f, a in fr: ob.rotation_euler = (0, math.radians(a), 0); ob.keyframe_insert("rotation_euler", index=1, frame=f)
    key(o["Trigger"], ((1, 0), (10, 0), (13, PULL), (22, PULL), (28, 0))); key(o["Hammer"], ((1, COCKED), (13, COCKED), (16, FIRED), (40, FIRED), (50, COCKED))); key(o["Frizzen"], ((1, 0), (13, 0), (15, OPEN), (50, OPEN), (56, 0))); key(o["Flintlock"], ((1, 0), (16, 0), (18, -16), (30, 0)))
    tree = lambda me, M: BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); bpy.context.window.scene = s; clash = []
    body, seen = tree(G["Flintlock"][0], Matrix()), {}
    for i in range(0, 59 * 4 + 1):      # every quarter frame of the real animation, in the gun's own space
        s.frame_set(1 + i // 4, subframe=i % 4 / 4); a, b = (round(o[n].rotation_euler.y, 6) for n in ("Hammer", "Frizzen"))
        if (a, b) not in seen: h = tree(G["Hammer"][0], o["Hammer"].matrix_local); seen[a, b] = [n for n, w in (("Frizzen", tree(G["Frizzen"][0], o["Frizzen"].matrix_local)), ("Flintlock", body)) if h.overlap(w)]
        clash += [("Hammer", n, 1 + i / 4) for n in seen[a, b]]
    rep["fire_animation_clashes"] = clash
    bpy.data.scenes.remove(first); [q.frame_set(1) for q in bpy.data.scenes]; export(G, im); bpy.ops.wm.save_as_mainfile(filepath=B.OUT("Flintlock.blend"), compress=True); json.dump(rep, open(B.OUT("export", "report.json"), "w"), indent=1)
    for k, r in rep.items(): print("REPORT", k, r)

def export(G, image):
    sc = bpy.data.scenes.new("export"); bpy.context.window.scene = sc; r = lambda v: [round(c, 4) for c in v]
    def pbr(name, im=None):
        m = bpy.data.materials.new(name); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = 1; m.use_backface_culling = True
        if im: t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = im; m.node_tree.links.new(t.outputs[0], b.inputs["Base Color"])
        else: b.inputs["Base Color"].default_value = (*B.lin(B.INK), 1)
        return m
    a, k = pbr("Flintlock_Export", image), pbr("InkExport"); obs = []
    for me, sh, loc in G.values():
        for q, m in ((me, a), (sh, k)): c = q.copy(); c.materials.clear(); c.materials.append(m); o = B.obj("x", c, sc.collection); o.name = q.name + "_glb"; o.location = loc; obs.append(o)
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in obs]; bpy.ops.export_scene.gltf(filepath=B.OUT("export", "Flintlock.glb"), export_format="GLB", use_selection=True, use_active_scene=True, export_animations=False)
    json.dump(dict(space="Blender axes, 1 unit = 1 stud, +X muzzle, +Z up, -Y lock side. In glTF (Y up) a point (x, y, z) becomes (x, z, -y).", grip=r(HAND), muzzle=r(MUZZLE), pan=r(PAN), turn_axis=[0, 1, 0], Hammer=dict(pivot=r(HAMMER * SIZE), cocked=COCKED, fired=FIRED), Frizzen=dict(pivot=r(FRIZZEN * SIZE), closed=0, open=OPEN), Trigger=dict(pivot=r(TRIGGER * SIZE), rest=0, pulled=PULL)), open(B.OUT("export", "attachments.json"), "w"), indent=1)
    [bpy.data.objects.remove(o) for o in obs]; bpy.context.window.scene = bpy.data.scenes["1 Gun"]; bpy.data.scenes.remove(sc)

def render(job):
    def use(n): q = bpy.data.scenes[n]; bpy.context.window.scene = q; return q
    def shot(q, name, w, h): r = q.render; r.resolution_x, r.resolution_y = w, h; r.image_settings.file_format = "JPEG"; r.image_settings.quality = 93; r.filepath = B.OUT("renders", name + ".jpg"); bpy.ops.render.render(write_still=True)
    def light(q, d): q.objects[q.name + " Sun"].rotation_euler = V(d).to_track_quat("Z", "Y").to_euler()
    if job == "side": shot(use("1 Gun"), "right_side", 1500, 950)
    elif job == "close": q = use("1 Gun"); B.camera(q, "A", (4.2, -9, 4.2), (.85, 0, .03), ortho=2.95); shot(q, "front_right", 1400, 950)
    elif job == "left": q = use("1 Gun"); light(q, (-.4, .8, .8)); B.camera(q, "L", (-1.2, 10, 3.2), (.85, 0, .03), ortho=2.95); shot(q, "left_side", 1400, 950)
    elif job == "scale": shot(use("2 Scale"), "scale", 1400, 900)
    elif job == "ready": shot(use("3 Ready"), "ready", 1300, 1050)
    elif job == "aim": q = use("4 Aim"); shot(q, "aim", 1300, 1000); light(q, (-.5, .7, .8)); B.camera(q, "Player", (.2, 11, 6.0), (-1.4, -4, 3.3), lens=25.7); shot(q, "player_camera", 1280, 720)
    elif job == "fire":
        q = use("5 Fire")
        for f in (1, 16, 18): q.frame_set(f); shot(q, f"fire_{f:02d}", 900, 640)
    elif job == "ring":      # a drawing of the lock-on, same sizes as src/Weapons/Flintlock.luau
        q = use("4 Aim"); light(q, (-.5, .7, .8)); col = q.collection; cam = B.camera(q, "Ring", (-3.6, 8.5, 5.6), (-1.0, -9, 3.0), lens=30); q.view_layers[0].update(); face = cam.matrix_world.to_quaternion().to_matrix().to_4x4(); C = V((-3.4, -13, 3)); near = .5      # rings are drawn halfway to the camera so the ground never cuts them
        J = B.place_r6({k: (bpy.data.meshes["R6_" + k], bpy.data.meshes["R6_" + k + "_Ink"], V(m)) for k, m in dict(Head=(0, 0, 4.5), Torso=(0, 0, 3), RightArm=(-1.5, 0, 3), LeftArm=(1.5, 0, 3), RightLeg=(-.5, 0, 1), LeftLeg=(.5, 0, 1)).items()}, col, "_Runner", dict(RightArm=(-.1, .75, -1), LeftArm=(.1, -.75, -1), RightLeg=(0, -.7, -1), LeftLeg=(0, .7, -1)))
        for o in [o for o in col.objects if "_Runner" in o.name and not o.parent]: o.matrix_world = T((C.x, C.y, 0)) @ Matrix.Rotation(math.radians(115), 4, "Z") @ o.matrix_basis
        def flat(n, c):
            m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); e, o = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial"); e.inputs[0].default_value = (*B.lin(c), 1); nt.links.new(e.outputs[0], o.inputs[0]); return m
        ink, gold, white = flat("RI", B.INK), flat("RG", (255, 205, 84)), flat("RW", (255, 252, 244)); made = []
        def poly(v, f, m, z):
            me = bpy.data.meshes.new("Ring"); me.from_pydata([V(q) * near for q in v], [], f); me.materials.append(m); o = B.obj("Ring", me, col, None, T(C.lerp(cam.location, 1 - near) + face.to_3x3() @ V((0, 0, z * .1))) @ face); o.visible_shadow = False; made.append(o)
        def ring(r, w, m, z):
            for ww, mm, zz in ((w + .11, ink, z), (w, m, z + .01)): n = 72; poly([(q * math.cos(TAU*i/n), q * math.sin(TAU*i/n), 0) for q in (r - ww/2, r + ww/2) for i in range(n)], [(i, (i+1) % n, n + (i+1) % n, n + i) for i in range(n)], mm, zz)
        for f, share in enumerate((.12, .62, 1)):
            [bpy.data.objects.remove(o) for o in made]; made = []; ring(1.75, .11, gold if share == 1 else white, .1)
            if share < 1: ring(1.75 * (1 + 2.4 * (1 - share)), .13, gold, .2)
            else:
                for i in range(4):
                    d, s = V((math.cos(i * TAU/4), math.sin(i * TAU/4), 0)), V((-math.sin(i * TAU/4), math.cos(i * TAU/4), 0))
                    for g, m, z in ((.055, ink, .3), (0, gold, .31)): poly([d * a + s * b for a, b in ((2.0 - g, -.10 - g), (2.62 + g, -.10 - g), (2.62 + g, .10 + g), (2.0 - g, .10 + g))], [(0, 1, 2, 3)], m, z)
            shot(q, f"lock_{f + 1}", 1100, 700)
    elif job == "check":
        old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=B.OUT("export", "Flintlock.glb"))
        for o in sorted(set(bpy.data.objects) - old, key=lambda o: o.name):
            if o.type == "MESH": o.data.calc_loop_triangles(); print("GLB", o.name, len(o.data.loop_triangles), "size", [round(d, 3) for d in o.dimensions], "at", [round(v, 3) for v in o.location], [tuple(x.image.size) for m in o.data.materials for x in m.node_tree.nodes if x.type == "TEX_IMAGE"])
if __name__ == "__main__": [render(j) for j in sys.argv[-1].split(",")] if "--" in sys.argv else make()

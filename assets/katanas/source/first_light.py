"""First Light: the signature sword. Original design: a sunrise. Reuses the kit in build.py.
blender -b --factory-startup -P first_light.py                              builds textures, .blend, .glb, report.json
blender -b FirstLight.blend -P first_light.py -- sheet|close|held|carry|draw|check     renders and export check"""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as B
B.ROOT = os.path.join(B.ROOT, "first_light")
B.R, B.GRIP, B.GUARD0, B.GUARD1, B.MOUTH = 17.0, .66, .705, .755, .76
P, oval, band, cell, TAU = B.P, B.oval, B.band, B.cell, math.tau
S = dict(name="FirstLight", L=3.5, w=.205, tip=.40)
INDIGO, SILVER, COPPER, PALE = (46, 48, 112), (214, 222, 236), (222, 134, 112), (250, 196, 172)
DAWN = [(0, INDIGO), (.56, (82, 66, 140)), (.70, (146, 88, 158)), (.81, (222, 124, 160)), (.90, (252, 184, 184))]

def paint():
    n = B.TEX * B.SS; img = np.zeros((n, n, 3), np.float32)
    def area(row):
        v0, v1 = band(row); y0 = row * n // 4; yy, xx = np.mgrid[y0:y0 + n // 4, 0:n]; return img[y0:y0 + n // 4], (xx + .5) / n, ((yy + .5) / n - v0) / (v1 - v0)
    A, U, V = area(0); s = U * S["L"]; A[:] = (216, 225, 238); A[V < .40] = (150, 164, 198)
    h = .66 - .08 * np.sin(s * 2.7) - .035 * np.sin(s * 6.1 + 1)              # low rolling horizon
    A[V > h] = (246, 158, 178); A[V > h + .13] = (255, 246, 240)
    A[np.abs(V - .40) < .022] = (92, 100, 146)
    for c, w in ((.40, .012), (.424, .004)): A[(np.abs(U - c - (V - .5) * .03) < w) & (V > .42)] = (255, 255, 255)
    A, U, V = area(1)
    for at, c in DAWN: A[U > at + (.012 * np.cos(V * TAU * 2) if at else 0)] = c
    A[U > 1 - .125 / (S["L"] + .14)] = COPPER
    A, U, V = area(2); a = U * 2 * B.GRIP; A[:] = INDIGO; k = 2 * B.GRIP / 10
    d = np.abs((a / k) % 1 - .5) / .5 + np.abs((V * 2) % 1 - .5) / .27; A[d < .95] = B.INK; A[d < .66] = SILVER
    A = img[3 * n // 4:]; cols = dict(metal=COPPER, metal2=PALE, collar=PALE, cap=COPPER, dark=(40, 34, 56), cord=SILVER, fitting=COPPER, ink=B.INK)
    for k, i in B.CELL.items(): A[:, i * n // 8:(i + 1) * n // 8] = cols[k]
    out = img.reshape(B.TEX, B.SS, B.TEX, B.SS, 3).mean((1, 3)) / 255; im = bpy.data.images.new("FirstLight_Color", B.TEX, B.TEX, alpha=False)
    im.pixels.foreach_set(np.concatenate([out, np.ones((B.TEX, B.TEX, 1), np.float32)], -1).astype(np.float32).ravel()); im.filepath_raw = B.OUT("textures", "FirstLight_Color.png"); im.file_format = "PNG"; im.save(); im.pack(); return im

def sword_mesh():
    m = B.Mesh(); w, L = S["w"], S["L"]; B0 = B.MOUTH; h = w / 2; v0, v1 = band(0); uv = lambda j, i, a, u, y: ((a - B0) / L, v0 + (v1 - v0) * (u + h) / w)
    def section(a, edge, t): r = -h + .40 * (edge + h); return (a, [(edge, 0), (r, .030 * t), (-h + .006, .020 * t), (-h, 0), (-h + .006, -.020 * t), (r, -.030 * t)])
    rings = [section(B0 - .04 + (L + .04 - S["tip"]) * i / 20, h, 1) for i in range(21)]
    for i in range(1, 15): q = i / 14 * .985; rings.append(section(B0 + L - S["tip"] * (1 - q), -h + w * (1 - q ** 2.1), (1 - q) ** .5))
    m.loft(rings, uv, caps=False); n = len(m.v); m.v.append(P(B0 + L, -h, 0)); o = n - 6
    for i in range(6): k = (i + 1) % 6; m.face((o + i, o + k, n), ((.99, v1), (.99, (v0 + v1) / 2), (1, v0)), False, True)
    m.face(tuple(range(5, -1, -1)), [(0, v0)] * 6, False, False)
    m.solid("collar", [(B0 - .03, oval(h + .010, .038, p=5)), (B0 + .15, oval(h + .010, .038, p=5))])
    # guard: a half sun. Seven shallow points rise on the cutting-edge side, the back is a smooth disc.
    G0, G1 = B.GUARD0, B.GUARD1; pts = []
    for i in range(7):
        c = -90 + 180 * (i + .5) / 7
        for da, r in ((-12.8, .245), (0, .310)): t = math.radians(c + da); pts.append((r * math.cos(t), r * math.sin(t)))
    pts += [(.245 * math.cos(math.radians(d)), .245 * math.sin(math.radians(d))) for d in range(90, 268, 9)]
    k = lambda f: [(u * f, y * f) for u, y in pts]
    m.solid("metal", [(G0, k(.95)), (G0 + .012, k(1)), (G1 - .012, k(1)), (G1, k(.95))])
    m.solid("metal2", [(G0 - .018, oval(.150, .125, 28)), (G0 + .004, oval(.150, .125, 28))])      # pale washer under the sun
    n = 24; g0, g1 = band(2); G = B.GRIP; rr = []
    for i in range(13): a = -G + 2 * G * i / 12; f = .92 + .08 * (a / G) ** 2; rr.append((a, oval(.096 * f, .076 * f, n, 2.2)))
    m.loft(rr, lambda j, i, a, u, y: (.003 + .994 * (a + G) / (2 * G), g0 + (g1 - g0) * i / n), smooth=True)
    m.solid("cap", [(G - .035, oval(.107, .087, n)), (G0 - .014, oval(.112, .091, n))], smooth=True)
    m.solid("cap", [(-G - .085, oval(.070, .052, n)), (-G - .068, oval(.096, .076, n)), (-G - .03, oval(.107, .087, n)), (-G + .06, oval(.107, .087, n))], smooth=True)
    for q in (1, -1):      # small copper sun set into each side of the grip
        c = lambda r: [(r * math.cos(TAU * i / 12), r * math.sin(TAU * i / 12)) for i in range(12)]
        m.tube("metal", [(.066, 0, q * .055, .040), (.066, 0, q * .086, .040), (.066, 0, q * .094, .028)], 12)
    return m

def scabbard_mesh():
    m = B.Mesh(); h = S["w"] / 2; L = S["L"] + .14; A0 = B.MOUTH + .006; n = 28; hu, hy = h + .042, .084; v0, v1 = band(1); end = A0 + L; dome = [(end - .12 + .12 * math.sin(t), .55 + .45 * math.cos(t), .45 + .55 * math.cos(t)) for t in (.4, .8, 1.15, 1.45)]
    out = [(A0 + (L - .12) * i / 20, oval(hu, hy, n)) for i in range(21)] + [(a, oval(hu * f, hy * g, n)) for a, f, g in dome]
    m.loft(out, lambda j, i, a, u, y: (min(.997, max(.003, (a - A0) / L)), v0 + (v1 - v0) * i / n), smooth=True, caps=False); o = len(m.v); ho = len(out) - 1; m.face(tuple(ho * n + i for i in range(n)), [(.997, v0 + .1)] * n, True, True)
    inn = [(A0 + (L - .08) * i / 20, oval(h + .024, .050, n, 6)) for i in range(21)]; m.v += [P(a, u, y) for a, r in inn for u, y in r]; dk = cell("dark", 0, 0)
    for j in range(20):
        for i in range(n): k = (i + 1) % n; m.face((o + j*n + k, o + j*n + i, o + (j+1)*n + i, o + (j+1)*n + k), (dk,) * 4, False, False)
    m.face(tuple(o + 20*n + i for i in range(n - 1, -1, -1)), (dk,) * n, False, False)
    for i in range(n): k = (i + 1) % n; m.face((k, i, o + i, o + k), [cell("fitting", 0, 0)] * 4, False, False)
    flat = lambda c: lambda j, i, s, u, y: cell(c, 0, 0)
    ring = lambda a, b, g, c: m.loft([(a, oval(hu - .004, hy - .004, n)), (a, oval(hu + g, hy + g, n)), (b, oval(hu + g, hy + g, n)), (b, oval(hu - .004, hy - .004, n))], flat(c), loop=True)
    ring(A0 + .001, A0 + .12, .010, "fitting")
    # copper end cap
    ring(end - .26, end - .118, .012, "fitting")      # the dome beyond it is painted copper; no inner disc, the blade tip passes here
    # silver cord: three turns, a knot, two loops and two hanging ends
    for i in range(3): ring(A0 + .50 + i * .066, A0 + .558 + i * .066, .020, "cord")
    c = A0 + .595; y = hy + .040
    cord = lambda pts, r=.021, ends=False: m.tube("cord", [(*q, r if not (ends and j == len(pts) * 3 - 3) else r) for j, q in enumerate(B.smooth(pts))], 8)
    for d in (1, -1):
        cord([(c, d*.02, y + .02), (c - .10, d*.10, y + .030), (c - .16, d*.17, y + .022), (c - .07, d*.20, y + .012), (c + .03, d*.11, y + .018), (c + .02, d*.02, y + .02)])
        e = .50 if d == 1 else .40; cord([(c + .02, d*.02, y + .012), (c + .16, d*.065, y + .010), (c + .30, d*.050, y), (c + e, d*.075, y)])
        m.tube("cord", [(c + e - .01, d*.075, y, .020), (c + e + .03, d*.077, y, .032), (c + e + .11, d*.080, y, .036)], 8)
    m.tube("cord", [(c - .045, 0, y + .022, .030), (c - .02, 0, y + .026, .050), (c + .03, 0, y + .026, .050), (c + .055, 0, y + .022, .030)], 10)
    return m

def make():
    bpy.ops.wm.read_factory_settings(use_empty=True); first = bpy.context.scene; ink = B.ink_mat(); im = paint(); mats = (B.toon("FirstLight_Cel", im, shade=(.74, .74, .88)), ink)
    K = dict(name="FirstLight", L=S["L"], w=S["w"], image=im); K["sword"] = sword_mesh().make("FirstLight", mats, Vector()); K["scabbard"] = scabbard_mesh().make("FirstLight_Scabbard", mats, P(B.MOUTH, 0, 0)); rep = {}
    for kind in ("sword", "scabbard"):
        me, sh = K[kind]; me.calc_loop_triangles(); e = {}
        for p in me.polygons:
            for q in p.edge_keys: e[q] = e.get(q, 0) + 1
        rep[me.name] = dict(triangles=len(me.loop_triangles), ink_triangles=sum(len(p.vertices) - 2 for p in sh.polygons), open_edges=sum(c != 2 for c in e.values()), size=[round(max(v.co[i] for v in me.vertices) - min(v.co[i] for v in me.vertices), 3) for i in range(3)])
    T = Matrix.Translation; tree = lambda me, M: BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); st = tree(K["scabbard"][0], T(P(B.MOUTH, 0, 0))); C = T((-B.R, 0, 0)); full = (S["L"] + .25) / B.R
    rep["draw_contacts"] = sum(len(st.overlap(tree(K["sword"][0], C @ Matrix.Rotation(full * i / 60, 4, "Y") @ C.inverted()))) for i in range(61))
    BG = (128, 122, 158); fl = bpy.data.meshes.new("Floor"); fl.from_pydata([(-900, -900, 0), (900, -900, 0), (900, 900, 0), (-900, 900, 0)], [], [(0, 1, 2, 3)]); fl.materials.append(B.toon("Floor", color=(188, 178, 198))); rig = B.load_r6(ink)
    s = B.new_scene("1 Scale", BG, (-.45, -.75, .8)); c = s.collection; B.obj("Floor", fl, c); B.place_r6(rig, c, "", {})
    B.add_sword(K, c, "", B.axes((-1, 0, 0), (0, 0, 1), (3.0, 0, .85))); B.add_scabbard(K, c, "", B.axes((-1, 0, 0), (0, 0, 1), (4.1, 0, .85)) @ T(P(B.MOUTH, 0, 0))); B.camera(s, "Front", (1.7, -26, 3.3), (1.7, 0, 2.6), ortho=8.6)
    s = B.new_scene("2 Draw", BG); c = s.collection; s.frame_start, s.frame_end = 1, 72; s.render.fps = 24
    root = B.empty("FirstLight_Stand", c, size=.3); root.matrix_local = T((1.2, 0, .2)) @ Matrix.Rotation(math.radians(-90), 4, "Y") @ Matrix.Rotation(math.pi, 4, "Z"); B.add_scabbard(K, c, "_Draw", T(P(B.MOUTH, 0, 0)), root); pv = B.empty("FirstLight_DrawPivot", c, root, (-B.R, 0, 0), .3); B.add_sword(K, c, "_Draw", T((B.R, 0, 0)), pv)
    for f, k in ((1, 0), (10, 0), (34, 1), (48, 1), (68, 0), (72, 0)): pv.rotation_euler = (0, full * k, 0); pv.keyframe_insert("rotation_euler", index=1, frame=f)
    B.camera(s, "Side", (.9, -20, .35), (.9, 0, .35), ortho=10.4)
    dirs = lambda A, v: B.perp(v, A.to_3x3() @ Vector((0, 0, -1)))
    s = B.new_scene("3 Held", BG, (-.45, -.75, .8)); c = s.collection; B.obj("Floor", fl, c); J = B.place_r6(rig, c, "_Held", dict(RightArm=(-.45, -.80, -.30), LeftArm=(.30, .15, -1), RightLeg=(-.20, -.10, -1), LeftLeg=(.20, 0, -1))); A = J["RightArm"]
    B.add_sword(K, c, "_Held", B.axes((-1, -.35, -.2), dirs(A, (-.62, -.15, 1)), A @ Vector((0, 0, -1)))); back(K, c, "_Worn", J["Torso"], False); B.camera(s, "Hero", (2.6, -14, 4.8), (-.5, 0, 3.6), lens=50)
    s = B.new_scene("4 Carried", BG, (-.45, .75, .8)); c = s.collection; B.obj("Floor", fl, c); J = B.place_r6(rig, c, "_Carry", {}); back(K, c, "_Carry", J["Torso"], True); B.camera(s, "Back", (-3.4, 12, 5), (0, 0, 2.95), lens=52)
    s = B.new_scene("5 Mouth grip", BG, (-.45, -.75, .8)); c = s.collection; B.obj("Floor", fl, c); J = B.place_r6(rig, c, "_Mouth", {}); B.add_sword(K, c, "_Mouth", B.axes((0, -.55, -1), (1, 0, 0), J["Head"] @ Vector((0, -.67, -.19)))); B.camera(s, "Hero", (2.6, -14, 4.8), (1.0, 0, 3.2), lens=52)
    bpy.data.scenes.remove(first); [q.frame_set(1) for q in bpy.data.scenes]; B.export([K], rep); bpy.ops.wm.save_as_mainfile(filepath=B.OUT("FirstLight.blend"), compress=True); json.dump(rep, open(B.OUT("export", "report.json"), "w"), indent=1); print("REPORT", json.dumps(rep))

def back(K, col, tag, torso, sword):
    z = Vector((.55, 0, -1)).normalized(); M = torso @ B.axes(Vector((-1, 0, -.55)), z, Vector((-.62, .605, .92))); B.add_scabbard(K, col, tag, M)
    if sword: B.add_sword(K, col, tag, M @ Matrix.Translation(-P(B.MOUTH, 0, 0)))

def render(job):
    def use(n): q = bpy.data.scenes[n]; bpy.context.window.scene = q; return q
    def shot(q, name, w, h): r = q.render; r.resolution_x, r.resolution_y = w, h; r.image_settings.file_format = "JPEG"; r.image_settings.quality = 93; r.filepath = B.OUT("renders", name + ".jpg"); bpy.ops.render.render(write_still=True)
    if job == "sheet": shot(use("1 Scale"), "scale", 1500, 1000)
    elif job == "close":
        q = use("1 Scale"); q.collection.objects["Floor"].hide_render = True; B.camera(q, "C", (1.2, -8, 5.0), (3.05, 0, 1.35), ortho=1.9); shot(q, "close_guard", 900, 1000); B.camera(q, "D", (2.6, -8, 3.6), (4.1, 0, 2.05), ortho=1.7); shot(q, "close_cord", 900, 1000)
    elif job == "held": shot(use("3 Held"), "held", 1300, 1100); shot(use("5 Mouth grip"), "mouth", 1200, 900)
    elif job == "carry": shot(use("4 Carried"), "carried", 1000, 1000)
    elif job == "draw":
        q = use("2 Draw")
        for f in (1, 22, 40): q.frame_set(f); shot(q, f"draw_{f:02d}", 1100, 360)
    elif job == "check":
        old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=B.OUT("export", "FirstLight.glb"))
        for o in set(bpy.data.objects) - old:
            if o.type == "MESH": o.data.calc_loop_triangles(); print("GLB", o.name, len(o.data.loop_triangles), [round(d, 3) for d in o.dimensions], "images", [tuple(x.image.size) for m in o.data.materials for x in m.node_tree.nodes if x.type == "TEX_IMAGE"])
if __name__ == "__main__": render(sys.argv[-1]) if "--" in sys.argv else make()

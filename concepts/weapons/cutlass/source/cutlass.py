"""Starter cutlass, CONCEPT. Original design in the flintlock's style; shares its cel code and colours.
blender -b --factory-startup -P cutlass.py -- <job,job>     jobs: side angle hilt hero back scale export check
1 unit = 1 stud. +X tip, -Z cutting edge, origin in the middle of the grip."""
import bpy, sys, os, math, tempfile
import numpy as np
from mathutils import Vector as V, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "assets"))
sys.path.insert(0, os.path.join(A, "flintlock", "source"))
import flintlock as F
B = F.B; B.INKW = .015; TAU, T = math.tau, Matrix.Translation
SPINE = [(.60, .137), (.80, .140), (1.10, .165), (1.40, .215), (1.66, .290), (1.90, .385)]
CLIP = [(1.90, .385), (2.03, .378), (2.18, .435), (2.35, .580)]      # hollow clipped point, crisp corner
EDGE = [(.60, -.163), (.80, -.185), (1.10, -.205), (1.40, -.200), (1.68, -.165), (1.92, -.095), (2.10, .010), (2.22, .140), (2.30, .300), (2.352, .555)]

LONG = 1.62      # version 1 was 3.1 studs long and looked squat to the owner
def stretch(p): x, z = p; k = (x - .60) / 1.75; return (.60 + (x - .60) * LONG, z * 1.10 + .13 * k * k)
SPINE, CLIP, EDGE = ([stretch(p) for p in q] for q in (SPINE, CLIP, EDGE)); TIP = stretch((2.36, .592))

def blade_image():
    """across: 0 = edge, 1 = back. Clean shapes: bright ground edge, pale body, darker back, two glints"""
    w, h = 4096, 1024; yy, xx = np.mgrid[0:h, 0:w]; U, W = (xx + .5) / w, (yy + .5) / h; I = np.zeros((h, w, 3), np.float32)
    I[:] = (188, 201, 222); I[W > .80] = (142, 157, 188); I[W < .31] = (240, 246, 252); I[np.abs(W - .31) < .012] = (120, 134, 166)
    for c, k in ((.40, .020), (.448, .007)): I[(np.abs(U - c - (W - .5) * .10) < k) & (W > .33) & (W < .97)] = (246, 250, 255)
    I[(U < .10 - .05 * W) & (W > .325)] = (142, 157, 188)      # shadow of the cup
    out = I.reshape(512, 2, 2048, 2, 3).mean((1, 3)) / 255; im = bpy.data.images.new("Cutlass_Blade", 2048, 512, alpha=False)
    im.pixels.foreach_set(np.concatenate([out, np.ones((512, 2048, 1), np.float32)], -1).astype(np.float32).ravel()); im.pack(); return im

def blade():
    m = B.Mesh(); s = np.array(B.smooth(SPINE, 6)[:-1] + B.smooth(CLIP, 5)); e = np.array(B.smooth(EDGE, 8)); n = len(s) - 1
    q = np.linspace(0, len(e) - 1, len(s)); e = np.stack([np.interp(q, np.arange(len(e)), e[:, k]) for k in (0, 1)], 1); N = 7; W = (0, .31, .80, 1, 1, .80, .31, 0)
    for i in range(n):      # edge, ground line, dark band, back; vertices sit on the colour borders so they stay clean
        a, b = e[i], s[i]; k = 1 - .55 * (i / n) ** 3; at = lambda w, y: V(((a + (b - a) * w)[0], y * k, (a + (b - a) * w)[1]))
        m.v += [at(0, 0), at(.31, .052), at(.80, .052), at(1, .036), at(1, -.036), at(.80, -.052), at(.31, -.052)]
    uv = lambda i, j: (.004 + .992 * i / n, .004 + .992 * W[j])
    for i in range(n - 1):
        for j in range(N):
            k = (j + 1) % N; m.face((i*N + j, i*N + k, i*N + N + k, i*N + N + j), [uv(i, j), uv(i, j+1), uv(i+1, j+1), uv(i+1, j)] if j != 3 else [(.3, .9)] * 4, False, True)
    t = len(m.v); m.v.append(V((TIP[0], 0, TIP[1])))
    for j in range(N): m.face(((n-1)*N + j, (n-1)*N + (j+1) % N, t), [uv(n-1, j), uv(n-1, j+1), (.996, .004 + .992 * (W[j] + W[j+1]) / 2)], False, True)
    m.face(tuple(range(N - 1, -1, -1)), [(.05, .5)] * N, False, False); return m

def cup_ring(x, r, n=36):      # deep on the knuckle side, shallow on the arm side
    return [V((x, r * .86 * math.sin(TAU*j/n), -r * math.cos(TAU*j/n) * (1 if math.cos(TAU*j/n) > 0 else .46))) for j in range(n)]
def hilt():
    b = F.Gun()
    b.sweep([(-.44, .0, .105, .092), (-.36, .004, .112, .098), (-.16, .012, .122, .106), (.06, .008, .116, .100), (.26, .0, .104, .092), (.50, .0, .100, .088)], "wood", 24, 2.3, row=0, k=4)
    for i in range(4): x = .155 + i * .058; b.sweep([(x - .029, .003, .108, .096), (x - .016, .003, .130, .116), (x + .016, .003, .130, .116), (x + .029, .003, .108, .096)], "rope", 24, 2.3)
    b.sweep([(-.40, .002, .108, .096), (-.415, .002, .132, .118), (-.465, .002, .132, .118), (-.48, .002, .108, .096)], "brass", 24, 2.3)
    b.sweep(B.smooth([(-.46, .0, .085, .080), (-.50, .0, .118, .112), (-.55, .0, .138, .130), (-.61, .0, .131, .123), (-.66, .0, .092, .086), (-.68, .0, .040, .038)], 4), "brass", 28, 2, row=2)
    # sheet-metal cup with a thick brass rim
    prof = [(.575, .10), (.570, .20), (.545, .31), (.490, .40), (.400, .455), (.375, .445), (.460, .385), (.515, .300), (.535, .195), (.538, .10)]
    rings = [cup_ring(*p) for p in prof[::-1]]; b.skin(rings, "steel", 1, us=[.93, .94, .95, .96, .97, .72, .60, .45, .25, .05])
    n = 36; c = cup_ring(.390, .455, n); o = len(b.v); q = 10
    for j in range(n):
        d = V((0, c[j].y, c[j].z)).normalized(); b.v += [c[j] + d * .036 * math.cos(TAU*i/q) + V((1, 0, 0)) * .040 * math.sin(TAU*i/q) for i in range(q)]
    for j in range(n):
        for i in range(q): k, l = (i+1) % q, (j+1) % n; b.add((o+j*q+i, o+l*q+i, o+l*q+k, o+j*q+k), "brass", True)
    # knuckle bow, from the rim to the pommel
    b.sweep(B.smooth([(.42, -.425, .030, .120), (.30, -.480, .030, .105), (.08, -.492, .030, .085), (-.16, -.455, .030, .072), (-.36, -.360, .030, .066), (-.50, -.225, .032, .066), (-.575, -.09, .036, .070)], 4), "brass", 14, 3)
    # collar where the blade leaves the cup
    b.sweep([(.545, -.006, .168, .078), (.560, -.006, .190, .096), (.640, -.006, .186, .092), (.655, -.006, .168, .074)], "brass", 20, 4)
    return b

def closed_out(me):
    e = {}
    for p in me.polygons:
        for k in p.edge_keys: e[k] = e.get(k, 0) + 1
    me.calc_loop_triangles(); vol = sum(me.vertices[t.vertices[0]].co.dot(me.vertices[t.vertices[1]].co.cross(me.vertices[t.vertices[2]].co)) for t in me.loop_triangles) / 6
    import bmesh; bm = bmesh.new(); bm.from_mesh(me); left = set(bm.verts); bad = 0
    while left:
        st = [left.pop()]; isl = set(st)
        while st:
            for ed in st.pop().link_edges:
                for v in ed.verts:
                    if v in left: left.discard(v); isl.add(v); st.append(v)
        c = sum((v.co for v in isl), V()) / len(isl); fs = {f for v in isl for f in v.link_faces}
        bad += sum((f.verts[i].co - c).dot((f.verts[i+1].co - c).cross(f.verts[i+2].co - c)) for f in fs for i in [0] for _ in [0] if len(f.verts) > 2) < 0
    print("INSIDE-OUT PIECES", bad); print("REPORT", me.name, "tris", len(me.loop_triangles), "open", sum(c != 2 for c in e.values()), "vol", round(vol, 4), "size", [round(max(v.co[i] for v in me.vertices) - min(v.co[i] for v in me.vertices), 2) for i in range(3)])

def main(jobs):
    bpy.ops.wm.read_factory_settings(use_empty=True); ink = B.ink_mat(); B.ROOT = tempfile.mkdtemp(); im = F.paint(); B.ROOT = os.path.normpath(os.path.join(HERE, ".."))
    os.makedirs(os.path.join(B.ROOT, "renders"), exist_ok=True); sh = (.76, .74, .88); bim = blade_image()
    parts = [hilt().make("Cutlass_Hilt", (B.toon("Hilt", im, shade=sh), ink), V()), blade().make("Cutlass_Blade", (B.toon("Blade", bim, shade=sh), ink), V())]
    [closed_out(p[0]) for p in parts]; rig = B.load_r6(ink)
    with bpy.data.libraries.load(os.path.join(A, "flintlock", "Flintlock.blend")) as (src, dst): dst.meshes = [n for n in src.meshes if n.startswith("Flintlock")]
    gun = {m.name: m for m in dst.meshes}
    def cutlass(c, tag, M, shadow=True):
        for me, s in parts:
            o = B.obj(me.name + tag, me, c, None, M); o.visible_shadow = shadow; B.obj(me.name + tag + "_Ink", s, c, o).visible_shadow = False
    def pistol(c, tag, M):
        P = dict(Hammer=(F.HAMMER, F.COCKED), Frizzen=(F.FRIZZEN, 0), Trigger=(F.TRIGGER, 0))
        for n in ("Flintlock", "Flintlock_Hammer", "Flintlock_Frizzen", "Flintlock_Trigger"):
            k = n.split("_")[-1]; L = M if n == "Flintlock" else M @ T(P[k][0] * F.SIZE) @ F.turn(P[k][1])
            for q in (n, n + "_Ink"): o = B.obj(q + tag, gun[q], c, None, L); o.visible_shadow = q == "Flintlock"
    SAND = bpy.data.meshes.new("Sand"); SAND.from_pydata([(-900, -900, 0), (900, -900, 0), (900, 900, 0), (-900, 900, 0)], [], [(0, 1, 2, 3)]); SAND.materials.append(B.toon("Sand", color=(232, 205, 165)))
    paper = (236, 214, 176); sky = (149, 196, 238)
    def shot(s, name, w, h):
        bpy.context.window.scene = s; r = s.render; r.resolution_x, r.resolution_y = w, h; r.image_settings.file_format = "JPEG"; r.image_settings.quality = 93; r.filepath = B.OUT("renders", name + ".jpg"); bpy.ops.render.render(write_still=True)
    def studio(n, sun=(-.45, -.75, .8)): s = B.new_scene(n, paper, sun); cutlass(s.collection, "_" + n, Matrix(), False); return s
    def hold(M, tilt, side):      # grip across the front of the fist, edge away from the arm
        d = (M.to_3x3() @ V((0, 0, -1))).normalized(); x = V(tilt).normalized(); z = -B.perp(d, x).normalized(); return B.axes(x, z, M @ V((0, 0, -1.17)))
    def pirate(n, sun, both=True):
        s = B.new_scene(n, sky, sun); c = s.collection; B.obj("Sand" + n, SAND, c)
        J = B.place_r6(rig, c, "_" + n, dict(RightArm=(-1, -.42, .10), LeftArm=(.55, -.35, -.9), RightLeg=(-.20, -.25, -1), LeftLeg=(.22, .2, -1)))
        cutlass(c, "_" + n, hold(J["RightArm"], (.10, -.10, 1), 1))
        if both:
            M = J["LeftArm"]; pistol(c, "_" + n, B.axes((.20, -.75, -.62), (.1, -.6, .8), M @ V((0, 0, -1.10))) @ Matrix.Scale(.72, 4) @ T(-F.HAND))
        return s
    OUTD = os.path.join(A, "cutlass")
    def export():
        import json
        sc = bpy.data.scenes.new("export"); bpy.context.window.scene = sc; obs = []; r = lambda v: [round(c, 4) for c in v]
        def pbr(name, image=None):
            m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = True; b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = 1
            if image: q = m.node_tree.nodes.new("ShaderNodeTexImage"); q.image = image; m.node_tree.links.new(q.outputs[0], b.inputs["Base Color"])
            else: b.inputs["Base Color"].default_value = (*B.lin(B.INK), 1)
            return m
        im.name = "Cutlass_Hilt_Color"; bim.name = "Cutlass_Blade_Color"; dark = pbr("InkExport")
        for i in (im, bim): i.filepath_raw = os.path.join(OUTD, "textures", i.name + ".png"); i.file_format = "PNG"; i.save()
        for (me, s), m in zip(parts, (pbr("Cutlass_Hilt_Export", im), pbr("Cutlass_Blade_Export", bim))):
            for q, k in ((me, m), (s, dark)): c = q.copy(); c.materials.clear(); c.materials.append(k); obs.append(B.obj(q.name + "_glb", c, sc.collection))
        [o.select_set(True) for o in obs]; bpy.ops.export_scene.gltf(filepath=os.path.join(OUTD, "export", "Cutlass.glb"), export_format="GLB", use_selection=True, use_active_scene=True, export_animations=False)
        json.dump(dict(space="Blender axes, 1 unit = 1 stud, +X tip, -Z cutting edge. In glTF (Y up) a point (x, y, z) becomes (x, z, -y).", grip=[0, 0, 0], trail_base=r((.70, 0, -.17)), trail_tip=r((TIP[0], 0, TIP[1])), hand="grip lies across the front of the fist, 0.17 beyond the end of the arm"), open(os.path.join(OUTD, "export", "attachments.json"), "w"), indent=1)
    def check():
        old = set(bpy.data.objects); s = B.new_scene("check", paper, (-.45, -.75, .8)); bpy.context.window.scene = s; bpy.ops.import_scene.gltf(filepath=os.path.join(OUTD, "export", "Cutlass.glb"))
        for o in sorted(set(bpy.data.objects) - old, key=lambda o: o.name):
            if o.type != "MESH": continue
            o.data.calc_loop_triangles(); im2 = [x.image for m in o.data.materials for x in m.node_tree.nodes if x.type == "TEX_IMAGE"]; print("GLB", o.name, len(o.data.loop_triangles), [round(d, 3) for d in o.dimensions], [round(v, 3) for v in o.matrix_world.translation], [tuple(i.size) for i in im2])
            o.data.materials.clear(); o.data.materials.append(B.toon("c", im2[0], shade=(1, 1, 1)) if im2 else ink); o.visible_shadow = False
        B.camera(s, "C", (-4.0, 9, 3.4), (1.30, 0, .10), ortho=4.35); shot(s, "exported_other_side", 1600, 950)
    for j in jobs:
        if j == "export": export()
        if j == "check": check()
        if j == "side": s = studio(j); B.camera(s, "C", (1.36, -12, .1), (1.36, 0, .13), ortho=4.5); shot(s, "side", 1900, 800)
        if j == "angle": s = studio(j); B.camera(s, "C", (-4.0, -9, 4.2), (1.30, 0, .10), ortho=4.35); shot(s, "angle", 1600, 950)
        if j == "hilt": s = studio(j); B.camera(s, "C", (-5.5, -9, 2.5), (.02, 0, -.06), ortho=1.75); shot(s, "hilt", 1300, 950)
        if j == "hero": s = pirate(j, (-.55, -.75, .8)); B.camera(s, "C", (-3.2, -15.5, 4.5), (-.75, -.3, 3.65), lens=54); shot(s, "hero", 1300, 1100)
        if j == "back": s = pirate(j, (-.5, .7, .8)); B.camera(s, "C", (.6, 12, 5.8), (-.7, -2, 3.7), lens=34); shot(s, "back", 1280, 800)
        if j == "scale":
            s = B.new_scene(j, sky, (-.45, -.75, .8)); B.obj("Sand" + j, SAND, s.collection); B.place_r6(rig, s.collection, "_S", {}); cutlass(s.collection, "_S", T((3.0, 0, .70)) @ Matrix.Rotation(-TAU/4, 4, "Y")); pistol(s.collection, "_S", T((4.1, 0, 1.4)) @ Matrix.Scale(.72, 4)); B.camera(s, "C", (2.1, -26, 3.0), (2.1, 0, 2.6), ortho=9.1); shot(s, "scale", 1500, 1000)
main(sys.argv[-1].split(","))

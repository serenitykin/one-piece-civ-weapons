"""Pirate dagger, CONCEPT, version 2: a plain sailor's knife. Original design in the style of the flintlock and cutlass; shares their cel code and colours.
blender -b --factory-startup -P dagger.py -- <job,job>     jobs: side angle hilt hero scale export check
1 unit = 1 stud. +X tip, -Z cutting edge, origin in the middle of the grip."""
import bpy, sys, os, math, tempfile
import numpy as np
from mathutils import Vector as V, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "assets"))
sys.path.insert(0, os.path.join(A, "flintlock", "source"))
import flintlock as F
B = F.B; B.INKW = .015; TAU, T = math.tau, Matrix.Translation
SPINE = [(.36, .165), (.80, .172), (1.38, .165)]; CLIP = [(1.38, .165), (1.52, .092), (1.72, .020), (1.96, -.035)]      # straight back, clipped point
EDGE = [(.36, -.185), (.70, -.205), (1.10, -.205), (1.45, -.175), (1.72, -.120), (1.95, -.048)]; TIP = (2.0, -.042)

def blade_image():
    """across: 0 = edge, 1 = back. Bright ground edge, pale body, darker back, two glints"""
    w, h = 4096, 1024; yy, xx = np.mgrid[0:h, 0:w]; U, W = (xx + .5) / w, (yy + .5) / h; I = np.zeros((h, w, 3), np.float32)
    I[:] = (188, 201, 222); I[W > .74] = (142, 157, 188); I[W < .33] = (240, 246, 252); I[np.abs(W - .33) < .012] = (120, 134, 166)
    for c, k in ((.42, .028), (.49, .010)): I[(np.abs(U - c - (W - .5) * .13) < k) & (W > .35) & (W < .97)] = (246, 250, 255)
    I[(U < .13 - .07 * W) & (W > .345)] = (142, 157, 188)      # shadow of the guard
    out = I.reshape(512, 2, 2048, 2, 3).mean((1, 3)) / 255; im = bpy.data.images.new("Dagger_Blade", 2048, 512, alpha=False)
    im.pixels.foreach_set(np.concatenate([out, np.ones((512, 2048, 1), np.float32)], -1).astype(np.float32).ravel()); im.pack(); return im

def blade():
    m = B.Mesh(); s = np.array(B.smooth(SPINE, 6)[:-1] + B.smooth(CLIP, 5)); e = np.array(B.smooth(EDGE, 8)); n = len(s); N = 7; W = (0, .33, .74, 1, 1, .74, .33, 0)
    q = np.linspace(0, len(e) - 1, n); e = np.stack([np.interp(q, np.arange(len(e)), e[:, k]) for k in (0, 1)], 1)
    for i in range(n):
        a, b = e[i], s[i]; k = min(1, .15 + np.linalg.norm(b - a) / .36); at = lambda w, y: V(((a + (b - a) * w)[0], y * k, (a + (b - a) * w)[1]))
        m.v += [at(0, 0), at(.33, .050), at(.74, .050), at(1, .036), at(1, -.036), at(.74, -.050), at(.33, -.050)]
    uv = lambda i, j: (.004 + .992 * i / n, .004 + .992 * W[j])
    for i in range(n - 1):
        for j in range(N): k = (j + 1) % N; m.face((i*N + j, i*N + k, i*N + N + k, i*N + N + j), [uv(i, j), uv(i, j+1), uv(i+1, j+1), uv(i+1, j)] if j != 3 else [(.3, .9)] * 4, False, True)
    t = len(m.v); m.v.append(V((TIP[0], 0, TIP[1])))
    for j in range(N): m.face(((n-1)*N + j, (n-1)*N + (j+1) % N, t), [uv(n-1, j), uv(n-1, j+1), (.996, .004 + .992 * (W[j] + W[j+1]) / 2)], False, True)
    m.face(tuple(range(N - 1, -1, -1)), [(.05, .5)] * N, False, False); return m

def hilt():
    b = F.Gun(); S = B.smooth
    # handle: flat wooden sides with a wide chamfer, swelling towards a hooked butt; built in slices so the hollow underside stays true
    top = S([(.25, .120), (.02, .108), (-.24, .128), (-.44, .165), (-.52, .140)], 5); low = S([(.25, -.128), (.10, -.142), (-.08, -.120), (-.30, -.130), (-.45, -.195), (-.585, -.250)], 4)
    q = np.linspace(0, 1, 18); on = lambda c: [np.interp(q, np.linspace(0, 1, len(c)), [p[k] for p in c]) for k in (0, 1)]; (tx, tz), (lx, lz) = on(top), on(low); rings = []
    for i in range(18):
        at = lambda w, y: V((lx[i] + (tx[i] - lx[i]) * w, y, lz[i] + (tz[i] - lz[i]) * w)); h = .098 * (1 if i < 17 else .72)
        rings.append([at(w, y * h) for w, y in ((0, -.62), (.15, -1), (.85, -1), (1, -.62), (1, .62), (.85, 1), (.15, 1), (0, .62))])
    b.skin(rings, "wood", None, False)
    for x, z in ((-.455, -.030), (-.215, .0)): b.plate(F.round_(x, z, .036, 12), -.114, .114, "brass", .010)      # rivets right through
    for i in range(3): x = .055 + i * .062; b.sweep([(x - .031, -.006, .124, .100), (x - .017, -.006, .146, .122), (x + .017, -.006, .146, .122), (x + .031, -.006, .124, .100)], "rope", 20, 3.2)
    # guard: one flat iron bar, cut square, turned a little towards the point below
    b.plate([(.245, .285), (.345, .285), (.365, .0), (.425, -.330), (.315, -.330), (.245, -.150)], -.098, .098, "steel", .022)
    return b

def report(me):
    e = {}
    for p in me.polygons:
        for k in p.edge_keys: e[k] = e.get(k, 0) + 1
    import bmesh; bm = bmesh.new(); bm.from_mesh(me); left = set(bm.verts); bad = 0; me.calc_loop_triangles()
    while left:
        st = [left.pop()]; isl = set(st)
        while st:
            for ed in st.pop().link_edges:
                for v in ed.verts:
                    if v in left: left.discard(v); isl.add(v); st.append(v)
        c = sum((v.co for v in isl), V()) / len(isl); fs = {f for v in isl for f in v.link_faces}
        bad += sum((f.verts[0].co - c).dot((f.verts[i].co - c).cross(f.verts[i+1].co - c)) for f in fs for i in range(1, len(f.verts) - 1)) < 0
    print("REPORT", me.name, "tris", len(me.loop_triangles), "open", sum(c != 2 for c in e.values()), "inside-out", bad, "size", [round(max(v.co[i] for v in me.vertices) - min(v.co[i] for v in me.vertices), 2) for i in range(3)])

def main(jobs):
    bpy.ops.wm.read_factory_settings(use_empty=True); ink = B.ink_mat(); B.ROOT = tempfile.mkdtemp(); im = F.paint(); B.ROOT = os.path.normpath(os.path.join(HERE, "..")); sh = (.76, .74, .88); bim = blade_image(); OUTD = os.path.join(A, "dagger")
    parts = [hilt().make("Dagger_Hilt", (B.toon("Hilt", im, shade=sh), ink), V()), blade().make("Dagger_Blade", (B.toon("Blade", bim, shade=sh), ink), V())]
    [report(p[0]) for p in parts]; rig = B.load_r6(ink); paper = (236, 214, 176); sky = (149, 196, 238)
    SAND = bpy.data.meshes.new("Sand"); SAND.from_pydata([(-900, -900, 0), (900, -900, 0), (900, 900, 0), (-900, 900, 0)], [], [(0, 1, 2, 3)]); SAND.materials.append(B.toon("Sand", color=(232, 205, 165)))
    def dagger(c, tag, M, shadow=True):
        for me, s in parts: o = B.obj(me.name + tag, me, c, None, M); o.visible_shadow = shadow; B.obj(me.name + tag + "_Ink", s, c, o).visible_shadow = False
    def shot(s, name, w, h):
        bpy.context.window.scene = s; r = s.render; r.resolution_x, r.resolution_y = w, h; r.image_settings.file_format = "JPEG"; r.image_settings.quality = 93; r.filepath = B.OUT("renders", name + ".jpg"); bpy.ops.render.render(write_still=True)
    def studio(n): s = B.new_scene(n, paper, (-.45, -.75, .8)); dagger(s.collection, "_" + n, Matrix(), False); return s
    def cutlass(s, M):      # the approved one, from its game file
        old = set(bpy.data.objects); bpy.context.window.scene = s; bpy.ops.import_scene.gltf(filepath=os.path.join(A, "cutlass", "export", "Cutlass.glb"))
        for o in set(bpy.data.objects) - old:
            if o.type != "MESH": continue
            t = [x.image for m in o.data.materials for x in m.node_tree.nodes if x.type == "TEX_IMAGE"]; o.data.materials.clear(); o.data.materials.append(B.toon("c", t[0], shade=sh) if t else ink); o.visible_shadow = bool(t); o.matrix_world = M @ o.matrix_world
    def export():
        import json
        sc = bpy.data.scenes.new("export"); bpy.context.window.scene = sc; obs = []; v3 = lambda v: [round(c, 4) for c in v]
        def pbr(name, image=None):
            m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = True; b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = 1
            if image: q = m.node_tree.nodes.new("ShaderNodeTexImage"); q.image = image; m.node_tree.links.new(q.outputs[0], b.inputs["Base Color"])
            else: b.inputs["Base Color"].default_value = (*B.lin(B.INK), 1)
            return m
        im.name = "Dagger_Hilt_Color"; bim.name = "Dagger_Blade_Color"; dark = pbr("InkExport")
        for i in (im, bim): i.filepath_raw = os.path.join(OUTD, "textures", i.name + ".png"); i.file_format = "PNG"; i.save()
        for (me, s), m in zip(parts, (pbr("Dagger_Hilt_Export", im), pbr("Dagger_Blade_Export", bim))):
            for q, k in ((me, m), (s, dark)): c = q.copy(); c.materials.clear(); c.materials.append(k); obs.append(B.obj(q.name + "_glb", c, sc.collection))
        [o.select_set(True) for o in obs]; bpy.ops.export_scene.gltf(filepath=os.path.join(OUTD, "export", "Dagger.glb"), export_format="GLB", use_selection=True, use_active_scene=True, export_animations=False)
        json.dump(dict(space="Blender axes, 1 unit = 1 stud, +X tip, -Z cutting edge. In glTF (Y up) a point (x, y, z) becomes (x, z, -y).", grip=[0, 0, 0], tip=v3((TIP[0], 0, TIP[1]))), open(os.path.join(OUTD, "export", "attachments.json"), "w"), indent=1)
    def check():
        old = set(bpy.data.objects); s = B.new_scene("check", paper, (-.45, -.75, .8)); bpy.context.window.scene = s; bpy.ops.import_scene.gltf(filepath=os.path.join(OUTD, "export", "Dagger.glb"))
        for o in sorted(set(bpy.data.objects) - old, key=lambda o: o.name):
            if o.type != "MESH": continue
            o.data.calc_loop_triangles(); t = [x.image for m in o.data.materials for x in m.node_tree.nodes if x.type == "TEX_IMAGE"]; print("GLB", o.name, len(o.data.loop_triangles), [round(d, 3) for d in o.dimensions], [tuple(i.size) for i in t])
            o.data.materials.clear(); o.data.materials.append(B.toon("c", t[0], shade=(1, 1, 1)) if t else ink); o.visible_shadow = False
        B.camera(s, "C", (-3.0, 9, 3.4), (.70, 0, .0), ortho=2.8); shot(s, "exported_other_side", 1600, 950)
    for j in jobs:
        if j == "export": export()
        if j == "check": check()
        if j == "side": s = studio(j); B.camera(s, "C", (.70, -12, -.02), (.70, 0, -.02), ortho=3.0); shot(s, j, 1900, 800)
        if j == "angle": s = studio(j); B.camera(s, "C", (-4.0, -9, 4.2), (.66, 0, -.02), ortho=2.75); shot(s, j, 1600, 950)
        if j == "hilt": s = studio(j); B.camera(s, "C", (3.5, -9, 2.5), (.02, 0, -.02), ortho=1.5); shot(s, j, 1300, 950)
        if j == "hero":
            s = B.new_scene(j, sky, (-.55, -.75, .8)); c = s.collection; B.obj("Sand" + j, SAND, c)
            J = B.place_r6(rig, c, "_" + j, dict(RightArm=(-.90, -.42, -.12), LeftArm=(.45, .30, -.9), RightLeg=(-.20, -.30, -1), LeftLeg=(.24, .3, -1)))
            M = J["RightArm"]; d = (M.to_3x3() @ V((0, 0, -1))).normalized(); x = V((-.05, -.25, .96)).normalized(); z = -B.perp(d, x).normalized()
            dagger(c, "_" + j, B.axes(x, z, M @ V((0, 0, -1.12)))); B.camera(s, "C", (-3.6, -14.5, 4.6), (-.75, -.3, 3.15), lens=56); shot(s, j, 1300, 1100)
        if j == "scale":
            s = B.new_scene(j, sky, (-.45, -.75, .8)); c = s.collection; B.obj("Sand" + j, SAND, c); B.place_r6(rig, c, "_S", {}); up = Matrix.Rotation(-TAU/4, 4, "Y")
            dagger(c, "_S", T((2.5, 0, 1.45)) @ up); cutlass(s, T((4.0, 0, .75)) @ up); B.camera(s, "C", (1.6, -26, 3.0), (1.6, 0, 2.6), ortho=8.6); shot(s, j, 1500, 1000)
main(sys.argv[-1].split(","))

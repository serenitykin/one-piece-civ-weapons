"""Basic starter weapons: a katana and a flintlock pistol. Generic designs in one shared material set.
blender -b --factory-startup -P basic.py                       builds textures, .blend, .glb files, report.json
blender -b BasicWeapons.blend -P basic.py -- <job,job>         jobs: scale close carry held aim fire check
Katana space: origin = grip centre, +Z tip, +X edge. Flintlock space: origin = grip centre, +X muzzle, +Z up, -Y lock side (right)."""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as B
TAU = math.tau; T = Matrix.Translation; V = Vector
WALNUT, IRON, TAN, BRASS, STEEL, FLINT = (128, 80, 56), (92, 98, 118), (228, 198, 148), (226, 172, 84), (176, 186, 204), (70, 66, 82)
KAT = dict(name="Katana", L=3.35, w=.25, tip=.38, guard="oval", hamon="calm", steel=(206, 216, 228), flat=(150, 164, 186), temper=(248, 250, 253),
           cloth=(82, 62, 60), skin=TAN, metal=IRON, collar=BRASS, sheath=(112, 70, 52), mark=IRON, cord=TAN)
# turning angles about each part's own pivot, degrees, + = towards the muzzle
HAMMER, FRIZZEN, TRIGGER = V((.27, -.18, .335)), V((.64, -.18, .405)), V((.27, 0, .20))
COCKED, FIRED, OPEN, PULL = -20, 36, 66, -16

class Gun(B.Mesh):
    def ring(s, C, d, ry, rz, n, p): a = V((0, 1, 0)); b = d.cross(a); return [C + a * y + b * z for y, z in B.oval(ry, rz, n, p)]
    def sweep(s, path, name=None, n=18, p=2.6, wood=False, smooth=True, k=4, side=0.0):
        """rounded bar along (x, z, half height, half width) points in the pistol's side plane"""
        q = B.smooth(path, k) if k > 1 else path; o = len(s.v); C = [V((a, side, b)) for a, b, *_ in q]; v0, v1 = B.band(0); m = len(q)
        for i, c in enumerate(q): s.v += s.ring(C[i], (C[min(i+1, m-1)] - C[max(i-1, 0)]).normalized(), c[3], c[2], n, p)
        uv = (lambda j, i: (.004 + .992 * j / (m - 1), v0 + (v1 - v0) * i / n)) if wood else (lambda j, i: B.cell(name, 0, 0))
        for j in range(m - 1):
            for i in range(n): r = (i + 1) % n; s.face((o+j*n+i, o+j*n+r, o+(j+1)*n+r, o+(j+1)*n+i), (uv(j, i), uv(j, i+1), uv(j+1, i+1), uv(j+1, i)), smooth, True)
        s.face(tuple(o + i for i in range(n-1, -1, -1)), [uv(0, i) for i in range(n)], False, True); s.face(tuple(o + (m-1)*n + i for i in range(n)), [uv(m-1, i) for i in range(n)], False, True)
    def plate(s, name, pts, y0, y1):
        """flat piece cut from a side-view outline"""
        if sum(a[0]*b[1] - b[0]*a[1] for a, b in zip(pts, pts[1:] + pts[:1])) < 0: pts = pts[::-1]
        o, n = len(s.v), len(pts); s.v += [V((x, y0, z)) for x, z in pts] + [V((x, y1, z)) for x, z in pts]; c = B.cell(name, 0, 0)
        s.face(tuple(o + i for i in range(n)), [c]*n, False, True); s.face(tuple(o + n + i for i in range(n-1, -1, -1)), [c]*n, False, True)
        for i in range(n): k = (i+1) % n; s.face((o+i, o+n+i, o+n+k, o+k), [c]*4, False, True)
    def rod(s, name, x0, x1, z, r, n=16, bore=None, y=0):
        """cylinder along the barrel, with a real hole in the front if bore is given"""
        o = len(s.v); prof = [(x0, r), (x1, r)] + ([(x1, bore), (x1 - .30, bore)] if bore else []); c = B.cell(name, 0, 0); dk = B.cell("dark", 0, 0)
        for x, q in prof: s.v += [V((x, y + q * math.cos(TAU*i/n), z + q * math.sin(TAU*i/n))) for i in range(n)]
        for j in range(len(prof) - 1):
            for i in range(n): k = (i+1) % n; s.face((o+j*n+i, o+j*n+k, o+(j+1)*n+k, o+(j+1)*n+i), [dk if j == 2 else c]*4, j != 1, j < 2)
        e = len(prof) - 1; s.face(tuple(o + i for i in range(n-1, -1, -1)), [c]*n, False, True); s.face(tuple(o + e*n + i for i in range(n)), [dk if bore else c]*n, False, not bore)

def paint_gun():
    n = B.TEX * B.SS; img = np.zeros((n, n, 3), np.float32); A = img[:n // 4]; yy, xx = np.mgrid[0:n // 4, 0:n]; U, W = (xx + .5) / n, (yy + .5) / (n / 4); A[:] = WALNUT; dark = B.tone(WALNUT, .24)
    for at, a, b, w in ((.46, .10, .40, .016), (.54, .22, .60, .013), (.04, .10, .40, .016), (.95, .22, .60, .013), (.50, .70, .90, .010), (.0, .70, .90, .010)):      # a few bold grain lines, tapered like pen strokes
        t = np.clip((U - a) / (b - a), 0, 1); A[(np.abs((W - at - .02 * np.sin(U * 16) + .5) % 1 - .5) < w * np.sin(math.pi * t)) & (U > a) & (U < b)] = dark
    cols = dict(metal=IRON, metal2=STEEL, collar=BRASS, cap=BRASS, dark=(34, 30, 44), cord=TAN, fitting=FLINT, ink=B.INK); A = img[3 * n // 4:]
    for k, i in B.CELL.items(): A[:, i * n // 8:(i + 1) * n // 8] = cols[k]
    out = img.reshape(B.TEX, B.SS, B.TEX, B.SS, 3).mean((1, 3)) / 255; im = bpy.data.images.new("Flintlock_Color", B.TEX, B.TEX, alpha=False)
    im.pixels.foreach_set(np.concatenate([out, np.ones((B.TEX, B.TEX, 1), np.float32)], -1).astype(np.float32).ravel()); im.filepath_raw = B.OUT("textures", "Flintlock_Color.png"); im.file_format = "PNG"; im.save(); im.pack(); return im

def flintlock():
    """returns name -> (mesh builder, pivot)"""
    b = Gun()
    b.sweep([(-.20, -.335, .118, .106), (-.165, -.21, .108, .098), (-.085, -.04, .116, .102), (.05, .13, .135, .112), (.27, .26, .128, .118), (.60, .315, .100, .108), (1.05, .325, .086, .100), (1.66, .325, .080, .094)], wood=True)
    b.sweep([(-.250, -.495, .070, .062), (-.243, -.470, .115, .104), (-.225, -.415, .138, .124), (-.20, -.335, .132, .120)], "cap", k=1)            # brass butt
    b.rod("metal", .26, .74, .435, .112, 8); b.rod("metal", .70, 1.80, .435, .088, 16); b.rod("metal", 1.76, 1.90, .435, .112, 16, bore=.058)
    b.rod("metal", 1.70, 1.725, .535, .020, 8)                                                                                         # front sight
    band = lambda x: b.sweep([(x, .375, .168, .118), (x + .08, .375, .168, .118)], "collar", k=1, p=3.2, n=20)
    band(.98); band(1.42)
    b.rod("cord", .80, 1.74, .238, .028, 8); b.rod("cap", 1.72, 1.79, .238, .038, 8)                                                       # ramrod
    b.plate("metal", [(.10, .27), (.16, .37), (.30, .41), (.62, .405), (.76, .36), (.72, .27), (.56, .235), (.22, .20)], -.142, -.09)     # lock plate
    b.plate("metal", [(.475, .380), (.49, .33), (.59, .33), (.615, .380)], -.235, -.12)                                                    # powder pan
    g = Gun(); path = B.smooth([(.05, .04), (.07, -.06), (.17, -.125), (.31, -.10), (.42, 0), (.47, .20)], 4); b.sweep([(x, z, .020, .036) for x, z in path], "collar", n=10, k=1)
    parts = {"Flintlock": (b, V())}
    disc = lambda q, name, X, Z, r, y0, y1: q.plate(name, [(X + r * math.cos(TAU*i/16), Z + r * math.sin(TAU*i/16)) for i in range(16)], y0, y1)
    h = Gun(); at = lambda pts: [(HAMMER.x + x, HAMMER.z + z, a, b) for x, z, a, b in pts]      # swan-neck hammer: disc, curved neck, two jaws, flint, thumb spur
    disc(h, "metal2", HAMMER.x, HAMMER.z, .066, -.205, -.152); disc(h, "collar", HAMMER.x, HAMMER.z, .030, -.220, -.200)
    h.sweep(at([(0, .02, .046, .024), (-.040, .09, .036, .024), (-.030, .155, .032, .025), (.02, .185, .024, .027), (.125, .190, .017, .027)]), "metal2", n=10, side=-.179)
    h.sweep(at([(-.03, .150, .026, .024), (-.045, .215, .024, .024), (-.085, .275, .020, .022), (-.125, .295, .010, .016)]), "metal2", n=10, side=-.179)
    h.sweep(at([(-.040, .215, .022, .024), (.02, .245, .019, .026), (.105, .246, .015, .027)]), "metal2", n=10, side=-.179)
    h.plate("fitting", [(HAMMER.x + x, HAMMER.z + z) for x, z in [(.02, .200), (.145, .203), (.178, .216), (.145, .232), (.02, .234)]], -.208, -.150); parts["Hammer"] = (h, HAMMER)
    f = Gun(); at2 = lambda pts: [(FRIZZEN.x + x, FRIZZEN.z + z, a, b) for x, z, a, b in pts]      # steel: pan cover and curved striking plate in one piece
    disc(f, "metal2", FRIZZEN.x, FRIZZEN.z, .040, -.215, -.145); f.sweep(at2([(.0, .0, .024, .040), (-.08, .0, .020, .044), (-.185, -.002, .016, .044)]), "metal2", n=10, side=-.180)
    f.sweep(at2([(-.085, .0, .022, .044), (-.098, .08, .020, .046), (-.092, .16, .018, .046), (-.060, .235, .013, .044)]), "metal2", n=10, side=-.180); parts["Frizzen"] = (f, FRIZZEN)
    t = Gun(); t.sweep([(.27, .22, .026, .024), (.265, .12, .024, .024), (.235, .03, .022, .024), (.25, -.03, .018, .024)], "metal2", n=8); parts["Trigger"] = (t, TRIGGER)
    return parts

def turn(deg): return Matrix.Rotation(math.radians(deg), 4, "Y")      # +X muzzle, so a positive turn about +Y tips the top forwards
def add_gun(G, col, tag, M, state=(COCKED, 0, 0)):
    root = None; out = {}
    for name, (me, sh, piv) in G.items():
        if name == "Flintlock": root = o = B.obj("Flintlock" + tag, me, col, None, M)
        else: o = B.obj("Flintlock_" + name + tag, me, col, root, T(piv) @ turn(dict(Hammer=state[0], Frizzen=state[1], Trigger=state[2])[name]))
        B.obj(o.name + "_Ink", sh, col, o).visible_shadow = False; o.visible_shadow = name == "Flintlock"; out[name] = o      # tiny lock parts cast ragged shadows
    B.empty("Flintlock" + tag + "_Grip", col, root); B.empty("Flintlock" + tag + "_Muzzle", col, root, (1.90, 0, .435)); B.empty("Flintlock" + tag + "_Pan", col, root, (.50, -.18, .40)); return out
def aim(f, up, loc): f = V(f).normalized(); return B.axes(f, B.perp(up, f), loc)

def make():
    bpy.ops.wm.read_factory_settings(use_empty=True); first = bpy.context.scene; ink = B.ink_mat(); rep = {}; shade = (.70, .70, .86)
    im = B.paint(KAT); mats = (B.toon("Katana_Cel", im, shade=shade), ink); K = dict(name="Katana", L=KAT["L"], w=KAT["w"], image=im); K["sword"] = B.sword_mesh(KAT).make("Katana", mats, V()); K["scabbard"] = B.scabbard_mesh(KAT).make("Katana_Scabbard", mats, B.P(B.MOUTH, 0, 0))
    ig = paint_gun(); mg = (B.toon("Flintlock_Cel", ig, shade=shade), ink); G = {n: (*m.make("Flintlock" if n == "Flintlock" else "Flintlock_" + n, mg, p), p) for n, (m, p) in flintlock().items()}
    for me, sh in [K["sword"], K["scabbard"]] + [g[:2] for g in G.values()]:
        me.calc_loop_triangles(); e = {}
        for p in me.polygons:
            for q in p.edge_keys: e[q] = e.get(q, 0) + 1
        rep[me.name] = dict(triangles=len(me.loop_triangles), ink=sum(len(p.vertices) - 2 for p in sh.polygons), open_edges=sum(c != 2 for c in e.values()), size=[round(max(v.co[i] for v in me.vertices) - min(v.co[i] for v in me.vertices), 3) for i in range(3)])
    tree = lambda me, M: BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); st = tree(K["scabbard"][0], T(B.P(B.MOUTH, 0, 0))); C = T((-B.R, 0, 0)); full = (KAT["L"] + .25) / B.R
    rep["katana_draw_contacts"] = sum(len(st.overlap(tree(K["sword"][0], C @ Matrix.Rotation(full * i / 60, 4, "Y") @ C.inverted()))) for i in range(61))
    body = tree(G["Flintlock"][0], T((0, 0, 0))); ham = lambda a: tree(G["Hammer"][0], T(HAMMER) @ turn(a)); fri = lambda a: tree(G["Frizzen"][0], T(FRIZZEN) @ turn(a))
    rep["hammer_hits_body"] = sum(len(ham(COCKED + (FIRED - COCKED) * i / 20).overlap(body)) > 0 for i in range(21)); rep["hammer_hits_frizzen_cocked"] = len(ham(COCKED).overlap(fri(0))); rep["hammer_hits_frizzen_fired"] = len(ham(FIRED).overlap(fri(OPEN)))
    rep["hammer_first_touches_frizzen_at"] = next((round(COCKED + (FIRED - COCKED) * i / 60, 1) for i in range(61) if ham(COCKED + (FIRED - COCKED) * i / 60).overlap(fri(0))), None)
    SKY, SAND, SUN = (149, 196, 238), (232, 205, 165), (-.45, -.75, .8); fl = bpy.data.meshes.new("Sand"); fl.from_pydata([(-900, -900, 0), (900, -900, 0), (900, 900, 0), (-900, 900, 0)], [], [(0, 1, 2, 3)]); fl.materials.append(B.toon("Sand", color=SAND)); rig = B.load_r6(ink)
    def scene(n, sun=SUN): s = B.new_scene(n, SKY, sun); B.obj("Sand", fl, s.collection); return s, s.collection
    s, c = scene("1 Scale"); B.place_r6(rig, c, "", {}); up = lambda x: B.axes((-1, 0, 0), (0, 0, 1), (x, 0, .85)); B.add_sword(K, c, "", up(2.7)); B.add_scabbard(K, c, "", up(3.5) @ T(B.P(B.MOUTH, 0, 0))); add_gun(G, c, "", T((4.9, 0, 2.5))); B.camera(s, "Front", (2.3, -26, 3.3), (2.3, 0, 2.6), ortho=9.8)
    s, c = scene("2 Held"); J = B.place_r6(rig, c, "_Held", dict(RightArm=(-.45, -.80, -.30), LeftArm=(.80, -.55, .02), RightLeg=(-.20, -.10, -1), LeftLeg=(.20, 0, -1)))
    A = J["RightArm"]; d = A.to_3x3() @ V((0, 0, -1)); B.add_sword(K, c, "_Held", B.axes((-1, -.35, -.2), B.perp((-.62, -.15, 1), d), A @ V((0, 0, -1)))); A = J["LeftArm"]; d = A.to_3x3() @ V((0, 0, -1)); add_gun(G, c, "_Held", aim(d, (0, 0, 1), A @ V((0, 0, -1.17)))); carry(K, None, c, "_Held", J["Torso"]); B.camera(s, "Hero", (1.6, -15, 4.7), (.35, 0, 3.35), lens=48)
    s, c = scene("3 Aim", (-.75, -.35, .8)); J = B.place_r6(rig, c, "_Aim", dict(RightArm=(-.05, -1, .02), RightLeg=(-.1, -.28, -1), LeftLeg=(.1, .22, -1))); A = J["RightArm"]; d = A.to_3x3() @ V((0, 0, -1)); add_gun(G, c, "_Aim", aim(d, (0, 0, 1), A @ V((0, 0, -1.17)))); B.camera(s, "Side", (-13, -5.5, 4.6), (-.6, -1.1, 3.1), lens=50)
    s, c = scene("4 Carried"); J = B.place_r6(rig, c, "_Carry", {}); carry(K, G, c, "_Carry", J["Torso"]); B.camera(s, "Front", (3.2, -12, 4.6), (0, 0, 2.9), lens=52)
    s, c = scene("5 Fire"); s.frame_start, s.frame_end = 1, 60; s.render.fps = 24; o = add_gun(G, c, "_Fire", T((0, 0, 2.4))); B.camera(s, "Side", (.8, -12, 3.2), (.8, 0, 2.62), ortho=3.3)
    def key(ob, base, frames):
        for f, a in frames: ob.rotation_euler = (0, math.radians(a), 0); ob.keyframe_insert("rotation_euler", index=1, frame=f)
    key(o["Trigger"], 0, ((1, 0), (10, 0), (13, PULL), (22, PULL), (28, 0))); key(o["Hammer"], 0, ((1, COCKED), (13, COCKED), (16, FIRED), (40, FIRED), (50, COCKED), (60, COCKED))); key(o["Frizzen"], 0, ((1, 0), (13, 0), (15.25, OPEN), (50, OPEN), (56, 0))); key(o["Flintlock"], 0, ((1, 0), (16, 0), (18, -14), (30, 0), (60, 0)))
    bpy.context.window.scene = s; clash = []
    for i in range(0, 59 * 4 + 1):      # every quarter frame of the real animation
        s.frame_set(1 + i // 4, subframe=i % 4 / 4); w = {n: tree(G[n][0], o[n].matrix_world) for n in ("Flintlock", "Hammer", "Frizzen")}
        for a, b in (("Hammer", "Frizzen"), ("Hammer", "Flintlock")):
            if w[a].overlap(w[b]): clash.append((a, b, 1 + i / 4))
    rep["fire_animation_clashes"] = clash
    bpy.context.preferences.filepaths.save_version = 0; bpy.data.scenes.remove(first); [q.frame_set(1) for q in bpy.data.scenes]; export(K, G); bpy.ops.wm.save_as_mainfile(filepath=B.OUT("BasicWeapons.blend"), compress=True); json.dump(rep, open(B.OUT("export", "report.json"), "w"), indent=1)
    for k, r in rep.items(): print("REPORT", k, r)

def carry(K, G, col, tag, torso):
    z = V((.55, 0, -1)).normalized(); M = torso @ B.axes(V((-1, 0, -.55)), z, V((-.62, .605, .92))); B.add_scabbard(K, col, tag + "Back", M)
    if G: B.add_sword(K, col, tag + "Back", M @ T(-B.P(B.MOUTH, 0, 0))); add_gun(G, col, tag + "Belt", torso @ aim((.62, 0, -.80), (.8, 0, .62), (-.42, -.5 - .125, -.34)), (0, 0, 0))

def export(K, G):
    """one .glb per weapon; every moving part is its own mesh with its origin on its pivot"""
    sc = bpy.data.scenes.new("export"); bpy.context.window.scene = sc; r = lambda v: [round(c, 4) for c in v]
    def pbr(name, image=None):
        m = bpy.data.materials.new(name); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = 1; b.inputs["Metallic"].default_value = 0; m.use_backface_culling = True
        if image: t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = image; m.node_tree.links.new(t.outputs[0], b.inputs["Base Color"])
        else: b.inputs["Base Color"].default_value = (*B.lin(B.INK), 1)
        return m
    im = pbr("InkExport")
    for file, image, items in (("Katana", K["image"], [(*K["sword"], V()), (*K["scabbard"], V((1.5, 0, 0)))]), ("Flintlock", bpy.data.images["Flintlock_Color"], list(G.values()))):
        mt = pbr(file + "_Export", image); obs = []
        for me, sh, loc in items:
            for q, m in ((me, mt), (sh, im)): c = q.copy(); c.materials.clear(); c.materials.append(m); o = B.obj("x", c, sc.collection); o.name = q.name + "_glb"; o.location = loc; obs.append(o)
        bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in obs]; bpy.ops.export_scene.gltf(filepath=B.OUT("export", file + ".glb"), export_format="GLB", use_selection=True, use_active_scene=True, export_animations=False); [bpy.data.objects.remove(o) for o in obs]
    P, M = B.P, B.MOUTH
    json.dump(dict(space="Blender axes, 1 unit = 1 stud. In glTF (Y up) a point (x, y, z) becomes (x, z, -y).",
        Katana=dict(axes="+Z tip, +X cutting edge, origin = grip centre", trail_base=r(P(M + .3, 0, 0)), trail_tip=r(P(M + KAT["L"], -KAT["w"] / 2, 0)), scabbard_mouth_in_sword_space=r(P(M, 0, 0)), belt_in_scabbard_space=r(P(M + .6, 0, 0) - P(M, 0, 0)), draw_centre=[-B.R, 0, 0], draw_axis=[0, 1, 0], draw_degrees=round(math.degrees((KAT["L"] + .25) / B.R), 2)),
        Flintlock=dict(axes="+X muzzle, +Z up, -Y lock side, origin = grip centre", muzzle=[1.90, 0, .435], pan=[.50, -.18, .40], turn_axis=[0, 1, 0], Hammer=dict(pivot=r(HAMMER), cocked=COCKED, fired=FIRED), Frizzen=dict(pivot=r(FRIZZEN), closed=0, open=OPEN), Trigger=dict(pivot=r(TRIGGER), rest=0, pulled=PULL))), open(B.OUT("export", "attachments.json"), "w"), indent=1)
    bpy.context.window.scene = bpy.data.scenes["1 Scale"]; bpy.data.scenes.remove(sc)

def render(job):
    def use(n): q = bpy.data.scenes[n]; bpy.context.window.scene = q; return q
    def shot(q, name, w, h): r = q.render; r.resolution_x, r.resolution_y = w, h; r.image_settings.file_format = "JPEG"; r.image_settings.quality = 93; r.filepath = B.OUT("renders", name + ".jpg"); bpy.ops.render.render(write_still=True)
    if job == "scale": shot(use("1 Scale"), "scale", 1600, 1000)
    elif job == "close":
        q = use("1 Scale"); B.camera(q, "C", (3.2, -9, 4.4), (5.6, 0, 2.62), ortho=3.1); shot(q, "close_flintlock", 1200, 800); B.camera(q, "D", (7.5, 9, 4.6), (5.6, 0, 2.62), ortho=3.1); shot(q, "close_flintlock_left", 1200, 800); B.camera(q, "E", (1.2, -8, 4.0), (3.1, 0, 1.6), ortho=2.3); shot(q, "close_katana", 900, 900)
    elif job == "held": shot(use("2 Held"), "held", 1500, 1100)
    elif job == "aim": q = use("3 Aim"); shot(q, "aim", 1300, 1000); B.camera(q, "Player", (-2.6, 12.0, 6.6), (-.6, -3, 3.3), lens=25.7); shot(q, "aim_player_camera", 1280, 720)
    elif job == "carry": q = use("4 Carried"); shot(q, "carried_front", 1000, 1000); q.objects["4 Carried Sun"].rotation_euler = V((-.45, .75, .8)).to_track_quat("Z", "Y").to_euler(); B.camera(q, "B", (-3.4, 12, 5), (0, 0, 2.95), lens=52); shot(q, "carried_back", 1000, 1000)
    elif job == "fire":
        q = use("5 Fire")
        for f in (1, 15, 18): q.frame_set(f); shot(q, f"fire_{f:02d}", 900, 640)
    elif job == "check":
        for n in ("Katana", "Flintlock"):
            old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=B.OUT("export", n + ".glb"))
            for o in sorted(set(bpy.data.objects) - old, key=lambda o: o.name):
                if o.type == "MESH": o.data.calc_loop_triangles(); print("GLB", o.name, len(o.data.loop_triangles), "size", [round(d, 3) for d in o.dimensions], "at", [round(v, 3) for v in o.location], "images", [tuple(x.image.size) for m in o.data.materials for x in m.node_tree.nodes if x.type == "TEX_IMAGE"])
if __name__ == "__main__": [render(j) for j in sys.argv[-1].split(",")] if "--" in sys.argv else make()

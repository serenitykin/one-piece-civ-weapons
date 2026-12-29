"""Three original katanas for a three-sword fighter. 1 unit = 1 stud.
blender -b --factory-startup -P build.py            builds textures, .blend, .glb files and report.json (then see render.py)
Sword space: origin = centre of the grip, +Z = towards the tip, +X = cutting edge.
Blade, collar and scabbard follow ONE circular arc, so turning a sword about the arc centre slides it out cleanly."""
import bpy, bmesh, math, os, json
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = lambda *p: os.path.join(ROOT, *p)
R, TAU = 15.0, math.tau
INK, INKW = (28, 24, 38), 0.014
DRAW = 1                       # sign of the turn about +Y that pulls a sword OUT of its scabbard
GRIP = 0.60                    # half length of the wrapped grip
GUARD0, GUARD1, MOUTH = 0.645, 0.695, 0.70
TEX, SS = 1024, 2

SWORDS = [
    dict(name="Gullwake", L=3.35, w=.25, tip=.36, guard="hex", hamon="wave",
         steel=(206, 220, 232), flat=(150, 172, 196), temper=(250, 253, 255), cloth=(44, 84, 140), skin=(250, 240, 214),
         metal=(244, 196, 84), collar=(244, 196, 84), sheath=(36, 62, 108), mark=(190, 232, 236), cord=(250, 240, 214)),
    dict(name="Sunsplinter", L=3.35, w=.25, tip=.36, guard="star", hamon="bolt",
         steel=(240, 226, 204), flat=(206, 180, 150), temper=(255, 250, 232), cloth=(232, 142, 52), skin=(74, 56, 66),
         metal=(92, 74, 88), collar=(244, 196, 84), sheath=(224, 132, 48), mark=(74, 56, 66), cord=(250, 226, 160)),
    dict(name="Kelpfang", L=3.35, w=.25, tip=.36, guard="moon", hamon="teeth",
         steel=(96, 118, 140), flat=(62, 78, 102), temper=(176, 226, 212), cloth=(42, 134, 126), skin=(222, 240, 226),
         metal=(190, 204, 214), collar=(190, 204, 214), sheath=(30, 92, 92), mark=(150, 220, 200), cord=(222, 240, 226)),
]
tone = lambda c, k: tuple(np.array(c) * np.array((1 - k, 1 - k * .95, 1 - k * .75)))

# ---------------------------------------------------------------- drawn textures
# rows from the bottom: blade | scabbard | wrap | eight solid cells
def band(row): return row * .25 + .004, row * .25 + .246
CELL = dict(metal=0, metal2=1, collar=2, cap=3, dark=4, cord=5, fitting=6, ink=7)
def cell(name, x, y):
    f = lambda t: min(1, max(0, t / 1.3 + .5))
    return CELL[name] * .125 + .006 + .113 * f(x), .756 + .238 * f(y)

def paint(S):
    """Clean anime colour: a few big flat shapes with crisp edges. No dots, scratches or gradients."""
    n = TEX * SS; img = np.zeros((n, n, 3), np.float32)
    def area(row):
        v0, v1 = band(row); y0 = row * n // 4; yy, xx = np.mgrid[y0:y0 + n // 4, 0:n]
        return img[y0:y0 + n // 4], (xx + .5) / n, ((yy + .5) / n - v0) / (v1 - v0)
    def put(a, mask, c): a[mask] = c
    A, U, V = area(0); s = U * S["L"]; A[:] = S["steel"]; put(A, V < .40, S["flat"])
    if S["hamon"] == "wave": h = .80 - .13 * np.abs(np.sin(s * 3.6)) ** .8
    elif S["hamon"] == "bolt": h = .66 + .18 * np.abs((s * 1.9 % 1) * 2 - 1)
    else: h = .66 + .18 * (s * 2.2 % 1)
    put(A, V > h, S["temper"]); put(A, np.abs(V - .40) < .022, tone(S["flat"], .45))
    for c, w in ((.34, .013), (.365, .004)): put(A, (np.abs(U - c - (V - .5) * .03) < w) & (V > .42), (255, 255, 255))      # one glint
    A, U, V = area(1); L = S["L"] + .14; s = U * L; A[:] = S["sheath"]
    put(A, (s > L - .62) & (s < L - .54), S["mark"]); put(A, (s > L - .48), S["mark"])                                     # painted end
    A, U, V = area(2); a = U * 2 * GRIP; A[:] = S["cloth"]; k = 2 * GRIP / 7
    d = np.abs((a / k) % 1 - .5) / .5 + np.abs((V * 2) % 1 - .5) / .30                                                    # seven diamonds a side
    put(A, d < .92, INK); put(A, d < .70, S["skin"])
    a0 = 3 * n // 4; A = img[a0:]; cols = dict(metal=S["metal"], metal2=S["metal"], collar=S["collar"], cap=S["metal"], dark=(44, 38, 54), cord=S["cord"], fitting=S["metal"], ink=INK)
    for k, i in CELL.items(): A[:, i * n // 8:(i + 1) * n // 8] = cols[k]
    out = img.reshape(TEX, SS, TEX, SS, 3).mean((1, 3)) / 255
    im = bpy.data.images.new(S["name"] + "_Color", TEX, TEX, alpha=False)
    im.pixels.foreach_set(np.concatenate([out, np.ones((TEX, TEX, 1), np.float32)], -1).astype(np.float32).ravel())
    im.filepath_raw = OUT("textures", S["name"] + "_Color.png"); im.file_format = "PNG"; im.save(); im.pack(); return im

# ---------------------------------------------------------------- materials
def toon(name, image=None, color=None, shade=(.56, .57, .78), face=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, K = nt.nodes.new, nt.links.new
    if image: c = N("ShaderNodeTexImage"); c.image = image; col = c.outputs[0]
    else: c = N("ShaderNodeRGB"); c.outputs[0].default_value = (*lin(color), 1); col = c.outputs[0]
    if face:      # the rig's own face picture: its dark pixels become ink on plain skin
        ti = N("ShaderNodeTexImage"); ti.image = face; bw = N("ShaderNodeRGBToBW"); lt = N("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = .1; fm = N("ShaderNodeMix"); fm.data_type = "RGBA"; fm.inputs[7].default_value = (*lin(INK), 1)
        K(ti.outputs[0], bw.inputs[0]); K(bw.outputs[0], lt.inputs[0]); K(lt.outputs[0], fm.inputs[0]); K(col, fm.inputs[6]); col = fm.outputs[2]
    df, sr, gt = N("ShaderNodeBsdfDiffuse"), N("ShaderNodeShaderToRGB"), N("ShaderNodeMath"); df.inputs[0].default_value = (1, 1, 1, 1)
    gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = .22
    mul = N("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1; mul.inputs[7].default_value = (*lin(np.array(shade) * 255), 1)
    mix = N("ShaderNodeMix"); mix.data_type = "RGBA"; em, out = N("ShaderNodeEmission"), N("ShaderNodeOutputMaterial")
    K(df.outputs[0], sr.inputs[0]); K(sr.outputs[0], gt.inputs[0]); K(col, mul.inputs[6]); K(gt.outputs[0], mix.inputs[0]); K(mul.outputs[2], mix.inputs[6]); K(col, mix.inputs[7]); K(mix.outputs[2], em.inputs[0]); K(em.outputs[0], out.inputs[0])
    if color: m.diffuse_color = (*lin(color), 1)
    return m
def lin(c): c = np.array(c) / 255; return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def ink_mat():
    m = bpy.data.materials.new("Ink"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); e, o = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    e.inputs[0].default_value = (*lin(INK), 1); nt.links.new(e.outputs[0], o.inputs[0]); m.use_backface_culling = True; m.diffuse_color = (*lin(INK), 1); return m

# ---------------------------------------------------------------- geometry
def P(s, u, y): a = s / R; return Vector((-R + (R + u) * math.cos(a), y, (R + u) * math.sin(a)))
def oval(hu, hy, n=20, p=2.4):
    f = lambda c: math.copysign(abs(c) ** (2 / p), c); return [(hu * f(math.cos(TAU * i / n)), hy * f(math.sin(TAU * i / n))) for i in range(n)]

def smooth(pts, k=3):
    """Catmull-Rom through the path points"""
    p = np.array([pts[0], *pts, pts[-1]], float); out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i-1:i+3]
        for t in np.arange(k) / k: out.append(tuple(.5 * (2*b + (c-a)*t + (2*a - 5*b + 4*c - d)*t*t + (3*b - a - 3*c + d)*t**3)))
    return out + [tuple(p[-1])]

class Mesh:
    def __init__(s): s.v, s.f, s.uv, s.smooth, s.inked = [], [], [], [], []
    def face(s, idx, uv, smooth, ink): s.f.append(idx); s.uv.append(uv); s.smooth.append(smooth); s.inked.append(ink)
    def loft(s, rings, uv, smooth=False, ink=True, caps=True, loop=False):
        """rings: list of (s, [(u, y)...]) running up the sword; uv(j, i, s, u, y) -> texture coordinate."""
        o = len(s.v); n = len(rings[0][1]); m = len(rings); s.v += [P(a, u, y) for a, r in rings for u, y in r]
        def co(j, i): a, r = rings[j % m]; return uv(j, i, a, *r[i % n])
        for j in range(m if loop else m - 1):
            for i in range(n):
                k, l = (i + 1) % n, (j + 1) % m; s.face((o + j*n + i, o + j*n + k, o + l*n + k, o + l*n + i), (co(j, i), co(j, i + 1), co(j + 1, i + 1), co(j + 1, i)), smooth, ink)
        if caps and not loop:
            s.face(tuple(o + i for i in range(n - 1, -1, -1)), [co(0, i) for i in range(n - 1, -1, -1)], False, ink)
            s.face(tuple(o + (m-1)*n + i for i in range(n)), [co(m - 1, i) for i in range(n)], False, ink)
    def solid(s, name, rings, **k): s.loft(rings, lambda j, i, a, u, y: cell(name, u, y + (a % .3)), **k)
    def tube(s, name, path, n=8, **k):
        """round rod through (s, u, y, radius) points"""
        o = len(s.v); pts = [P(*p[:3]) for p in path]
        for i, c in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); a = d.cross(Vector((0, 1, 0)) if abs(d.y) < .9 else Vector((1, 0, 0))).normalized(); b = d.cross(a)
            s.v += [c + (a * math.cos(TAU*q/n) + b * math.sin(TAU*q/n)) * path[i][3] for q in range(n)]
        uv = lambda j, q: cell(name, .3 * math.cos(TAU*q/n), j * .12 - .3)
        for j in range(len(pts) - 1):
            for q in range(n): r = (q + 1) % n; s.face((o+j*n+q, o+j*n+r, o+(j+1)*n+r, o+(j+1)*n+q), (uv(j, q), uv(j, q+1), uv(j+1, q+1), uv(j+1, q)), True, True)
        s.face(tuple(o + q for q in range(n - 1, -1, -1)), [uv(0, q) for q in range(n)], False, True); s.face(tuple(o + (len(pts)-1)*n + q for q in range(n)), [uv(len(pts)-1, q) for q in range(n)], False, True)
    def make(s, name, mats, origin):
        """Returns the coloured mesh and its separate inside-out ink shell."""
        me = bpy.data.meshes.new(name); me.from_pydata([v - origin for v in s.v], [], s.f); l = me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", [c for f in s.uv for q in f for c in q])
        me.polygons.foreach_set("use_smooth", s.smooth); me.update(); me.set_sharp_from_angle(angle=math.radians(50)); me.materials.append(mats[0])
        nn = [Vector() for _ in s.v]
        for f, k in zip(s.f, s.inked):
            if not k: continue
            a = Vector()
            for i in range(len(f)): a += s.v[f[i]].cross(s.v[f[(i + 1) % len(f)]])
            for i in f: nn[i] += a.normalized()
        used = sorted({i for f, k in zip(s.f, s.inked) if k for i in f}); mp = {i: j for j, i in enumerate(used)}
        sh = bpy.data.meshes.new(name + "_Ink"); sh.from_pydata([s.v[i] - origin + nn[i].normalized() * INKW for i in used], [], [tuple(mp[i] for i in f[::-1]) for f, k in zip(s.f, s.inked) if k]); sh.update(); sh.materials.append(mats[1])
        return me, sh

def sword_mesh(S):
    m = Mesh(); w, L = S["w"], S["L"]; B0 = MOUTH; h = w / 2
    v0, v1 = band(0); uv = lambda j, i, a, u, y: ((a - B0) / L, v0 + (v1 - v0) * (u + h) / w)
    def section(a, edge, t): r = -h + .40 * (edge + h); return (a, [(edge, 0), (r, .032 * t), (-h + .006, .022 * t), (-h, 0), (-h + .006, -.022 * t), (r, -.032 * t)])
    rings = [section(B0 - .04 + (L + .04 - S["tip"]) * i / 16, h, 1) for i in range(17)]
    for i in range(1, 13): q = i / 12 * .985; rings.append(section(B0 + L - S["tip"] * (1 - q), -h + w * (1 - q ** 1.9) ** .95, (1 - q) ** .5))
    m.loft(rings, uv, caps=False); n = len(m.v); m.v.append(P(B0 + L, -h, 0)); o = n - 6
    for i in range(6): k = (i + 1) % 6; m.face((o + i, o + k, n), ((.99, v1), (.99, (v0 + v1) / 2), (1, v0)), False, True)
    m.face(tuple(range(5, -1, -1)), [(0, v0)] * 6, False, False)
    m.solid("collar", [(B0 - .03, oval(h + .010, .040, p=5)), (B0 + .13, oval(h + .010, .040, p=5))])
    # small flat guard
    def plate(pts): k = lambda f: [(u * f, y * f) for u, y in pts]; m.solid("metal", [(GUARD0, k(.95)), (GUARD0 + .012, k(1)), (GUARD1 - .012, k(1)), (GUARD1, k(.95))])
    g = S["guard"]
    if g == "hex": plate([(.262 * f * math.cos(t), .225 * f * math.sin(t)) for i in range(6) for t, f in ((TAU * (i - .12) / 6, .97), (TAU * i / 6, 1.0), (TAU * (i + .12) / 6, .97))])
    elif g == "star": plate([(r * math.cos(TAU*i/8), r * .86 * math.sin(TAU*i/8)) for i in range(8) for r in ((.31 if i % 2 == 0 else .185),)])
    else:      # crescent, horns to the cutting edge side
        a = [(.255 * math.cos(math.radians(d)), .235 * math.sin(math.radians(d))) for d in range(50, 311, 13)]; b = [(.115 + .165 * math.cos(math.radians(d)), .205 * math.sin(math.radians(d))) for d in range(284, 75, -13)]
        plate(a + [(.13, -.12), (.13, .12)])
    n = 24; v0g, v1g = band(2); rr = [(-GRIP + 2 * GRIP * i / 10, oval(.098, .078, n, 2.2)) for i in range(11)]
    m.loft(rr, lambda j, i, a, u, y: (.003 + .994 * (a + GRIP) / (2 * GRIP), v0g + (v1g - v0g) * i / n), smooth=True)
    m.solid("cap", [(GRIP - .02, oval(.110, .090, n)), (GUARD0 + .004, oval(.110, .090, n))], smooth=True)
    m.solid("cap", [(-GRIP - .075, oval(.088, .068, n)), (-GRIP - .05, oval(.108, .088, n)), (-GRIP + .05, oval(.110, .090, n))], smooth=True)
    return m

def scabbard_mesh(S):
    m = Mesh(); h = S["w"] / 2; L = S["L"] + .14; A0 = MOUTH + .006; n = 28; hu, hy = h + .042, .086; v0, v1 = band(1); end = A0 + L
    out = [(A0 + (L - .12) * i / 18, oval(hu, hy, n)) for i in range(19)] + [(end - .12 + .12 * math.sin(t), oval(hu * (.55 + .45 * math.cos(t)), hy * (.45 + .55 * math.cos(t)), n)) for t in (.4, .8, 1.15, 1.45)]
    m.loft(out, lambda j, i, a, u, y: (min(.997, max(.003, (a - A0) / L)), v0 + (v1 - v0) * i / n), smooth=True, caps=False); o = len(m.v)
    ho = len(out) - 1; m.face(tuple(ho * n + i for i in range(n)), [(.997, v0 + .1)] * n, True, True)
    inn = [(A0 + (L - .08) * i / 18, oval(h + .024, .052, n, 6)) for i in range(19)]; m.v += [P(a, u, y) for a, r in inn for u, y in r]; dk = cell("dark", 0, 0)
    for j in range(18):
        for i in range(n): k = (i + 1) % n; m.face((o + j*n + k, o + j*n + i, o + (j+1)*n + i, o + (j+1)*n + k), (dk,) * 4, False, False)
    m.face(tuple(o + 18*n + i for i in range(n - 1, -1, -1)), (dk,) * n, False, False)
    for i in range(n): k = (i + 1) % n; m.face((k, i, o + i, o + k), [cell("fitting", 0, 0)] * 4, False, False)
    ring = lambda a, b, g, c: m.loft([(a, oval(hu - .004, hy - .004, n)), (a, oval(hu + g, hy + g, n)), (b, oval(hu + g, hy + g, n)), (b, oval(hu - .004, hy - .004, n))], lambda j, i, s, u, y: cell(c, 0, 0), loop=True)
    ring(A0 + .001, A0 + .11, .010, "fitting"); ring(A0 + .50, A0 + .72, .016, "cord")
    return m

# ---------------------------------------------------------------- scenes
def obj(name, data, col, parent=None, M=None):
    o = bpy.data.objects.new(name, data); col.objects.link(o)
    if parent: o.parent = parent
    if M is not None: o.matrix_local = M
    return o
def empty(name, col, parent=None, loc=(0, 0, 0), size=.12): o = obj(name, None, col, parent, Matrix.Translation(loc)); o.empty_display_type = "ARROWS"; o.empty_display_size = size; return o
def new_scene(name, sky, sun_dir=(-.45, -.62, .64)):
    sc = bpy.data.scenes.new(name); sc.render.engine = "BLENDER_EEVEE"; sc.view_settings.view_transform = "Standard"; sc.render.film_transparent = False
    sc.eevee.taa_render_samples = 8
    w = bpy.data.worlds.new(name); w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (*lin(sky), 1); sc.world = w
    # the sky colour must not light the cel step
    lp = w.node_tree.nodes.new("ShaderNodeLightPath"); w.node_tree.links.new(lp.outputs["Is Camera Ray"], bg.inputs[1])
    l = bpy.data.lights.new(name + " Sun", "SUN"); l.angle = 0; l.energy = math.pi; l.shadow_filter_radius = 0; l.shadow_maximum_resolution = .0005; o = obj(name + " Sun", l, sc.collection); o.rotation_euler = Vector(sun_dir).to_track_quat("Z", "Y").to_euler(); return sc
def camera(sc, name, loc, look, ortho=None, lens=50):
    c = bpy.data.cameras.new(name); o = obj(name, c, sc.collection); o.location = loc; o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); c.lens = lens
    if ortho: c.type = "ORTHO"; c.ortho_scale = ortho
    sc.camera = o; return o
def add_sword(K, col, tag, M, parent=None):
    o = obj(K["name"] + tag, K["sword"][0], col, parent, M); i = obj(K["name"] + tag + "_Ink", K["sword"][1], col, o); i.visible_shadow = False
    empty(f"{K['name']}{tag}_Grip", col, o); empty(f"{K['name']}{tag}_TrailBase", col, o, P(MOUTH + .3, 0, 0)); empty(f"{K['name']}{tag}_TrailTip", col, o, P(MOUTH + K["L"], -K["w"] / 2, 0)); return o
def add_scabbard(K, col, tag, M, parent=None):
    o = obj(K["name"] + "_Scabbard" + tag, K["scabbard"][0], col, parent, M); i = obj(K["name"] + "_Scabbard" + tag + "_Ink", K["scabbard"][1], col, o); i.visible_shadow = False
    empty(f"{K['name']}_Scabbard{tag}_Belt", col, o, P(MOUTH + .74, 0, 0) - P(MOUTH, 0, 0)); return o
def axes(x, z, loc): x, z = Vector(x), Vector(z).normalized(); x = (x - z * x.dot(z)).normalized(); y = z.cross(x); M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = loc; return M
def perp(v, d): v, d = Vector(v), Vector(d).normalized(); return v - d * v.dot(d)
def back(kit, col, tag, torso, swords):
    """three scabbards side by side on the back, mouths over the right shoulder"""
    z = Vector((.42, 0, -1)).normalized(); side = Vector((1, 0, .42)).normalized()
    for i, K in enumerate(kit):
        M = torso @ axes(-side, z, Vector((-.60, .5 + .105, 1.02)) + side * (i * .53)); add_scabbard(K, col, tag, M)
        if swords: add_sword(K, col, tag, M @ Matrix.Translation(-P(MOUTH, 0, 0)))
def load_r6(ink):
    """The project's own R6 rig, exported from Roblox Studio. The shapes are not changed, only centred and coloured."""
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "r6"); before = set(bpy.data.objects); bpy.ops.wm.obj_import(filepath=os.path.join(here, "TestClaude.obj"), forward_axis="NEGATIVE_Z", up_axis="Y", use_split_groups=True); new = [o for o in bpy.data.objects if o not in before]
    pts = {o.name: [o.matrix_world @ v.co for v in o.data.vertices] for o in new}; mid = {k: sum(((Vector([max(p[i] for p in v) for i in range(3)]) + Vector([min(p[i] for p in v) for i in range(3)])) / 2,), Vector()) for k, v in pts.items()}
    img = next(i for i in bpy.data.images if "Rig1_diff" in i.name); w, h = img.size; px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(h, w, 4)
    head = max(new, key=lambda o: mid[o.name].z); torso = max((o for o in new if o is not head), key=lambda o: o.dimensions.x); c = mid[torso.name].copy(); uvs = head.data.uv_layers[0].data; front = Vector()
    for p in head.data.polygons:      # which way the face looks (this export winds its faces inwards)
        u = sum((uvs[l].uv for l in p.loop_indices), Vector((0, 0))) / len(p.loop_indices); x, y = u.x % 1 * w, u.y % 1 * h
        if x > w * .875 and y > h * .75: front += (head.matrix_world.to_3x3() @ p.normal) * p.area
    turn = Matrix.Rotation(math.pi / 2 - round(math.atan2(front.y, front.x) / (math.pi / 2)) * math.pi / 2, 4, "Z"); fix = turn @ Matrix.Translation((-c.x, -c.y, -min(p.z for v in pts.values() for p in v)))
    skin, shirt, pants = (204, 142, 105), (33, 84, 122), (52, 48, 72); img.pack(); mats = dict(Head=toon("R6 Head", color=skin, face=img), Torso=toon("R6 Shirt", color=shirt), Arm=toon("R6 Skin", color=skin), Leg=toon("R6 Pants", color=pants)); rig = {}
    for o in new:
        m = fix @ mid[o.name]; kind = "Head" if o is head else "Torso" if o is torso else ("Right" if m.x < 0 else "Left") + ("Arm" if m.z > 2 else "Leg"); me = o.data; me.transform(Matrix.Translation(-m) @ fix @ o.matrix_world); me.name = "R6_" + kind; me.materials.clear(); me.materials.append(mats[kind if kind in mats else kind[-3:]])
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0005); bm.normal_update(); nn = [v.normal.copy() for v in bm.verts]
        for v, q in zip(bm.verts, nn): v.co += q * .022
        bmesh.ops.reverse_faces(bm, faces=bm.faces); sh = bpy.data.meshes.new(me.name + "_Ink"); bm.to_mesh(sh); bm.free(); sh.materials.append(ink); rig[kind] = (me, sh, m); print("R6", kind, "centre", [round(v, 3) for v in m], "size", [round(max(v.co[i] for v in me.vertices) - min(v.co[i] for v in me.vertices), 3) for i in range(3)])
    [bpy.data.objects.remove(o) for o in new]; return rig
def place_r6(rig, col, tag, pose):
    """pose: limb -> direction it points in. Limbs turn about the Roblox joints; returns each part's matrix."""
    out = {}
    for kind, (me, sh, m) in rig.items():
        M = Matrix.Translation(m)
        if kind in pose:
            s = -1 if kind.startswith("Right") else 1; j = Vector((s * 1.0, 0, 3.5)) if "Arm" in kind else Vector((s * .5, 0, 2)); q = Vector((0, 0, -1)).rotation_difference(Vector(pose[kind]).normalized()); M = Matrix.Translation(j) @ q.to_matrix().to_4x4() @ Matrix.Translation(m - j)
        o = obj("R6_" + kind + tag, me, col, None, M); obj("R6_" + kind + tag + "_Ink", sh, col, o).visible_shadow = False; out[kind] = M
    return out
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True); first = bpy.context.scene; ink = ink_mat(); kit = []; report = {}
    for S in SWORDS:
        im = paint(S); mats = (toon(S["name"] + "_Cel", im, shade=(.74, .74, .88)), ink); K = dict(name=S["name"], L=S["L"], w=S["w"], image=im)
        K["sword"] = sword_mesh(S).make(S["name"], mats, Vector()); K["scabbard"] = scabbard_mesh(S).make(S["name"] + "_Scabbard", mats, P(MOUTH, 0, 0)); kit.append(K)
        for kind in ("sword", "scabbard"):
            me = K[kind][0]; me.calc_loop_triangles(); edges = {}
            for p in me.polygons:
                for e in p.edge_keys: edges[e] = edges.get(e, 0) + 1
            report[me.name] = dict(triangles=len(me.loop_triangles), ink_triangles=sum(len(p.vertices) - 2 for p in K[kind][1].polygons), size=[round(max(v.co[i] for v in me.vertices) - min(v.co[i] for v in me.vertices), 3) for i in range(3)], open_edges=sum(c != 2 for c in edges.values()))
        # slide the whole sword out in 60 steps and look for any touching triangles
        tree = lambda me, T: BVHTree.FromPolygons([T @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); sc_t = tree(K["scabbard"][0], Matrix.Translation(P(MOUTH, 0, 0))); hits = 0
        C = Matrix.Translation((-R, 0, 0))
        for i in range(61): hits += len(sc_t.overlap(tree(K["sword"][0], C @ Matrix.Rotation((S["L"] + .25) / R * i / 60 * DRAW, 4, "Y") @ C.inverted())))
        report[S["name"]]["draw_contacts"] = hits
    # swords cast the approved shade a little lighter, so steel never turns muddy
    BG, FLOOR = (128, 122, 158), (188, 178, 198); T = Matrix.Translation; floor_mat = toon("Floor", color=FLOOR)
    fl = bpy.data.meshes.new("Floor"); fl.from_pydata([(-900, -900, 0), (900, -900, 0), (900, 900, 0), (-900, 900, 0)], [], [(0, 1, 2, 3)]); fl.materials.append(floor_mat)
    rig = load_r6(ink)
    # 1. scale sheet: the real rig next to each sword and scabbard
    s1 = new_scene("1 Scale", BG, (-.45, -.75, .8)); c1 = s1.collection; obj("Floor", fl, c1); place_r6(rig, c1, "", {})
    for i, K in enumerate(kit):
        x = 2.9 + i * 1.5; up = axes((1, 0, 0), (0, 0, 1), (x, 0, GRIP + .3)); add_sword(K, c1, "", up); add_scabbard(K, c1, "", axes((1, 0, 0), (0, 0, 1), (x + .62, 0, GRIP + .3)) @ T(P(MOUTH, 0, 0)))
    camera(s1, "Front", (2.6, -26, 3.4), (2.6, 0, 2.55), ortho=10.4)
    # 2. working draw
    s2 = new_scene("2 Draw", BG); s2.frame_start, s2.frame_end = 1, 72; s2.render.fps = 24
    for i, K in enumerate(kit):
        root = empty(K["name"] + "_Stand", s2.collection, size=.3); root.matrix_local = T((1.2, 0, 1.6 - i * 1.4)) @ Matrix.Rotation(math.radians(-90), 4, "Y")
        add_scabbard(K, s2.collection, "_Draw", T(P(MOUTH, 0, 0)), root); pv = empty(K["name"] + "_DrawPivot", s2.collection, root, (-R, 0, 0), .3); add_sword(K, s2.collection, "_Draw", T((R, 0, 0)), pv)
        for f, k in ((1, 0), (10, 0), (34, 1), (48, 1), (68, 0), (72, 0)): pv.rotation_euler = (0, DRAW * (K["L"] + .25) / R * k, 0); pv.keyframe_insert("rotation_euler", index=1, frame=f)
    camera(s2, "Side", (1.4, -20, .3), (1.4, 0, .3), ortho=9.2)
    # 3. stance. Hands hold the sword at Roblox's grip point: the middle of the arm's end face.
    s3 = new_scene("3 Stance", BG, (-.45, -.75, .8)); c3 = s3.collection; obj("Floor", fl, c3)
    pose = dict(RightArm=(-.50, -.80, -.28), LeftArm=(.50, -.80, -.28), RightLeg=(-.20, -.16, -1), LeftLeg=(.20, .0, -1)); J = place_r6(rig, c3, "_Stance", pose)
    for side, x, K in (("RightArm", -1, kit[1]), ("LeftArm", 1, kit[2])):
        A = J[side]; add_sword(K, c3, "_Held", axes((x, -.35, -.2), perp((x * .62, -.15, 1), A.to_3x3() @ Vector((0, 0, -1))), A @ Vector((0, 0, -1))))
    add_sword(kit[0], c3, "_Mouth", axes((0, -.55, -1), (1, 0, 0), J["Head"] @ Vector((0, -.67, -.19))))
    back(kit, c3, "_Back", J["Torso"], False); camera(s3, "Hero", (3.4, -14.5, 4.8), (.1, 0, 3.55), lens=48)
    # 4. carried on the back, arms hanging: nothing may sit where the arms are
    s4 = new_scene("4 Carried", BG, (-.45, .75, .8)); c4 = s4.collection; obj("Floor", fl, c4); J = place_r6(rig, c4, "_Carry", {}); back(kit, c4, "_Carry", J["Torso"], True)
    camera(s4, "Back", (-4, 12, 5), (0, 0, 2.9), lens=50)
    bpy.data.scenes.remove(first)
    for sc in bpy.data.scenes: sc.frame_set(1)
    export(kit, report)
    bpy.ops.wm.save_as_mainfile(filepath=OUT("ThreeSwordSet.blend"), compress=True)
    json.dump(report, open(OUT("export", "report.json"), "w"), indent=1); print("REPORT", json.dumps(report))

def export(kit, report):
    """One .glb per sword: sword, scabbard and their ink shells, plain texture material."""
    sc = bpy.data.scenes.new("export"); bpy.context.window.scene = sc
    def pbr(name, image=None):
        m = bpy.data.materials.new(name); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = 1; b.inputs["Metallic"].default_value = 0; m.use_backface_culling = True
        if image: t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = image; m.node_tree.links.new(t.outputs[0], b.inputs["Base Color"])
        else: b.inputs["Base Color"].default_value = (*lin(INK), 1)
        return m
    im = pbr("InkExport"); pts = {}
    for K in kit:
        mt = pbr(K["name"] + "_Export", K["image"]); obs = []
        for kind, x in (("sword", 0), ("scabbard", 1.5)):
            for me, m in zip(K[kind], (mt, im)): c = me.copy(); c.materials.clear(); c.materials.append(m); o = obj("x_" + me.name, c, sc.collection); o.name = me.name + "_glb"; o.location.x = x; obs.append(o)
        bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in obs]
        bpy.ops.export_scene.gltf(filepath=OUT("export", K["name"] + ".glb"), export_format="GLB", use_selection=True, use_active_scene=True, export_animations=False)
        [bpy.data.objects.remove(o) for o in obs]
        r = lambda v: [round(c, 4) for c in v]
        pts[K["name"]] = dict(grip=[0, 0, 0], trail_base=r(P(MOUTH + .3, 0, 0)), trail_tip=r(P(MOUTH + K["L"], -K["w"] / 2, 0)), scabbard_mouth_in_sword_space=r(P(MOUTH, 0, 0)), belt_in_scabbard_space=r(P(MOUTH + .74, 0, 0) - P(MOUTH, 0, 0)), draw_centre=[-R, 0, 0], draw_axis=[0, 1, 0], draw_degrees=round(math.degrees((K["L"] + .25) / R), 2))
    json.dump(dict(space="Blender: Z towards tip, X cutting edge, 1 unit = 1 stud. In glTF (Y up) a point (x, y, z) becomes (x, z, -y).", swords=pts), open(OUT("export", "attachments.json"), "w"), indent=1)
    bpy.context.window.scene = bpy.data.scenes["1 Scale"]; bpy.data.scenes.remove(sc)
if __name__ == "__main__": build()

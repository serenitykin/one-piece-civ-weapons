"""blender -b ThreeSwordSet.blend -P source/render.py -- <job>     jobs: lineup close draw stance carry check (safe to run side by side)"""
import bpy, sys, os
from mathutils import Vector
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); job = sys.argv[-1]
def cam(sc, loc, look, ortho=None, lens=50):
    c = bpy.data.cameras.new("Shot"); o = bpy.data.objects.new("Shot", c); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); c.lens = lens
    if ortho: c.type = "ORTHO"; c.ortho_scale = ortho
    sc.camera = o
def use(i): sc = bpy.data.scenes[i]; bpy.context.window.scene = sc; return sc
def shot(sc, name, w, h):
    r = sc.render; r.resolution_x, r.resolution_y = w, h; r.image_settings.file_format = "JPEG"; r.image_settings.quality = 92; r.filepath = os.path.join(ROOT, "renders", name + ".jpg"); bpy.ops.render.render(write_still=True)
names = ["Gullwake", "Sunsplinter", "Kelpfang"]
if job == "lineup": s = use("1 Scale"); shot(s, "scale", 1600, 1000)
elif job == "close":
    s = use("1 Scale"); s.collection.objects["Floor"].hide_render = True
    for i, n in enumerate(names): x = 3.15 + i * 1.5; cam(s, (x - 3, -8, 3.6), (x, 0, 1.5), 1.75); shot(s, "close_" + n, 800, 1000)
elif job == "draw":
    s = use("2 Draw")
    for f in (1, 22, 40): s.frame_set(f); print("PIVOT", f, [round(bpy.data.objects[n + "_DrawPivot"].rotation_euler.y, 3) for n in names]); shot(s, f"draw_{f:02d}", 1000, 520)
elif job == "stance":
    s = use("3 Stance"); shot(s, "stance", 1500, 1200); cam(s, (3.4, 11.4, 7.6), (0, 0, 3.6), lens=25.7 * 16 / 9 / 1.78); shot(s, "stance_player_camera", 1280, 720)
elif job == "carry":
    s = use("4 Carried"); shot(s, "carried", 1100, 1000); cam(s, (12, 1.5, 4), (0, 0, 2.9), lens=50); shot(s, "carried_side", 800, 900)
elif job == "check":     # read the exported files back
    for n in names:
        before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, "export", n + ".glb"))
        for o in sorted(set(bpy.data.objects) - before, key=lambda o: o.name):
            if o.type != "MESH": continue
            o.data.calc_loop_triangles(); im = [x.image for m in o.data.materials for x in m.node_tree.nodes if x.type == "TEX_IMAGE"]
            print("GLB", o.name, "tris", len(o.data.loop_triangles), "size", [round(d, 3) for d in o.dimensions], "top z", round(max(v.co.z for v in o.data.vertices), 3), "volume", "out" if sum(o.data.vertices[t.vertices[0]].co.dot(o.data.vertices[t.vertices[1]].co.cross(o.data.vertices[t.vertices[2]].co)) for t in o.data.loop_triangles) > 0 else "in", "image", [tuple(i.size) for i in im])

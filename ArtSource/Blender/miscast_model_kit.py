"""
Shared modelling kit for the MISCAST generator scripts (Blender 5.2, headless).

Conventions: metres, soles on Z=0, front is -Y, the character's right hand is on -X.
Shapes are plain vertex/face lists (Geo). `fuse` welds overlapping shapes into one
sculpted surface. Shading detail (occlusion, brush streaks, tints) is painted into the
colour attribute "Paint", which multiplies the flat material colour here and in the
Unity shader MISCAST/URP/SumiInkCelOutline.
"""

import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Matrix, Quaternion, Vector, interpolate, noise
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(HERE))
PREVIEW_DIR = os.path.join(HERE, "_Previews")
sys.path.insert(0, os.path.join(PROJECT_ROOT, "Tools", "BlenderConnector"))
import miscast_blender_core as core  # noqa: E402

import miscast_hd as hd  # noqa: E402
import miscast_anime as anime_style  # noqa: E402
import miscast_ink as ink_style  # noqa: E402

V = Vector
HADES = "--hades" in sys.argv        # pen-and-ink look, see miscast_ink.py and docs/ART_STYLE.md
HD = HADES or "--hd" in sys.argv     # denser meshes and textured materials, see miscast_hd.py


# ---------------------------------------------------------------- geometry

class Geo:
    """Vertices, faces and per-vertex texture flow: (x, y across, z along the shape, mean radius)."""

    def __init__(self, v=None, f=None, w=None):
        self.v = [V(p) for p in (v or [])]
        self.f = [tuple(q) for q in (f or [])]
        self.w = w

    def flow(self):
        if self.w is not None and len(self.w) == len(self.v):
            return self.w
        return [(c.x, c.y, c.z, 0.0) for c in self.v]

    def __add__(self, other):
        return join([self, other])

    def moved(self, offset=(0, 0, 0), rot=(0, 0, 0), scale=1.0, pivot=(0, 0, 0)):
        """Scale, then rotate (XYZ degrees) about pivot, then move."""
        s = V((scale, scale, scale)) if isinstance(scale, (int, float)) else V(scale)
        r = rot_deg(*rot)
        p, o = V(pivot), V(offset)
        k = (s.x + s.y + s.z) / 3
        return Geo([r @ ((c - p) * s) + p + o for c in self.v], self.f, [tuple(x * k for x in q) for q in self.flow()])

    def mirrored(self):
        return Geo([V((-c.x, c.y, c.z)) for c in self.v], [tuple(reversed(q)) for q in self.f], list(self.flow()))

    def both(self):
        return self + self.mirrored()


def join(items):
    v, f, w = [], [], []
    for g in items:
        n = len(v)
        v += g.v
        w += g.flow()
        f += [tuple(i + n for i in q) for q in g.f]
    return Geo(v, f, w)


_shift = random.Random(5)


def _grain(g, order=(0, 1, 2)):
    """Local coordinates as flow, moved by a random step so repeated planks do not match."""
    o = [_shift.uniform(0, 7) for _ in range(3)]
    g.w = [(c[order[0]] + o[0], c[order[1]] + o[1], c[order[2]] + o[2], 0.0) for c in g.v]
    return g


def rot_deg(x=0, y=0, z=0):
    return (Matrix.Rotation(math.radians(z), 3, "Z") @ Matrix.Rotation(math.radians(y), 3, "Y")
            @ Matrix.Rotation(math.radians(x), 3, "X"))


def spline(points, sub):
    """Catmull-Rom through points; works on tuples of any length."""
    pts = [tuple(p) for p in points]
    if sub <= 1 or len(pts) < 3:
        return pts
    out = []
    for i in range(len(pts) - 1):
        a, b, c, d = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for k in range(sub):
            t = k / sub
            out.append(tuple(
                0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t ** 3)
                for p, q, r, s in zip(a, b, c, d)))
    out.append(pts[-1])
    return out


def _pair(r):
    return (r, r) if isinstance(r, (int, float)) else tuple(r)


def tube(points, radii, seg=12, sub=4, up=(0, 1, 0), closed=False, round_caps=True):
    """Sweep an ellipse along a curve. radii: a number or (side, up) tuple for all, or a list per point."""
    if isinstance(radii, (int, float, tuple)):
        radii = [radii] * len(points)
    if HD:
        seg, sub = seg * 2 if seg >= 6 else seg, sub * 2 if sub > 1 else 1
    rows = [tuple(p) + _pair(r) for p, r in zip(points, radii)]
    if closed:
        n0 = len(rows)
        ext = [rows[-1]] + rows + rows[:2]
        dense = spline(ext, sub)[sub:sub + n0 * sub] if sub > 1 else rows
    else:
        dense = spline(rows, sub)
    ctr = [V(r[:3]) for r in dense]
    rad = [(max(r[3], 0.0008), max(r[4], 0.0008)) for r in dense]
    n = len(ctr)
    tan = []
    for i in range(n):
        a = ctr[(i - 1) % n] if closed else ctr[max(i - 1, 0)]
        b = ctr[(i + 1) % n] if closed else ctr[min(i + 1, n - 1)]
        d = b - a
        tan.append(d.normalized() if d.length > 1e-9 else V((0, 0, 1)))
    up = V(up)
    side = tan[0].cross(up)
    if side.length < 1e-3:
        side = tan[0].cross(V((1, 0, 0)))
    side.normalize()
    rings = []
    for i in range(n):
        if i:
            side = tan[i - 1].rotation_difference(tan[i]) @ side
            side = (side - tan[i] * side.dot(tan[i])).normalized()
        rings.append((ctr[i], side.copy(), side.cross(tan[i]), rad[i], tan[i]))
    if not closed and round_caps:
        c, s, u, r, t = rings[0]
        m = min(r)
        head = [(c - t * m * h, s, u, (r[0] * k, r[1] * k), t) for h, k in ((0.8, 0.55), (0.45, 0.87))]
        c, s, u, r, t = rings[-1]
        m = min(r)
        tail = [(c + t * m * h, s, u, (r[0] * k, r[1] * k), t) for h, k in ((0.45, 0.87), (0.8, 0.55))]
        rings = head + rings + tail
    loop = closed
    if closed and HD:                                    # split the loop so the texture can restart cleanly
        rings.append(rings[0])
        loop = False
    g = Geo(w=[])
    mean = sum(r[0] + r[1] for _c, _s, _u, r, _t in rings) / len(rings) / 2
    along, start = 0.0, _shift.uniform(0, 7)
    for i, (c, s, u, r, _t) in enumerate(rings):
        along += (c - rings[i - 1][0]).length if i else 0.0
        for k in range(seg):
            a = 2 * math.pi * k / seg
            g.v.append(c + s * math.cos(a) * r[0] + u * math.sin(a) * r[1])
            g.w.append((math.cos(a) * r[0], math.sin(a) * r[1], start + along, mean))
    if closed and HD and along > 0.03:                   # whole number of stitches around the loop
        fit = max(1, round(along / hd.STITCH)) * hd.STITCH / along
        g.w = [(x, y, start + (z - start) * fit, r) for x, y, z, r in g.w]
    m = len(rings)
    for i in range(m if loop else m - 1):
        j = (i + 1) % m
        for k in range(seg):
            l = (k + 1) % seg
            g.f.append((i * seg + k, i * seg + l, j * seg + l, j * seg + k))
    if not closed:
        for i in (0, m - 1):
            g.v.append(rings[i][0].copy())
            g.w.append((0.0, 0.0, g.w[i * seg][2], mean))
            e = len(g.v) - 1
            g.f += [(i * seg + k, i * seg + (k + 1) % seg, e) for k in range(seg)]
    return g


def ball(center, r, rot=(0, 0, 0), seg=16, rings=10):
    r = (r, r, r) if isinstance(r, (int, float)) else r
    bm = bmesh.new()
    if HD:
        seg, rings = seg * 2, rings * 2
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    g = _from_bm(bm)
    m = rot_deg(*rot)
    g.v = [V((c.x * r[0], c.y * r[1], c.z * r[2])) for c in g.v]
    _grain(g)
    g.v = [m @ c + V(center) for c in g.v]
    return g


def box(center, size, rot=(0, 0, 0), bevel=0.0, steps=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = V((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=steps * 2 if HD else steps, profile=0.6, affect="EDGES")
    g = _from_bm(bm)
    _grain(g, sorted(range(3), key=lambda i: size[i]))
    m = rot_deg(*rot)
    g.v = [m @ c + V(center) for c in g.v]
    return g


def lathe(profile, center=(0, 0, 0), seg=20, squash=(1, 1)):
    """Closed solid of revolution about Z from (radius, z) pairs."""
    if HD and seg >= 14:
        seg *= 2
    g = Geo(w=[])
    mean = sum(r for r, _z in profile) / len(profile)
    for r, z in profile:
        for k in range(seg):
            a = 2 * math.pi * k / seg
            g.w.append((math.cos(a) * r, math.sin(a) * r, z, mean))
            g.v.append(V((math.cos(a) * r * squash[0], math.sin(a) * r * squash[1], z)) + V(center))
    n = len(profile)
    for i in range(n - 1):
        for k in range(seg):
            l = (k + 1) % seg
            g.f.append((i * seg + k, i * seg + l, (i + 1) * seg + l, (i + 1) * seg + k))
    g.f.append(tuple(range(seg)))
    g.f.append(tuple(range((n - 1) * seg, n * seg)))
    return g


def blade(points, widths, normal=(0, -1, 0), thick=0.01, cup=0.0, cross=6, sub=4, wave=0.0):
    """Solid leaf/petal/cloth strip along a curve. cup bends the edges along the normal."""
    fine = 2 if HD else 1
    cross, sub = cross * fine, sub * fine if sub > 1 else 1
    rows = [tuple(p) + (w,) for p, w in zip(points, widths)]
    dense = spline(rows, sub)
    flow, along, o1, o2 = [], 0.0, _shift.uniform(0, 7), _shift.uniform(0, 7)
    ctr = [V(r[:3]) for r in dense]
    n = len(ctr)
    front, back = [], []
    for i in range(n):
        along += (ctr[i] - ctr[i - 1]).length if i else 0.0
        t = (ctr[min(i + 1, n - 1)] - ctr[max(i - 1, 0)]).normalized()
        s = t.cross(V(normal))
        s = s.normalized() if s.length > 1e-4 else V((1, 0, 0))
        nn = s.cross(t).normalized()
        w = max(dense[i][3], 0.0008)
        for k in range(cross + 1):
            u = 2 * k / cross - 1
            bend = cup * w * (u * u) + wave * math.sin(u * 7 + i * 0.8 / fine) * w * 0.12
            p = ctr[i] + s * u * w + nn * bend
            h = thick * 0.5 * (1 - 0.75 * u * u) * min(1.0, 0.25 + w / 0.03)
            front.append(p + nn * h)
            back.append(p - nn * h)
            flow.append((u * w + o1, 0.0, along + o2, 0.0))
    g = Geo(front + back, w=flow + flow)
    c = cross + 1
    o = len(front)
    for i in range(n - 1):
        for k in range(cross):
            a, b, d, e = i * c + k, i * c + k + 1, (i + 1) * c + k + 1, (i + 1) * c + k
            g.f.append((a, b, d, e))
            g.f.append((o + e, o + d, o + b, o + a))
        for k in (0, cross):
            a, e = i * c + k, (i + 1) * c + k
            g.f.append((a, e, o + e, o + a))
    for i in (0, n - 1):
        for k in range(cross):
            a, b = i * c + k, i * c + k + 1
            g.f.append((a, b, o + b, o + a))
    return g


def hull(points):
    """Convex solid around points: the quickest way to a clean cut plane."""
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in points]
    r = bmesh.ops.convex_hull(bm, input=vs)
    bmesh.ops.delete(bm, geom=[e for e in set(r["geom_interior"] + r["geom_unused"]) if isinstance(e, bmesh.types.BMVert)], context="VERTS")
    return _from_bm(bm)


def crescent(center, r0, r1, a0, a1, thick=0.012, n=36):
    """Flat crescent in the XY plane, angles from the front (-Y) towards the character's left."""
    g = Geo()
    for i in range(n + 1):
        t = i / n
        a = math.radians(a0 + (a1 - a0) * t)
        w = math.sin(math.pi * min(1, t * 1.02) ** 1.7) ** 0.8
        for r in (r1 - (r1 - r0) * w, r1):
            for h in (-thick, thick):
                g.v.append(V(center) + V((math.sin(a) * r, -math.cos(a) * r, h * (0.2 + w))))
    for i in range(n):
        q, p = i * 4, i * 4 + 4
        g.f += [(q, q + 2, p + 2, p), (q + 1, p + 1, p + 3, q + 3), (q, p, p + 1, q + 1), (q + 2, q + 3, p + 3, p + 2)]
    return g


def slim(radii):
    """Leaner sleeves in the Hades look."""
    if not HADES:
        return radii
    return [(a * k, b * k) for (a, b), k in zip(radii, (0.96, 0.84, 0.80, 0.76, 0.76, 0.84))]


def slab(outline, depth, axis="Y", center=(0, 0, 0), bevel=0.0):
    """Extrude a 2D outline (x, z) by depth along Y (or (x, y) along Z)."""
    bm = bmesh.new()
    half = depth / 2
    mk = (lambda x, y, h: V((x, h, y))) if axis == "Y" else (lambda x, y, h: V((x, y, h)))
    a = [bm.verts.new(mk(x, y, -half)) for x, y in outline]
    b = [bm.verts.new(mk(x, y, half)) for x, y in outline]
    bm.faces.new(a)
    bm.faces.new(b)
    n = len(a)
    for i in range(n):
        bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, profile=0.6, affect="EDGES")
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return _from_bm(bm).moved(center)


def _from_bm(bm):
    bm.verts.index_update()
    lay = bm.verts.layers.float_color.get("Flow")
    g = Geo([v.co.copy() for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces],
            [tuple(v[lay]) for v in bm.verts] if lay else None)
    bm.free()
    return g


def _to_bm(g):
    bm = bmesh.new()
    lay = bm.verts.layers.float_color.new("Flow")
    vs = [bm.verts.new(p) for p in g.v]
    for v, w in zip(vs, g.flow()):
        v[lay] = w
    for q in g.f:
        if len(set(q)) > 2:
            try:
                bm.faces.new([vs[i] for i in q])
            except ValueError:
                pass
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def _temp_obj(g, name="_tmp"):
    me = bpy.data.meshes.new(name)
    bm = _to_bm(g)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def fuse(g, voxel=0.012, smooth=4, tris=3000, carve=None):
    """Weld overlapping closed shapes into one sculpted skin, optionally hollowed by `carve`."""
    if HD:
        voxel, tris, smooth = voxel * 0.62, tris * 6, round(smooth * 2.2)
    ob = _temp_obj(g)
    m = ob.modifiers.new("r", "REMESH")
    m.mode = "VOXEL"
    m.voxel_size = voxel
    cutter = None
    if carve is not None:
        cutter = _temp_obj(carve, "_cut")
        cr = cutter.modifiers.new("r", "REMESH")
        cr.mode = "VOXEL"
        cr.voxel_size = voxel * 1.13
        b = ob.modifiers.new("b", "BOOLEAN")
        b.operation = "DIFFERENCE"
        b.solver = "EXACT"
        b.object = cutter
    if smooth:
        s = ob.modifiers.new("s", "SMOOTH")
        s.factor = 0.5
        s.iterations = smooth
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    count = sum(len(p.vertices) - 2 for p in me.polygons)
    ob.modifiers.clear()
    ob.data = me
    if count > tris:
        d = ob.modifiers.new("d", "DECIMATE")
        d.ratio = tris / count
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    out = Geo([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    if not out.f:
        raise RuntimeError("fuse produced an empty mesh")
    for o in (ob, cutter):
        if o is not None:
            bpy.data.objects.remove(o, do_unlink=True)
    if HD:
        _carry_flow(g, out)
    return out


def _carry_flow(src, dst):
    """Take texture flow from the nearest source shape; thin welded folds follow the body under them."""
    w = src.flow()
    faces = [q for q in src.f if not 0 < w[q[0]][3] < 0.016] or src.f
    bvh = BVHTree.FromPolygons(src.v, faces)
    dst.w = []
    for c in dst.v:
        p, _n, i, _d = bvh.find_nearest(c)
        q = faces[i]
        k = interpolate.poly_3d_calc([src.v[j] for j in q], p)
        dst.w.append(tuple(sum(a * w[j][x] for a, j in zip(k, q)) for x in range(4)))


def cut(g, point, normal, keep=lambda c: True):
    """Insert a clean edge loop along a plane, only through faces whose centre passes `keep`."""
    bm = _to_bm(g)
    faces = [f for f in bm.faces if keep(f.calc_center_median())]
    es = {e for f in faces for e in f.edges}
    vs = {v for f in faces for v in f.verts}
    bmesh.ops.bisect_plane(bm, geom=faces + list(es) + list(vs), plane_co=V(point), plane_no=V(normal), dist=1e-5)
    return _from_bm(bm)


class Surface:
    """Ray target used to draw ink, cracks and moss exactly on a surface."""

    def __init__(self, g):
        self.bvh = BVHTree.FromPolygons(g.v, g.f)

    def hit(self, origin, direction):
        p, n, _i, _d = self.bvh.ray_cast(V(origin), V(direction).normalized())
        return (p, n) if p is not None else None

    def nearest(self, p):
        c, n, _i, _d = self.bvh.find_nearest(V(p))
        return c, n

    def line(self, pts, radii, direction=(0, 1, 0), lift=0.0, seg=5, sub=3, flat=0.5):
        """Tube that follows the surface below a polyline given in space."""
        if isinstance(radii, (int, float)):
            radii = [radii] * len(pts)
        d = V(direction).normalized()
        flat = flat * 0.45 if HD else flat
        out, rr, up = [], [], None
        for row in spline([tuple(p) + (r,) for p, r in zip(pts, radii)], sub):
            h = self.hit(V(row[:3]) - d * 2, d)
            if h:
                out.append(h[0] + h[1] * lift)
                rr.append((row[3], row[3] * flat))
                up = up or h[1]
        return tube(out, rr, seg=seg, sub=1, up=up) if len(out) > 1 else Geo()


def crack_web(sf, start, heading, length, seed=0, direction=(0, 1, 0), width=0.006, branches=2, axes=(0, 2)):
    """Jagged branching crack drawn on a surface seen along `direction`."""
    rnd = random.Random(seed)
    out = Geo()

    def walk(p, ang, ln, w, depth):
        nonlocal out
        pts, rr = [tuple(p)], [w]
        n = max(3, int(ln / 0.045))
        q = list(p)
        for i in range(n):
            a = math.radians(ang + rnd.uniform(-48, 48))
            q[axes[0]] += math.sin(a) * ln / n
            q[axes[1]] += math.cos(a) * ln / n
            pts.append(tuple(q))
            rr.append(w * (1 - (i + 1) / n) + 0.0006)
            if depth and rnd.random() < branches / n:
                walk(q, ang + rnd.choice((-62, 62)), ln * 0.45, w * 0.65, depth - 1)
        out = out + sf.line(pts, rr, direction, lift=0.0008, sub=1, seg=4)
    walk(list(start), heading, length, width, 1)
    return out


def fan(outline, root, rings=5, thick=0.02, bulge=0.0):
    """Thin solid sheet (x, z outline) with vertices radiating from a root point, facing Y."""
    n = len(outline)
    front, back = [], []
    for r in range(1, rings + 1):
        t = (r / rings) ** 0.8
        for x, z in outline:
            y = -bulge * math.sin(math.pi * t)
            p = V((root[0] + (x - root[0]) * t, y, root[1] + (z - root[1]) * t))
            h = thick * 0.5 * (1.0 if r < rings else 0.25)
            front.append(p + V((0, -h, 0)))
            back.append(p + V((0, h, 0)))
    g = Geo(front + back + [V((root[0], -thick / 2, root[1])), V((root[0], thick / 2, root[1]))])
    g.w = []
    for c in g.v:
        dx, dz = c.x - root[0], c.z - root[1]
        g.w.append((math.atan2(dx, dz) * 0.30, 0.0, math.hypot(dx, dz), 0.0))
    o = len(front)
    for k in range(n):
        l = (k + 1) % n
        g.f += [(2 * o, k, l), (2 * o + 1, o + l, o + k)]
        for r in range(rings - 1):
            a, b = r * n, (r + 1) * n
            g.f += [(a + k, b + k, b + l, a + l), (o + a + l, o + b + l, o + b + k, o + a + k)]
        e = (rings - 1) * n
        g.f.append((e + k, o + e + k, o + e + l, e + l))
    return g


class Collector:
    """Stands in for Model so the head helpers can be rescaled for other characters."""

    def __init__(self):
        self.items = []

    def add(self, g, mat, w=None, **kw):
        self.items.append((g, mat, w, kw))

    def emit(self, model, bone, scale, pivot, to):
        for g, mat, _w, kw in self.items:
            model.add(g.moved(V(to) - V(pivot), scale=scale, pivot=pivot), mat, bone, **{**kw, "tint": None})


# ------------------------------------------------------------------- model

class Model:
    def __init__(self, name, scale=1.0, anime=False):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.name = name
        self.scale = scale
        self.grow = 1.0          # uniform enlargement applied when building
        self.heroic = False      # stylised proportions with --hades, see _proportions
        self.anime = anime and HADES     # clean cel look and large head for humans, see miscast_anime.py
        self.layout = None       # {object: (x, y, z)} display positions for prop sets
        self.mats = {}
        self.parts = []
        self.bones = {}
        self.arm = None
        self.objects = []
        self.col = bpy.data.collections.new("MISCAST_" + name)
        bpy.context.scene.collection.children.link(self.col)
        bpy.context.scene.render.fps = 30

    # -- materials
    def material(self, key, name, color, glow=0.0, metallic=0.0, rough=0.85, shadow=(0.34, 0.32, 0.42)):
        if self.anime:
            self.mats[key] = anime_style.material(name, color, glow, ink_style.RIM.get(self.name, "#D8E6F0"))
        elif HADES:
            self.mats[key] = ink_style.material(name, color, glow, metallic, rough, self.scale, ink_style.RIM.get(self.name, "#D8E6F0"))
        elif HD:
            self.mats[key] = hd.material(name, color, glow, metallic, rough, self.scale)
        else:
            self.mats[key] = cel_material(name, color, glow, metallic, rough, shadow)

    # -- parts
    def add(self, g, mat, w=None, obj="Body", tint=None, flat=False, ao=1.0, **look):
        """mat: key or f(centre, normal)->key. w: bone name or list of candidate bones. look: round and line, for anime models."""
        if g.f:
            self.parts.append(dict(g=g, mat=mat, w=w, obj=obj, tint=tint, flat=flat, ao=ao, **look))
        return g

    def mirror_add(self, g, mat, w, **kw):
        """Add g (built on +X, left side) and its mirror with .L/.R bones swapped."""
        self.add(g, mat, w, **kw)
        swap = (lambda b: b[:-2] + ".R" if b.endswith(".L") else b)
        w2 = swap(w) if isinstance(w, str) else [swap(b) for b in w] if w else None
        m2 = (lambda c, n, f=mat: f(V((-c.x, c.y, c.z)), n)) if callable(mat) else mat
        self.add(g.mirrored(), m2, w2, **kw)

    # -- skeleton: {name: (head, tail, parent)}
    def rig(self, bones):
        self.bones = {k: (V(h), V(t), p) for k, (h, t, p) in bones.items()}

    def build(self, paint=True):
        if self.heroic and HADES:
            self._proportions(*((1.13, -0.13, -0.03, 1.28, 1.24, 1.26, 0.915, 1.0) if self.anime else (1.10, -0.15, 0.12, 0.86, 0.90, 0.93, 0.965, 1.14)))
        if self.grow != 1.0:
            for p in self.parts:
                p["g"] = p["g"].moved(scale=self.grow)
            self.bones = {k: (h * self.grow, t * self.grow, q) for k, (h, t, q) in self.bones.items()}
        groups = {}
        for p in self.parts:
            groups.setdefault(p["obj"], []).append(p)
        whole = join([p["g"] for p in self.parts])
        bvh = BVHTree.FromPolygons(whole.v, whole.f)
        top = max(c.z for c in whole.v)
        if self.anime:
            locks = join([p["g"] for p in self.parts if p["mat"] == "hair"])
            self.hair_bvh = BVHTree.FromPolygons(locks.v, locks.f)
        if self.bones:
            self._build_armature()
        for oname, parts in groups.items():
            if self.layout is not None:
                own = join([p["g"] for p in parts])
                bvh = BVHTree.FromPolygons(own.v, own.f)
                top = max(c.z for c in own.v)
            self._build_object(oname, parts, bvh, top, paint)
        tris = sum(core._mesh_triangle_count(o.data) for o in self.objects if o.type == "MESH")
        print(f"[kit] {self.name}: {tris} tris, height {top:.2f}")

    def _proportions(self, leg, waist, chest, hx, hy, hz, size, hand):
        """Stretch the figure: leg length, waist and chest width, head size, overall size, hand size."""
        lift = 0.93 * (leg - 1)

        def swell(z):
            return waist * math.exp(-((z - 1.07) / 0.10) ** 2) + chest * math.exp(-((z - 1.36) / 0.09) ** 2)

        def body(c):
            k = swell(c.z)
            return V((c.x + math.copysign(min(abs(c.x), 0.20), c.x) * k, c.y * (1 + 0.6 * k), c.z * leg if c.z < 0.93 else c.z + lift)) * size

        def head(c):
            return V((c.x * hx, c.y * hy, 1.46 + (c.z - 1.46) * hz + lift)) * size

        def unbody(c):
            z = c.z / size
            z = z / leg if z < 0.93 * leg else z - lift
            k = swell(z)
            x = abs(c.x) / size
            return V((math.copysign(x / (1 + k) if x < 0.20 * (1 + k) else x - 0.20 * k, c.x), c.y / size / (1 + 0.6 * k), z))

        def unhead(c):
            return V((c.x / size / hx, c.y / size / hy, (c.z / size - lift - 1.46) / hz + 1.46))
        top = ("Head", "Neck")
        for p in self.parts:
            w = p["w"]
            is_head = w == "Head" or w == ["Head", "Neck"]
            fn, back = (head, unhead) if is_head else (body, unbody)
            for key in ("mat", "tint"):                  # these are written for the unwarped figure
                if callable(p[key]):
                    p[key] = (lambda c, n, f=p[key], b=back: f(b(c), n))
            g = p["g"]
            if w in ("Hand.L", "Hand.R") and len(g.v) > 300:
                g = g.moved(scale=hand, pivot=GRIP_L if w == "Hand.L" else GRIP_R)
            p["g"] = Geo([fn(c) for c in g.v], g.f, g.flow())
        self.head_at = head(anime_style.HEAD) if self.anime else None
        self.bones = {k: ((head if k in top else body)(h), (head if k in top else body)(t), q) for k, (h, t, q) in self.bones.items()}

    def _build_armature(self):
        data = bpy.data.armatures.new(self.name + "_Rig")
        self.arm = bpy.data.objects.new(self.name, data)
        self.col.objects.link(self.arm)
        bpy.context.view_layer.objects.active = self.arm
        bpy.ops.object.mode_set(mode="EDIT")
        for n, (h, t, p) in self.bones.items():
            b = data.edit_bones.new(n)
            b.head, b.tail = h, t
            if p:
                b.parent = data.edit_bones[p]
        bpy.ops.object.mode_set(mode="OBJECT")
        self.objects.append(self.arm)

    def _build_object(self, oname, parts, bvh, top, paint):
        verts, faces, fmat, fflat, vw, vp, keys = [], [], [], [], [], [], []
        flow, lit, occl, plane, line = [], [], [], [], []
        dirs = _hemisphere(18)
        reach = 0.22 * self.scale
        rnd = V((3.1, 7.7, 1.3))
        for part in parts:
            bm = _to_bm(part["g"])
            bm.normal_update()
            base = len(verts)
            bm.verts.index_update()
            soft = self._soft_weights(bm, part["w"]) if HD and self.bones and not isinstance(part["w"], str) and "Head" not in (part["w"] or ()) and len(bm.verts) > 800 else None
            lay = bm.verts.layers.float_color["Flow"]
            pick = None
            if HADES and callable(part["mat"]):          # decide colours before the planes move the seam
                pick = [part["mat"](f.calc_center_median() / self.grow, f.normal) for f in bm.faces]
            if HD and not self.anime:
                push = []
                for v in bm.verts:
                    m = part["mat"]
                    key = m(v.co / self.grow, v.normal) if callable(m) else m
                    if HADES and self.mats[key]["family"] in ("knit", "denim", "canvas"):
                        push.append(v.normal * 0.0)
                        continue
                    push.append(v.normal * hd.displace(self.mats[key]["family"], v[lay], v.co, self.scale))
                for v, d in zip(bm.verts, push):
                    v.co += d
                bm.normal_update()
            if HADES:
                import numpy as np
                nr = np.array([v.normal[:] for v in bm.verts], dtype=np.float32)
                if self.anime:
                    if len(bm.verts) > 800:              # calm normals: two-tone shading turns any noise into blotches
                        e = np.array([(q.verts[0].index, q.verts[1].index) for q in bm.edges])
                        for _ in range(7):
                            acc = nr * 2
                            np.add.at(acc, e[:, 0], nr[e[:, 1]])
                            np.add.at(acc, e[:, 1], nr[e[:, 0]])
                            nr = acc / np.maximum(np.linalg.norm(acc, axis=1, keepdims=True), 1e-9)
                    w = part.get("line", 1.0)
                    line += w if isinstance(w, list) else [w] * len(bm.verts)
                    if part.get("round"):
                        k = part["round"]
                        away = np.array([(v.co - self.head_at).normalized()[:] for v in bm.verts], dtype=np.float32)
                        nr = nr * (1 - k) + away * k
                        nr /= np.linalg.norm(nr, axis=1, keepdims=True)
                elif len(bm.verts) > 500 and not part["flat"]:
                    pos = np.array([v.co[:] for v in bm.verts], dtype=np.float32)
                    pn, pos = ink_style.planes(pos, nr, 0.052 * self.scale * part.get("facet", 1.0), len(bm.verts))
                    for v, c in zip(bm.verts, pos):
                        v.co = V(c.tolist())
                    nr = pn * 0.78 + nr * 0.22
                lit += (nr @ np.array(ink_style.LIGHT[:])).tolist()
                plane += nr.ravel().tolist()
            for v in bm.verts:
                verts.append(v.co.copy())
                flow.extend(v[lay])
                vw.append(soft[v.index] if soft else self._weights(v.co, part["w"]))
                if HADES:
                    occl.append(_occlusion(v.co, v.normal, bvh, dirs, reach, self.scale) * min(1.0, part["ao"]) if part["ao"] else 0.0)
                    if part.get("cast") and v.normal.y < -0.3:      # fringe shadow on the forehead, the one cast shadow anime faces keep
                        rays = [V((0.10 + 0.05 * i, -0.55, 0.80 + 0.07 * j)).normalized() for i in (-2, -1, 0, 1, 2) for j in (-1, 0, 1)]
                        occl[-1] = 3.0 * sum(self.hair_bvh.ray_cast(v.co + v.normal * 0.004, d, 0.034)[0] is not None for d in rays) / len(rays)
                    t = part["tint"](v.co, v.normal) if part["tint"] else (1, 1, 1)
                    vp.append(tuple(0.45 + 0.55 * x for x in t))
                    continue
                vp.append(_paint(v.co, v.normal, bvh, dirs, reach, top, part, rnd, self.scale) if paint else (1, 1, 1))
            for i, f in enumerate(bm.faces):
                m = pick[i] if pick else part["mat"]
                key = m(f.calc_center_median() / self.grow, f.normal) if callable(m) else m
                if key not in keys:
                    keys.append(key)
                faces.append(tuple(v.index + base for v in f.verts))
                fmat.append(keys.index(key))
                fflat.append(part["flat"] and not (HD and self.mats[key]["family"] == "moss"))
            bm.free()
        name = oname if oname.startswith(("Hero_", "Prop_", "Weapon_")) else f"{self.name}_{oname}"
        me = bpy.data.meshes.new(name + "_Mesh")
        me.from_pydata(verts, [], faces)
        for k in keys:
            me.materials.append(self.mats[k])
        me.polygons.foreach_set("material_index", fmat)
        me.polygons.foreach_set("use_smooth", [not x for x in fflat])
        at = me.color_attributes.new("Paint", "FLOAT_COLOR", "POINT")
        at.data.foreach_set("color", [c for p in vp for c in (*p, 1.0)])
        if HD:
            me.attributes.new("Rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", [x for c in verts for x in c])
            me.color_attributes.new("Flow", "FLOAT_COLOR", "POINT").data.foreach_set("color", flow)
            if HADES:
                me.attributes.new("Lit", "FLOAT", "POINT").data.foreach_set("value", lit)
                me.attributes.new("Plane", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", plane)   # lets render_sprites.py relight each direction
                me.attributes.new("Occ", "FLOAT", "POINT").data.foreach_set("value", occl)
                if self.anime:
                    me.attributes.new("Line", "FLOAT", "POINT").data.foreach_set("value", line)
            at = me.color_attributes["Paint"]
        me.color_attributes.active_color = at
        me.color_attributes.render_color_index = 0
        me.update()
        ob = bpy.data.objects.new(name, me)
        self.col.objects.link(ob)
        if self.arm:
            ob.parent = self.arm
            ob.modifiers.new("Armature", "ARMATURE").object = self.arm
            vgs = {n: ob.vertex_groups.new(name=n) for n in self.bones}
            for i, ws in enumerate(vw):
                for n, x in ws:
                    vgs[n].add([i], x, "REPLACE")
        self.objects.append(ob)

    def _soft_weights(self, bm, w, steps=None):
        """Distance weights relaxed over the mesh so dense skins bend instead of tearing."""
        import numpy as np
        names = list(self.bones)
        n = len(bm.verts)
        steps = steps or (90 if self.anime else 36)
        a = np.zeros((n, len(names)))
        for v in bm.verts:
            for b, x in self._weights(v.co, w):
                a[v.index, names.index(b)] = x
        e = np.array([(q.verts[0].index, q.verts[1].index) for q in bm.edges])
        i, j = np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]])
        deg = np.maximum(np.bincount(i, minlength=n), 1)[:, None]
        used = [c for c in range(len(names)) if a[:, c].any()]
        for _ in range(steps):
            for c in used:
                a[:, c] = 0.4 * a[:, c] + 0.6 * np.bincount(i, weights=a[j, c], minlength=n) / deg[:, 0]
        out = []
        for row in a:
            top = [c for c in np.argsort(row)[::-1][:4] if row[c] > 0.02]
            s = sum(row[c] for c in top)
            out.append([(names[c], float(row[c] / s)) for c in top])
        return out

    def _weights(self, co, w):
        if not self.bones:
            return []
        if isinstance(w, str):
            return [(w, 1.0)]
        if HD and w == ["Head", "Neck"]:                     # the face must move exactly with brows and lids
            k = max(0.0, min(1.0, (co.z / self.grow - 1.475) / 0.055))
            return [(n, x) for n, x in (("Head", k), ("Neck", 1 - k)) if x > 0]
        cand = []
        for n in (w or [b for b in self.bones if b != "Root"]):
            h, t, _p = self.bones[n]
            ax = t - h
            k = max(0.0, min(1.0, (co - h).dot(ax) / max(ax.length_squared, 1e-9)))
            d = (co - (h + ax * k)).length
            cand.append((1.0 / (d + 0.012 * self.scale) ** 4, n))
        cand = sorted(cand, reverse=True)[:3]
        s = sum(c[0] for c in cand)
        cand = [(n, c / s) for c, n in cand if c / s > 0.04]
        s = sum(c[1] for c in cand)
        return [(n, c / s) for n, c in cand]

    # -- animation
    def clip(self, name, keys, loop=False):
        """keys: {frame: {bone: (rx, ry, rz) | dict(r=, l=, s=)}} in world-axis degrees and metres."""
        arm = self.arm
        ad = arm.animation_data or arm.animation_data_create()
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        ad.action = act
        last = {}
        for fr in sorted(keys):
            pose = keys[fr]
            for pb in arm.pose.bones:
                pb.rotation_mode = "QUATERNION"
                spec = pose.get(pb.name, {})
                if not isinstance(spec, dict):
                    spec = dict(r=spec)
                rest = pb.bone.matrix_local.to_3x3()
                q = (rest.inverted() @ rot_deg(*spec.get("r", (0, 0, 0))) @ rest).to_quaternion()
                if pb.name in last and last[pb.name].dot(q) < 0:
                    q.negate()
                last[pb.name] = q
                pb.rotation_quaternion = q
                pb.location = rest.inverted() @ (V(spec.get("l", (0, 0, 0))) * self.grow)
                s = spec.get("s", 0.001 if pb.name.startswith("Smear") else 1.0)
                pb.scale = (s, s, s) if isinstance(s, (int, float)) else s
                for path in ("rotation_quaternion", "location", "scale"):
                    pb.keyframe_insert(path, frame=fr)
        if HADES:
            ink_style.timing(act, name)
        end = max(keys)
        tr = ad.nla_tracks.new()
        tr.name = name
        st = tr.strips.new(name, 1, act)
        st.action_frame_start, st.action_frame_end = 1, end
        st.extrapolation = "NOTHING"
        tr.mute = True
        ad.action = None
        for pb in arm.pose.bones:
            pb.matrix_basis = Matrix.Identity(4)

    # -- output
    def save_and_export(self, stage=None, extra=()):
        core.cmd_setup_isometric_stage(dict(ortho_scale=(stage or 2.35), target_z=(stage or 2.35) * 0.4))
        if self.arm:
            for pb in self.arm.pose.bones:
                pb.matrix_basis = Matrix.Identity(4)
        self._place(True)
        path = os.path.join(HERE, self.name + ".blend")
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=path)
        skip = {n for _a, names in extra for n in names}
        self._place(False)
        rest = [o.name for o in self.objects if o.name not in skip]
        jobs = ([(self.name, rest)] if rest else []) + list(extra)
        for asset, names in jobs:
            r = core.cmd_export_unity_fbx(dict(asset_name=asset, object_names=names, project_root=PROJECT_ROOT))
            if not r["exported"]:
                raise RuntimeError(f"{asset}: {r['validation']['errors']}")
            for w in r["validation"]["warnings"]:
                print("[kit] warn", asset, w["rule"], w["details"])

    def _place(self, spread):
        for o in self.objects:
            if self.layout and o.name in self.layout:
                o.location = self.layout[o.name] if spread else (0, 0, 0)
        bpy.context.view_layer.update()

    def sheet(self, poses=(), zoom=1.12, width=420, height=520, hide=()):
        """Render rest turnaround + (clip, frame) poses with a cel/ink look into one PNG."""
        self._place(True)
        render_sheet(self, poses, zoom, width, height, hide)

    def finish(self, poses=(), stage=None, extra=(), hide=(), zoom=1.12, wide=False):
        if HADES:
            return ink_style.finish(self, poses, hide, wide)
        if HD:
            return hd.finish(self, poses, hide, wide)
        if "--draft" not in sys.argv:
            self.save_and_export(stage, extra)
        self.sheet(poses, zoom=zoom, hide=hide, **(dict(width=840, height=520) if wide else {}))
        print("[kit] DONE", self.name)


def _hemisphere(n):
    out = []
    for i in range(n):
        z = (i + 0.5) / n
        a = i * 2.399963
        r = math.sqrt(1 - z * z)
        out.append(V((math.cos(a) * r, math.sin(a) * r, z)))
    return out


def _occlusion(co, nrm, bvh, dirs, reach, scale):
    q = nrm.to_track_quat("Z", "Y") if nrm.length > 1e-6 else Quaternion()
    o = co + nrm * 0.004 * scale
    occ = 0.0
    for d in dirs:
        h = bvh.ray_cast(o, q @ d, reach)
        if h[0] is not None:
            occ += 1 - h[3] / reach
    return min(1.0, occ / len(dirs) * 1.7)


def _paint(co, nrm, bvh, dirs, reach, top, part, seed, scale):
    """Occlusion, ground shade and dry-brush streaks as a linear colour multiplier."""
    occ = _occlusion(co, nrm, bvh, dirs, reach, scale) * part["ao"]
    p = V((co.x * 9, co.y * 9, co.z * 2.6)) / scale + seed
    streak = noise.noise(p) * 0.10 + noise.noise(p * 3.1) * 0.05
    ground = 0.80 + 0.20 * min(1.0, max(0.0, co.z / (top * 0.45)))
    lift = 0.90 + 0.10 * max(0.0, nrm.z)
    val = (1 + streak - 0.06) * ground * lift
    cool = V((0.40, 0.38, 0.52))
    c = V((1, 1, 1)).lerp(cool, occ) * val
    if part["tint"]:
        t = part["tint"](co, nrm)
        c = V((c.x * t[0], c.y * t[1], c.z * t[2]))
    return tuple(max(0.02, min(1.0, x)) for x in c)


# --------------------------------------------------------------- rendering

def cel_material(name, color, glow=0.0, metallic=0.0, rough=0.85, shadow=(0.34, 0.32, 0.42)):
    """Principled output for FBX export plus an EEVEE cel output matching the Unity shader."""
    m = bpy.data.materials.new(name)
    lin = core.srgb_hex_to_linear(color)
    m.diffuse_color = lin
    m.use_backface_culling = True
    nt = m.node_tree
    pbsdf = nt.nodes["Principled BSDF"]
    out = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial")
    out.target = "CYCLES"
    pbsdf.inputs["Base Color"].default_value = lin
    pbsdf.inputs["Roughness"].default_value = rough
    pbsdf.inputs["Metallic"].default_value = metallic
    if glow:
        pbsdf.inputs["Emission Color"].default_value = lin
        pbsdf.inputs["Emission Strength"].default_value = glow
    N, L = nt.nodes.new, nt.links.new
    att = N("ShaderNodeVertexColor")
    att.layer_name = "Paint"
    base = N("ShaderNodeMix")
    base.data_type, base.blend_type = "RGBA", "MULTIPLY"
    base.inputs[0].default_value = 1.0
    base.inputs[6].default_value = lin
    L(att.outputs[0], base.inputs[7])
    em = N("ShaderNodeEmission")
    if glow:
        em.inputs[0].default_value = lin
        em.inputs[1].default_value = 1.0 + glow * 0.25
    else:
        dif = N("ShaderNodeBsdfDiffuse")
        s2r = N("ShaderNodeShaderToRGB")
        ramp = N("ShaderNodeMapRange")
        ramp.interpolation_type = "SMOOTHSTEP"
        ramp.inputs["From Min"].default_value = 0.16
        ramp.inputs["From Max"].default_value = 0.34
        mix = N("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        band = N("ShaderNodeMix")
        band.data_type = "RGBA"
        band.inputs[6].default_value = (*shadow, 1)
        band.inputs[7].default_value = (1.12, 1.08, 1.0, 1)
        dif.inputs[0].default_value = (0.8, 0.8, 0.8, 1)
        L(dif.outputs[0], s2r.inputs[0])
        L(s2r.outputs[0], ramp.inputs[0])
        L(ramp.outputs[0], band.inputs[0])
        L(base.outputs[2], mix.inputs[6])
        L(band.outputs[2], mix.inputs[7])
        L(mix.outputs[2], em.inputs[0])
    o2 = N("ShaderNodeOutputMaterial")
    o2.target = "EEVEE"
    L(em.outputs[0], o2.inputs[0])
    return m


def _ink_material():
    m = bpy.data.materials.new("_InkHull")
    m.use_backface_culling = True
    nt = m.node_tree
    nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = (0.0045, 0.0048, 0.0065, 1)
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(e.outputs[0], o.inputs[0])
    return m


def render_sheet(model, poses, zoom, width, height, hide):
    import numpy as np
    sc = bpy.context.scene
    meshes = [o for o in model.objects if o.type == "MESH" and o.name not in hide]
    for o in model.objects:
        if o.type == "MESH" and o.name in hide:
            o.hide_render = True
    ink = _ink_material()
    for o in meshes:
        n = len(o.data.materials)
        o.data.materials.append(ink)
        s = o.modifiers.new("Ink", "SOLIDIFY")
        s.thickness = 0.0065 * model.scale
        s.offset = 1.0
        s.use_flip_normals = True
        s.use_rim = False
        s.material_offset = n
    for o in list(sc.objects):
        if o.type == "LIGHT":
            o.hide_render = True
    sun = bpy.data.objects.new("_Key", bpy.data.lights.new("_Key", "SUN"))
    sun.data.energy = 3.2
    sun.data.angle = 0.02
    sc.collection.objects.link(sun)
    w = bpy.data.worlds.new("_W")
    sc.world = w
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.045, 0.048, 0.056, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    cam = bpy.data.objects.new("_Cam", bpy.data.cameras.new("_Cam"))
    sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    sc.camera = cam
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.use_freestyle = False
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "Standard"
    sc.eevee.taa_render_samples = 12
    sc.render.resolution_x, sc.render.resolution_y = width, height
    pts = [o.matrix_world @ v.co for o in meshes for v in o.data.vertices]
    lo = V([min(p[i] for p in pts) for i in range(3)])
    hi = V([max(p[i] for p in pts) for i in range(3)])
    mid = (lo + hi) / 2
    span = max((hi.z - lo.z), max(hi.x - lo.x, hi.y - lo.y) * height / width) * zoom * max(1.0, width / height)
    shots = [("rest", 1, -28, 8), ("rest", 1, 152, 8), ("rest", 1, -90, 4), ("rest", 1, -45, 38)]
    shots += [(p + (-35, 20))[:4] if len(p) == 2 else p for p in poses]
    tiles = []
    tmp = os.path.join(bpy.app.tempdir, "tile.png")
    for clip, fr, yaw, pitch in shots:
        if model.arm:
            ad = model.arm.animation_data or model.arm.animation_data_create()
            if clip == "rest":
                ad.action = None
                for pb in model.arm.pose.bones:
                    pb.matrix_basis = Matrix.Identity(4)
            else:
                ad.action = bpy.data.actions[clip]
            sc.frame_set(fr)
        y, p = math.radians(yaw), math.radians(pitch)
        d = V((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))
        cam.location = mid + d * 12
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        cam.data.ortho_scale = span * (1.12 if clip != "rest" else 1.0)
        ld = Matrix.Rotation(math.radians(-42), 3, "Z") @ V((d.x, d.y, 0)).normalized() + V((0, 0, 0.95))
        sun.rotation_euler = (-ld).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(tmp, check_existing=False)
        a = np.empty(width * height * 4, dtype=np.float32)
        im.pixels.foreach_get(a)
        tiles.append(a.reshape(height, width, 4))
        bpy.data.images.remove(im)
    cols = 2 if width > height else 4
    while len(tiles) % cols:
        tiles.append(np.full((height, width, 4), (0.05, 0.05, 0.06, 1), dtype=np.float32))
    rows = [np.concatenate(tiles[i:i + cols], axis=1) for i in range(0, len(tiles), cols)]
    full = np.concatenate(rows[::-1], axis=0)
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    im = bpy.data.images.new("sheet", full.shape[1], full.shape[0])
    im.pixels.foreach_set(full.ravel())
    im.filepath_raw = os.path.join(PREVIEW_DIR, model.name + ".png")
    im.file_format = "PNG"
    im.save()


# --------------------------------------------------------------- humanoids

def humanoid_bones(weapon=True):
    b = {
        "Root": ((0, 0, 0), (0, 0, 0.2), None),
        "Hips": ((0, 0.01, 0.92), (0, 0.01, 1.04), "Root"),
        "Spine": ((0, 0.01, 1.04), (0, 0.0, 1.20), "Hips"),
        "Chest": ((0, 0.0, 1.20), (0, 0.005, 1.43), "Spine"),
        "Neck": ((0, 0.005, 1.43), (0, -0.005, 1.51), "Chest"),
        "Head": ((0, -0.005, 1.51), (0, -0.005, 1.78), "Neck"),
    }
    for t, s in (("L", 1), ("R", -1)):
        b[f"UpperArm.{t}"] = ((s * 0.19, 0.0, 1.395), (s * 0.355, 0.012, 1.185), "Chest")
        b[f"LowerArm.{t}"] = ((s * 0.355, 0.012, 1.185), (s * 0.505, -0.018, 0.995), f"UpperArm.{t}")
        b[f"Hand.{t}"] = ((s * 0.505, -0.018, 0.995), (s * 0.59, -0.035, 0.885), f"LowerArm.{t}")
        b[f"UpperLeg.{t}"] = ((s * 0.095, 0.01, 0.92), (s * 0.108, -0.012, 0.52), "Hips")
        b[f"LowerLeg.{t}"] = ((s * 0.108, -0.012, 0.52), (s * 0.115, 0.02, 0.11), f"UpperLeg.{t}")
        b[f"Foot.{t}"] = ((s * 0.115, 0.02, 0.11), (s * 0.125, -0.16, 0.03), f"LowerLeg.{t}")
    if weapon:
        b["Sword.R"] = (GRIP_R, tuple(V(GRIP_R) + V((0, -0.6, 0))), "Hand.R")
    return b


ARM_DIR = V((0.612, -0.09, -0.785)).normalized()     # left arm, wrist to knuckles
GRIP_L = tuple(V((0.505, -0.018, 0.995)) + ARM_DIR * 0.085 + V((-0.785, 0, -0.612)) * 0.030)
GRIP_R = (-GRIP_L[0], GRIP_L[1], GRIP_L[2])
ARM_BONES = ["UpperArm.L", "LowerArm.L"]
LEG_BONES = ["Hips", "UpperLeg.L", "LowerLeg.L"]


def fist_left(size=1.0, open_hand=False):
    """Left hand; fingers close around an axis that runs front to back."""
    z = ARM_DIR
    y = V((-0.785, 0, -0.612)).normalized()            # towards the palm
    x = V((0, -1, 0))
    o = V((0.505, -0.018, 0.995))
    at = (lambda a, b, c: tuple(o + (x * a + y * b + z * c) * size))
    g = tube([at(0, 0, -0.03), at(0, 0, 0.03), at(0, 0, 0.075)], [(0.026, 0.024), (0.022, 0.038), (0.018, 0.042)], up=x)
    for i, a in enumerate((-0.033, -0.011, 0.011, 0.033)):
        r = 0.0125 - 0.0012 * abs(i - 1.6)
        if open_hand:
            pts = [at(a, 0, 0.07), at(a * 1.2, 0.006, 0.105), at(a * 1.35, 0.02, 0.14)]
        elif HADES:                                      # tight fist, no gap in the silhouette
            pts = [at(a, -0.002, 0.066), at(a, 0.004, 0.100), at(a, 0.032, 0.106), at(a, 0.042, 0.080), at(a, 0.026, 0.058)]
        else:
            pts = [at(a, -0.002, 0.07), at(a, 0.006, 0.108), at(a, 0.040, 0.118), at(a, 0.056, 0.090), at(a, 0.045, 0.070)]
        g = g + tube(pts, r, seg=8, sub=2)
    thumb = [at(0.030, 0.008, 0.020), at(0.050, 0.030, 0.050), at(0.036, 0.052, 0.078)]
    if HADES and not open_hand:
        g = g + ball(at(0, 0.022, 0.078), (0.036 * size, 0.024 * size, 0.026 * size))
        thumb = [at(0.030, 0.008, 0.020), at(0.046, 0.026, 0.050), at(0.022, 0.048, 0.080), at(0.002, 0.050, 0.090)]
    g = g + tube(thumb, [0.015, 0.014, 0.011, 0.009][:len(thumb)], seg=8, sub=3)
    return fuse(g, 0.0055, 2, 1100)


def add_face(m, skin="skin", ink="hair", white="sclera", jaw=1.0, stern=1.0):
    """Head, ears, eyes, brows and mouth on the shared head bone. Returns the skin Geo."""
    ears = tube([(0.098, 0.012, 1.632), (0.112, 0.020, 1.618), (0.108, 0.012, 1.588), (0.094, 0.004, 1.572)], [0.012, 0.016, 0.013, 0.008], seg=8).both()
    g = join([                                           # planes of the face, cut like a woodblock
        ball((0, 0.012, 1.648), (0.100, 0.118, 0.118)),
        hull([(s * x * (jaw if z < 1.57 else 1), y, z) for s in (1, -1) for x, y, z in (
            (0.084, -0.050, 1.662), (0.066, -0.096, 1.640), (0.046, -0.102, 1.700), (0.080, -0.070, 1.592), (0.070, -0.010, 1.545), (0.062, 0.040, 1.565),
            (0.040, -0.098, 1.560), (0.026, -0.110, 1.538), (0.021, -0.108, 1.502), (0.018, -0.070, 1.494), (0.030, -0.112, 1.590))]),
        hull([(0.009, -0.100, 1.632), (-0.009, -0.100, 1.632), (0.0, -0.119, 1.622), (0.0, -0.143, 1.574), (0.007, -0.138, 1.570), (-0.007, -0.138, 1.570),
              (0.017, -0.104, 1.568), (-0.017, -0.104, 1.568), (0.0, -0.104, 1.560)]),
        hull([(s * x, y, z) for s in (1, -1) for x, y, z in ((0.010, -0.112, 1.634), (0.040, -0.110, 1.642), (0.070, -0.086, 1.638), (0.066, -0.080, 1.624), (0.012, -0.100, 1.622))]),
        hull([(s * x, y, z) for s in (1, -1) for x, y, z in ((0.018, -0.106, 1.545), (0.0, -0.121, 1.543), (0.012, -0.116, 1.529), (0.014, -0.100, 1.522))]),
        tube([(0, 0.022, 1.42), (0, 0.012, 1.50), (0, 0.010, 1.58)], [0.056, 0.050, 0.056]), ears,
    ]) if HADES else join([
        ball((0, 0.012, 1.645), (0.103, 0.120, 0.122)),
        ball((0, -0.035, 1.570), (0.080 * jaw, 0.078, 0.078)),
        ball((0, -0.070, 1.515), (0.036 * jaw, 0.034, 0.028)),
        ball((0.052, -0.058, 1.575), (0.032, 0.036, 0.036)).both(),
        tube([(0, -0.104, 1.622), (0, -0.114, 1.592), (0, -0.124, 1.573), (0, -0.106, 1.562)], [0.007, 0.009, 0.0105, 0.007], seg=8),
        ball((0, -0.102, 1.535), (0.026, 0.012, 0.012)),
        tube([(0, 0.022, 1.42), (0, 0.012, 1.50), (0, 0.010, 1.58)], [0.060, 0.053, 0.060]),
        tube([(0.098, 0.012, 1.632), (0.112, 0.020, 1.618), (0.108, 0.012, 1.588), (0.094, 0.004, 1.572)], [0.012, 0.016, 0.013, 0.008], seg=8).both(),
    ])
    head = fuse(g, 0.0065, 1 if HADES else 3, 3200)

    def flush(c, n):
        if HADES:
            return (1, 1, 1)
        ck = max(0.0, 1 - (V((abs(c.x) - 0.055, c.y + 0.095, c.z - 1.568))).length / 0.045)
        return (1, 1 - 0.28 * ck, 1 - 0.26 * ck)
    m.add(head, skin, ["Head", "Neck"], tint=flush)
    s = Surface(head)
    for sx in (1, -1):
        c, n = s.hit((sx * 0.041, -1, 1.602), (0, 1, 0))
        if HADES:                                        # narrow eyes under heavy ink lids
            m.add(ball(c + V((0, 0.003, 0)), (0.0190, 0.008, 0.0090), (0, sx * -9, sx * 24)), white, "Head", ao=0)
            m.add(ball(c + V((sx * -0.003, -0.0045, 0.0008)), (0.0074, 0.0040, 0.0086), (0, 0, sx * 20)), ink, "Head", ao=0)
            m.add(s.line([(sx * 0.018, -1, 1.603), (sx * 0.032, -1, 1.6130), (sx * 0.050, -1, 1.6140), (sx * 0.070, -1, 1.6090)], [0.0022, 0.0052, 0.0058, 0.0012], lift=0.004), ink, "Head", ao=0)
            m.add(s.line([(sx * 0.030, -1, 1.5925), (sx * 0.044, -1, 1.5915), (sx * 0.058, -1, 1.5965)], [0.0006, 0.0018, 0.0008], lift=0.003), ink, "Head", ao=0)
            m.add(s.line([(sx * 0.013, -1, 1.640 - 0.014 * stern), (sx * 0.034, -1, 1.648 - 0.011 * stern), (sx * 0.056, -1, 1.646 - 0.002 * stern), (sx * 0.078, -1, 1.628 + 0.008 * stern)], [0.0062, 0.0078, 0.0058, 0.0010], lift=0.003), ink, "Head", ao=0)
            continue
        m.add(ball(c + n * -0.004, (0.0215, 0.009, 0.0135), (0, sx * 6, sx * 20)), white, "Head", ao=0.2)
        m.add(ball(c + V((sx * -0.002, -0.0045, 0.0005)), (0.0098, 0.0050, 0.0122), (0, 0, sx * 16)), ink, "Head", ao=0)
        if HD:
            m.add(ball(c + V((sx * -0.002 - 0.0032, -0.0088, 0.0050)), (0.0022, 0.0012, 0.0026)), white, "Head", ao=0)
        lid = [(sx * 0.019, -1, 1.607), (sx * 0.032, -1, 1.6165), (sx * 0.050, -1, 1.6155), (sx * 0.065, -1, 1.6055)]
        m.add(s.line(lid, [0.0018, 0.0042, 0.0046, 0.002], lift=0.004), ink, "Head", ao=0)
        brow = [(sx * 0.016, -1, 1.631), (sx * 0.036, -1, 1.641), (sx * 0.056, -1, 1.643), (sx * 0.074, -1, 1.632)]
        m.add(s.line(brow, [0.0055, 0.0068, 0.0055, 0.002], lift=0.002), ink, "Head", ao=0)
    m.add(s.line([(-0.022, -1, 1.5365), (0, -1, 1.5345), (0.024, -1, 1.5385)], [0.0012, 0.0024, 0.0012], lift=0.0005), ink, "Head", ao=0)
    return head


def add_hair(m, mat="hair", seed=4, sweep=0.35, length=1.0, spike=1.0, fringe=30, bone="Head"):
    """Layered tapered locks: nape row, side/fringe row and a loose crown row."""
    rnd = random.Random(seed)
    c0 = V((0, 0.014, 1.652))
    rad = V((0.112, 0.130, 0.128))

    def on(az, el, k=1.0):
        a, e = math.radians(az), math.radians(el)
        return c0 + V((math.sin(a) * math.cos(e) * rad.x, -math.cos(a) * math.cos(e) * rad.y, math.sin(e) * rad.z)) * k

    cap = fuse(ball(c0 + V((0, 0.012, 0.012)), (0.106, 0.120, 0.118)), 0.012, 2, 500)
    cap = Geo(cap.v, [f for f in cap.f if _cap_keep(sum((cap.v[i] for i in f), V()) / len(f))])
    m.add(cap, mat, bone)

    def lock(az, e0, e1, tip, w, flick, k=1.03, root=0.97):
        shift = sweep * 26
        pts = [on(az, e0, root), on(az + shift * 0.3, (e0 * 0.55 + e1 * 0.45), k + 0.05), on(az + shift * 0.8, e1, k + 0.03)]
        end = on(az + shift * 1.3, tip, k + flick * spike)
        pts.append(end)
        up = (pts[1] - c0).normalized()
        shade = rnd.uniform(0.72, 1.0)
        m.add(tube(pts, [(w * 0.75, 0.014), (w, 0.019), (w * 0.8, 0.014), (0.002, 0.002)], seg=5 if HADES else 8, sub=4, up=up),
              mat, bone, tint=lambda c, n, s=shade: (s, s, s))

    if HADES:                                            # few broad wedges, swept to one side, with sharp tips
        def wedge(az, e0, e1, tip, w, out, drift, k=1.05, root=1.0):
            pts = [on(az, e0, root), on(az + drift * 0.3, e0 * 0.5 + e1 * 0.5, k + 0.09), on(az + drift * 0.7, e1, k + 0.07), on(az + drift, tip, k + out * spike)]
            s = rnd.uniform(0.75, 1.0)
            m.add(tube(pts, [(w * 0.55, 0.018), (w, 0.028), (w * 0.72, 0.020), (0.0015, 0.0015)], seg=4, sub=4, up=(pts[1] - c0).normalized()),
                  mat, bone, tint=lambda c, n: (s, s, s))
        d = math.copysign(1, sweep)
        for i, az in enumerate((96, 122, 148, 174, 200, 226, 252, 268)):
            wedge(az, 45, -8, -40 * length - 8 * (i % 2), 0.046, 0.16 + 0.10 * (i % 2), 10 * d)
        for az, tip, w in ((-88, -14, 0.034), (-70, 4, 0.036), (70, 4, 0.036), (88, -14, 0.034)):
            wedge(az, 60, 22, tip * length, w, 0.10, 6 * d)
        for az, tip, w, out in ((-54, fringe - 27, 0.042, 0.10), (-32, fringe - 18, 0.044, 0.13), (-8, fringe - 23, 0.046, 0.15), (16, fringe - 14, 0.044, 0.13), (40, fringe - 25, 0.042, 0.10)):
            wedge(az, 78, 46, tip, w, out, 22 * d, 1.08)
        for i in range(9):
            wedge(i * 40 + 12, 84, 58, 34 + 9 * (i % 3), 0.050, 0.20 + 0.09 * (i % 3), 20 * d, 1.10, 1.14)
        m.add(ball(on(0, 90, 1.02), (0.060, 0.070, 0.026)), mat, bone)
        return
    for i in range(11):                                  # nape and back
        az = 85 + i * 19 + rnd.uniform(-4, 4)
        back = 1 - abs(180 - az) / 100
        lock(az, 40, -18 - 14 * back, (-40 - 18 * back) * length, 0.034, 0.13 + rnd.uniform(0, 0.13))
    for i in range(13):                                  # temples and fringe
        az = -100 + i * 200 / 12 + rnd.uniform(-3, 3)
        front = max(0.0, 1 - abs(az) / 62)
        lock(az, 74, (12 + 26 * front), (-14 + (fringe - 14 + 16) * front) * (1 if front else length), 0.030, 0.07 + rnd.uniform(0, 0.09), 1.06)
    for i in range(12):                                  # crown
        az = i * 30 + rnd.uniform(-9, 9)
        lock(az, 86, 56, 27 + rnd.uniform(-10, 10), 0.040, 0.10 + rnd.uniform(0, 0.12), 1.09, 1.17 if HD else 0.97)
    if HD and not HADES:                                 # loose strands break up the big locks
        m.add(ball(on(0, 90, 1.02), (0.066, 0.076, 0.030)), mat, bone)
        for i in range(46):
            az = i * 360 / 46 + rnd.uniform(-4, 4)
            front = max(0.0, 1 - min(az, 360 - az) / 62)
            lock(az, 88, 40 + 8 * front, (rnd.uniform(-26, 18) if front == 0 else fringe + rnd.uniform(-8, 14)), rnd.uniform(0.007, 0.013), (0.03 + rnd.uniform(0, 0.10)) / max(1.0, spike), 1.10, 1.18)


def _cap_keep(c):
    front = -(c.y - 0.014)
    return c.z > 1.60 + max(0.0, front) * 0.75


def add_legs(m, cloth, tris=3200):
    """Fused trousers from waist to shin."""
    leg = tube([(0.085, 0.012, 0.93), (0.100, 0.006, 0.78), (0.106, -0.008, 0.62), (0.109, -0.012, 0.52),
                (0.113, 0.006, 0.38), (0.116, 0.014, 0.24)],
               [(0.092, 0.105), (0.088, 0.098), (0.073, 0.080), (0.066, 0.070), (0.066, 0.072), (0.060, 0.064)])
    folds = join([tube([(0.055, -0.05, z), (0.108, -0.075, z - 0.012), (0.165, -0.03, z + 0.008)], [0.004, 0.012, 0.004], seg=6)
                  for z in (0.565, 0.475)])
    crease = tube([(0.02, -0.085, 0.80), (0.09, -0.088, 0.845), (0.16, -0.04, 0.88)], [0.004, 0.012, 0.004], seg=6)
    pelvis = ball((0, 0.012, 0.93), (0.158, 0.112, 0.105))
    seat = ball((0.068, 0.055, 0.885), (0.080, 0.075, 0.085))
    g = fuse((leg + folds + crease + seat).both() + pelvis, 0.011, 4, tris)
    m.add(g, cloth, ["Hips", "UpperLeg.L", "LowerLeg.L", "UpperLeg.R", "LowerLeg.R"])


def add_boots(m, leather, sole, metal):
    shaft = tube([(0.116, 0.018, 0.30), (0.116, 0.018, 0.20), (0.115, 0.018, 0.12), (0.115, 0.012, 0.06)],
                 [(0.072, 0.078), (0.066, 0.072), (0.058, 0.066), (0.056, 0.070)])
    foot = tube([(0.115, 0.055, 0.055), (0.117, -0.02, 0.065), (0.121, -0.10, 0.052), (0.124, -0.165, 0.042)],
                [(0.048, 0.050), (0.052, 0.058), (0.058, 0.044), (0.046, 0.032)], up=(0, 0, 1))
    boot = fuse(shaft + foot, 0.009, 4, 1500)
    skin = Surface(boot)
    m.mirror_add(boot, leather, ["LowerLeg.L", "Foot.L"])
    m.mirror_add(tube([(0.116, 0.018, 0.312), (0.116, 0.018, 0.262)], [(0.082, 0.088), (0.076, 0.082)], seg=18, sub=2), leather, "LowerLeg.L",
                 tint=lambda c, n: (0.78, 0.76, 0.76))
    m.mirror_add(tube([(0.115, 0.082, 0.014), (0.116, 0.0, 0.014), (0.122, -0.10, 0.014), (0.125, -0.185, 0.016)],
                      [(0.044, 0.014), (0.050, 0.014), (0.062, 0.014), (0.044, 0.013)], up=(0, 0, 1)), sole, "Foot.L")
    for z, tilt in ((0.205, 0), (0.135, 0.012)):
        loop = [(0.115 + math.cos(a) * (0.066 + z * 0.02), 0.014 + math.sin(a) * (0.073 + z * 0.02), z + math.sin(a) * tilt)
                for a in [k * math.pi / 5 for k in range(10)]]
        loop = [tuple(p + n * 0.002) for p, n in (skin.nearest(q) for q in loop)]
        m.mirror_add(tube(loop, (0.0045, 0.012), seg=6, sub=2, closed=True, up=(0, 0, 1)), sole, ["LowerLeg.L", "Foot.L"])
        p, n = skin.nearest((0.20, -0.02, z))
        m.mirror_add(box(p + n * 0.005, (0.012, 0.032, 0.030), (0, 0, 12), 0.004), metal, "LowerLeg.L")

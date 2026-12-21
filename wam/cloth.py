"""Clothing generator: fitted garment grids + cloth pin contract.

The ``clothing`` section authors outfits made of *pieces*. Each piece is
generated as its own mesh, never merged into the body: a regular quad grid
(rows down the garment, cols around it) shrink-wrapped onto the body parts it
names with a fixed clearance, so the rest shape sits just off the body surface
everywhere — which is what a cloth solver needs to behave accurately.

Two wrap modes:

* ``top=`` / ``bottom=`` — a vertical-axis wrap. Each row is a horizontal
  cross-section of the covered body parts at that height; the garment radius
  around the section centroid is the section's support function plus
  ``clearance``. Torso garments, skirts, cloaks.
* ``bones=a..b`` — a limb-axis wrap. Rows follow the bone chain, each section
  is a plane perpendicular to the chain tangent. Sleeves, trouser legs.

Pins are taken from the body itself: every pinned garment vertex copies the
dominant bone of the nearest covered body vertex (its authored skin weights),
so the pin points are the character's own — shoulders pin to the chest, a
sleeve cap pins to the upper arm, and they follow animation without any
hand-placed anchors. Vertex colour red > 0.5 marks pinned vertices, which is
the mask the Unity tinyNeDO cloth solver reads.

Outputs per outfit (written by :func:`export_outfit`):

* ``<prefix>_outfit_<name>.gltf`` — static garment mesh (COLOR_0 pin mask)
* ``<prefix>_outfit_<name>.json`` — cloth manifest for Unity: mesh in Unity
  space (metres), pin points (vertex, bone, weight), fabric parameters.
"""
from __future__ import annotations

import base64
import json
import math

import numpy as np

from .gltf import BufferBuilder
from .mesh import PathSampler, _frame, mat_rgb
from .parser import WamError
from .skeleton import chain_bones

DEFAULT_FABRIC = dict(stretch=30.0, shear=30.0, bend=1.2, wind=1.0,
                      gravity=9.81, density=0.25)


# --------------------------------------------------------------------------
# geometry helpers
# --------------------------------------------------------------------------

def _tri_plane_points(tris, axis_y=None, origin=None, normal=None):
    """Sample points where triangles cross a plane.

    ``axis_y`` gives the horizontal plane y = const; otherwise the plane is
    (p - origin) . normal = 0. Returns an (m, 3) array of points (deduplicated
    to a tolerance) or an empty array.
    """
    a = tris[:, 0]
    b = tris[:, 1]
    c = tris[:, 2]
    if axis_y is not None:
        da = a[:, 1] - axis_y
        db = b[:, 1] - axis_y
        dc = c[:, 1] - axis_y
    else:
        n = normal / max(np.linalg.norm(normal), 1e-12)
        da = (a - origin) @ n
        db = (b - origin) @ n
        dc = (c - origin) @ n
    pts = []
    for (p, dp), (q, dq) in (((a, da), (b, db)), ((b, db), (c, dc)),
                             ((c, dc), (a, da))):
        # A vertex sitting exactly on the plane counts as crossing, so a
        # section taken at a ring height is not empty.
        cross = ((dp <= 0) & (dq > 0)) | ((dq <= 0) & (dp > 0))
        if not np.any(cross):
            continue
        t = dp[cross] / (dp[cross] - dq[cross])
        pts.append(p[cross] + (q[cross] - p[cross]) * t[:, None])
    if not pts:
        return np.zeros((0, 3))
    out = np.concatenate(pts)
    # dedupe so a shared edge crossed twice does not bias the centroid
    key = np.round(out * 1e4).astype(np.int64)
    _, idx = np.unique(key, axis=0, return_index=True)
    return out[np.sort(idx)]


def _support_radius(points2d, dirs):
    """Support function of a 2D point cloud: max projection per direction."""
    return np.max(points2d @ dirs.T, axis=0)


def _parse_pins(spec, rows):
    """`top:2`, `bottom:1`, `row:0.5:1` (row fraction + count), `none`."""
    if spec is None:
        spec = "top:2"
    if str(spec).strip().lower() == "none":
        return set()
    pinned = set()
    for item in str(spec).split(","):
        item = item.strip()
        if not item:
            continue
        kind, _, arg = item.partition(":")
        if kind == "top":
            n = int(float(arg or 1))
            pinned |= set(range(0, min(n, rows)))
        elif kind == "bottom":
            n = int(float(arg or 1))
            pinned |= set(range(max(0, rows - n), rows))
        elif kind == "row":
            frac, _, count = arg.partition(":")
            r = int(round(float(frac) * (rows - 1)))
            n = int(float(count or 1))
            pinned |= set(range(r, min(r + n, rows)))
        elif kind == "all":
            pinned |= set(range(rows))
        else:
            raise WamError("pins=%r: expected top:N, bottom:N, row:frac:N or "
                           "none" % spec)
    return pinned


def _resolve_cover(mesh, cover, suffix):
    """Map cover=<part> names to part_ranges keys for one side.

    A mirrored piece names the unsuffixed part (`cover=arm`) and each side
    resolves to its own copy. A non-mirrored piece may name a mirrored pair
    unsuffixed too, which covers both sides (a skirt over both legs).
    """
    names = []
    ranges = mesh.part_ranges
    for raw in cover:
        cands = ([raw + suffix] if suffix else []) + [raw]
        if not suffix:
            cands += [raw + ".l", raw + ".r"]
        hit = [c for c in cands if c in ranges]
        if hit:
            names.extend(hit)
            continue
        known = ", ".join(sorted(k for k in ranges if not k.startswith("__")))
        raise WamError("cover=%r names no body part%s — parts are: %s"
                       % (raw, (" on side %s" % suffix) if suffix else "",
                          known))
    # a mirrored piece must not wrap both sides
    if suffix:
        names = [n for n in names if not (n.endswith(".l") or n.endswith(".r"))
                 or n.endswith(suffix)]
    return names


def _part_tris(mesh, names):
    """Triangles whose three vertices all belong to the named parts."""
    V, T, _ = mesh.arrays()
    mask = np.zeros(len(V), dtype=bool)
    for n in names:
        lo, hi = mesh.part_ranges[n]
        mask[lo:hi] = True
    keep = mask[T[:, 0]] & mask[T[:, 1]] & mask[T[:, 2]]
    return V[T[keep]], T[keep], mask


def _point_tri_distance(p, a, b, c):
    """Distance from points p (m,3) to one triangle (a, b, c).

    Vectorised Ericson closest-point-on-triangle; the face region is the
    barycentric clamp and each edge/vertex region overrides it.
    """
    ab = b - a
    ac = c - a
    ap = p - a
    d1 = ap @ ab
    d2 = ap @ ac
    bp = p - b
    d3 = bp @ ab
    d4 = bp @ ac
    cp = p - c
    d5 = cp @ ab
    d6 = cp @ ac
    va = d3 * d6 - d5 * d4
    vb = d5 * d2 - d1 * d6
    vc = d1 * d4 - d3 * d2
    denom = va + vb + vc
    denom = np.where(np.abs(denom) < 1e-20, 1e-20, denom)
    v = vb / denom
    w = vc / denom
    closest = a + ab * v[:, None] + ac * w[:, None]
    best = np.linalg.norm(p - closest, axis=1)

    def _safe(x):
        return np.where(np.abs(x) < 1e-20, 1e-20, x)

    mA = (d1 <= 0) & (d2 <= 0)
    best = np.where(mA, np.linalg.norm(ap, axis=1), best)
    mB = (d3 >= 0) & (d4 <= d3)
    best = np.where(mB, np.linalg.norm(bp, axis=1), best)
    mC = (d6 >= 0) & (d5 <= d6)
    best = np.where(mC, np.linalg.norm(cp, axis=1), best)
    mAB = (vc <= 0) & (d1 >= 0) & (d3 <= 0)
    t_ab = np.clip(d1 / _safe(d1 - d3), 0, 1)
    best = np.where(mAB, np.linalg.norm(p - (a + ab * t_ab[:, None]), axis=1), best)
    mAC = (vb <= 0) & (d2 >= 0) & (d6 <= 0)
    t_ac = np.clip(d2 / _safe(d2 - d6), 0, 1)
    best = np.where(mAC, np.linalg.norm(p - (a + ac * t_ac[:, None]), axis=1), best)
    mBC = (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0)
    t_bc = np.clip((d4 - d3) / _safe((d4 - d3) + (d5 - d6)), 0, 1)
    best = np.where(mBC, np.linalg.norm(p - (b + (c - b) * t_bc[:, None]), axis=1), best)
    return best


def _distance_to_body(verts, body_tris):
    """Minimum distance from each vertex to the covered body surface."""
    out = np.full(len(verts), np.inf)
    if len(body_tris) == 0:
        return out
    a = body_tris[:, 0]
    b = body_tris[:, 1]
    c = body_tris[:, 2]
    for ti in range(len(body_tris)):
        d = _point_tri_distance(verts, a[ti], b[ti], c[ti])
        out = np.minimum(out, d)
    return out


# --------------------------------------------------------------------------
# piece generation
# --------------------------------------------------------------------------

def _build_piece(model, bones, mesh, outfit, piece, suffix, reflect):
    rows = int(piece.get("rows", 10))
    cols = int(piece.get("cols", 20))
    clearance = float(piece.get("clearance", 0.012))
    cover = _resolve_cover(mesh, piece["cover"], suffix)
    body_tris, tri_idx, cover_mask = _part_tris(mesh, cover)
    if len(body_tris) == 0:
        raise WamError("piece %r: cover=%s has no triangles"
                       % (piece["name"], "+".join(cover)))
    V, T, _ = mesh.arrays()

    if "arc" in piece:
        lo, hi = piece["arc"]
        closed = False
        thetas = np.radians(np.linspace(lo, hi, cols))
    else:
        closed = True
        thetas = np.radians(np.arange(cols) * (360.0 / cols))
    dirs2 = np.stack([np.cos(thetas), np.sin(thetas)], axis=1)

    grid = np.zeros((rows, cols, 3))
    centers = np.zeros((rows, 3))
    frames = []
    if "bones" in piece:
        chain = chain_bones(bones, piece["bones"][0], piece["bones"][1], suffix)
        pts = [chain[0].head] + [b.tail for b in chain]
        if piece.get("drop"):
            d = pts[-1] - pts[-2]
            n = np.linalg.norm(d)
            if n > 1e-9:
                pts = pts + [pts[-1] + d / n * float(piece["drop"])]
        sampler = PathSampler(pts)
        t0 = float(piece.get("t0", 0.0))
        t1 = float(piece.get("t1", 1.0))
        ts = t0 + (t1 - t0) * np.arange(rows) / max(rows - 1, 1)
        for i, t in enumerate(ts):
            c = sampler.point(float(t))
            tang = sampler.tangent(float(t))
            side, depth = _frame(tang)
            sec = _tri_plane_points(body_tris, origin=c, normal=tang)
            if len(sec) < 3:
                raise WamError(
                    "piece %r: the covered parts cross no plane at t=%.2f "
                    "along %s..%s — is the chain the right limb?"
                    % (piece["name"], t, piece["bones"][0], piece["bones"][1]))
            rel = sec - c
            pts2 = np.stack([rel @ side, rel @ depth], axis=1)
            r = _support_radius(pts2, dirs2) + clearance
            if reflect:
                r = _support_radius(pts2, dirs2) + clearance
            grid[i] = (c[None, :] + side[None, :] * (dirs2[:, 0] * r)[:, None]
                       + depth[None, :] * (dirs2[:, 1] * r)[:, None])
            centers[i] = c
            frames.append((side, depth))
    else:
        top = float(piece["top"])
        bottom = float(piece["bottom"])
        if bottom >= top:
            raise WamError("piece %r: top=%.3f must be above bottom=%.3f"
                           % (piece["name"], top, bottom))
        ys = top + (bottom - top) * np.arange(rows) / max(rows - 1, 1)
        for i, y in enumerate(ys):
            sec = _tri_plane_points(body_tris, axis_y=float(y))
            if len(sec) < 3:
                raise WamError(
                    "piece %r: the covered parts cross no height at y=%.3f "
                    "(top=%.3f bottom=%.3f) — check the covered parts and the "
                    "height range" % (piece["name"], y, top, bottom))
            cx = float(np.mean(sec[:, 0]))
            cz = float(np.mean(sec[:, 2]))
            c = np.array([cx, y, cz])
            rel = np.stack([sec[:, 0] - cx, sec[:, 2] - cz], axis=1)
            r = _support_radius(rel, dirs2) + clearance
            grid[i] = np.stack([cx + np.cos(thetas) * r, np.full(cols, y),
                                cz + np.sin(thetas) * r], axis=1)
            centers[i] = c
            frames.append((np.array([1.0, 0.0, 0.0]),
                           np.array([0.0, 0.0, 1.0])))

    # ---- triangles (quad grid, oriented outward) --------------------------
    tris = []
    span = cols if closed else cols - 1
    for i in range(rows - 1):
        for j in range(span):
            j2 = (j + 1) % cols
            a = i * cols + j
            b = i * cols + j2
            c = (i + 1) * cols + j2
            d = (i + 1) * cols + j
            tris.append((a, b, c))
            tris.append((a, c, d))
    tris = np.array(tris, dtype=np.int32)
    flat = grid.reshape(-1, 3)
    # orient: the grid's geometric normal must point away from the row centre
    p0, p1, p2 = flat[tris[0, 0]], flat[tris[0, 1]], flat[tris[0, 2]]
    n0 = np.cross(p1 - p0, p2 - p0)
    row_of = tris[0, 0] // cols
    out0 = (p0 - centers[row_of])
    if float(n0 @ out0) < 0.0:
        tris = tris[:, [0, 2, 1]]

    # ---- vertex normals ---------------------------------------------------
    normals = np.zeros_like(flat)
    fn = np.cross(flat[tris[:, 1]] - flat[tris[:, 0]],
                  flat[tris[:, 2]] - flat[tris[:, 0]])
    for k in range(3):
        np.add.at(normals, tris[:, k], fn)
    ln = np.linalg.norm(normals, axis=1)
    ln[ln < 1e-12] = 1.0
    normals = normals / ln[:, None]

    # ---- pins: the body's own skin weights at the nearest body vertex -----
    pin_rows = _parse_pins(piece.get("pins"), rows)
    pinned = np.zeros(rows * cols, dtype=bool)
    for r_i in pin_rows:
        pinned[r_i * cols:(r_i + 1) * cols] = True
    pins = []
    cover_verts = np.where(cover_mask)[0]
    body_pos = V[cover_verts]
    for vi in np.where(pinned)[0]:
        p = flat[vi]
        d2 = np.sum((body_pos - p) ** 2, axis=1)
        nearest = cover_verts[int(np.argmin(d2))]
        skin = mesh.skin[nearest]
        if not skin:
            raise WamError("piece %r: nearest body vertex has no skin weights"
                           % piece["name"])
        bone, weight = max(skin, key=lambda nw: nw[1])
        pins.append(dict(vertex=int(vi), bone=bone,
                         weight=float(weight),
                         position=[float(x) for x in p]))

    # ---- fit measurement --------------------------------------------------
    dist = _distance_to_body(flat, body_tris)
    fit = dict(clearance=clearance, minGap=float(np.min(dist)),
               maxGap=float(np.max(dist)), meanGap=float(np.mean(dist)))

    return dict(name=piece["name"] + (".r" if reflect else suffix),
                rows=rows, cols=cols, closed=closed,
                material=piece["material"],
                verts=flat, normals=normals, tris=tris,
                pinMask=pinned, pins=pins, fit=fit,
                pinRows=sorted(pin_rows))


def build_outfits(model, bones, mesh):
    """Generate every outfit in ``model.clothing``. Returns a list of dicts."""
    outfits = []
    for outfit in model.clothing:
        pieces = []
        for piece in outfit["pieces"]:
            # A mirrored piece resolves its own side's bones and body parts
            # (`.l` and `.r` both exist in the solved skeleton), so each side
            # is fitted to its own limb rather than mirrored after the fact.
            variants = ([(".l", False), (".r", True)] if piece.get("mirror")
                        else [("", False)])
            for suffix, reflect in variants:
                pieces.append(_build_piece(model, bones, mesh, outfit, piece,
                                           suffix, reflect))
        if not pieces:
            raise WamError("outfit %r has no pieces" % outfit["name"])
        outfits.append(dict(name=outfit["name"],
                            fabric=dict(DEFAULT_FABRIC,
                                        **(outfit.get("fabric") or {})),
                            pieces=pieces))
    return outfits


# --------------------------------------------------------------------------
# export
# --------------------------------------------------------------------------

def _combine(outfit):
    """Flatten an outfit's pieces into one mesh + per-vertex piece ids."""
    verts, normals, tris, tri_mat, mats, pins = [], [], [], [], [], []
    pin_mask = []
    piece_ranges = []
    base = 0
    mat_index = {}
    for piece in outfit["pieces"]:
        verts.append(piece["verts"])
        normals.append(piece["normals"])
        tris.append(piece["tris"] + base)
        m = piece["material"]
        if m not in mat_index:
            mat_index[m] = len(mats)
            mats.append(m)
        tri_mat.append(np.full(len(piece["tris"]), mat_index[m],
                               dtype=np.int32))
        pin_mask.append(piece["pinMask"])
        for pin in piece["pins"]:
            pins.append(dict(pin, vertex=pin["vertex"] + base,
                             piece=piece["name"]))
        piece_ranges.append((piece["name"], base, base + len(piece["verts"]),
                             piece["rows"], piece["cols"]))
        base += len(piece["verts"])
    return (np.concatenate(verts), np.concatenate(normals),
            np.concatenate(tris), np.concatenate(tri_mat), mats,
            np.concatenate(pin_mask), pins, piece_ranges)


def export_outfit_gltf(path, outfit, model):
    """Write a static (unskinned) glTF for the outfit with the pin mask in COLOR_0."""
    V, N, T, M, mats, pin_mask, _, _ = _combine(outfit)
    bb = BufferBuilder()
    pos_acc = bb.add(V.astype(np.float32), 34962, 5126, "VEC3")
    nrm_acc = bb.add(N.astype(np.float32), 34962, 5126, "VEC3")
    col = np.zeros((len(V), 4), dtype=np.float32)
    col[:, 0] = pin_mask.astype(np.float32)
    col[:, 3] = 1.0
    col_acc = bb.add(col, 34962, 5126, "VEC4")
    primitives = []
    materials = []
    for mi, mname in enumerate(mats):
        idx = T[M == mi].astype(np.uint32).reshape(-1)
        if len(idx) == 0:
            continue
        i_acc = bb.add(idx, 34963, 5125, "SCALAR")
        rgb = mat_rgb(model, mname)
        primitives.append(dict(
            attributes=dict(POSITION=pos_acc, NORMAL=nrm_acc, COLOR_0=col_acc),
            indices=i_acc, material=len(primitives)))
        materials.append(dict(
            name=mname,
            pbrMetallicRoughness=dict(
                baseColorFactor=[float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0],
                metallicFactor=0.0, roughnessFactor=0.9),
            doubleSided=True))
    gltf = dict(
        asset=dict(version="2.0", generator="wam-compiler clothing"),
        scene=0, scenes=[dict(nodes=[0])],
        nodes=[dict(name="outfit_" + outfit["name"], mesh=0)],
        meshes=[dict(primitives=primitives)],
        materials=materials,
        buffers=[dict(byteLength=len(bb.data),
                      uri="data:application/octet-stream;base64,"
                          + base64.b64encode(bytes(bb.data)).decode())],
        bufferViews=bb.views, accessors=bb.accessors)
    with open(path, "w") as f:
        json.dump(gltf, f)
    return path


def export_outfit_manifest(path, outfit, model, unity=None):
    """Write the Unity cloth manifest.

    Geometry is written in Unity space — metres, +Y up, +Z forward, +X right,
    clockwise front faces — so the importer needs no axis guesswork. Pins
    carry the bone name from the body's own skin weights; the importer binds
    each to that bone's rest transform.
    """
    unity = unity or {}
    scale = float(model.height)
    V, N, T, M, mats, pin_mask, pins, piece_ranges = _combine(outfit)
    Vu = V.copy()
    Vu[:, 0] *= -1.0            # handedness flip: WAM +X left -> Unity +X right
    Nu = N.copy()
    Nu[:, 0] *= -1.0
    Tu = T[:, [0, 2, 1]]        # mirrored winding for left-handed front faces

    def uv_for(piece_name, rows, cols, closed):
        return None

    manifest = dict(
        schema=1,
        kind="wam-cloth",
        character=model.name,
        outfit=outfit["name"],
        space="unity",
        units="metres",
        heightMeters=scale,
        vertices=[[round(float(x), 5) for x in v] for v in (Vu * scale)],
        normals=[[round(float(x), 4) for x in n] for n in Nu],
        triangles=[[int(a), int(b), int(c)] for a, b, c in Tu],
        materials=[dict(name=m, color=[round(float(c), 4) for c in mat_rgb(model, m)],
                        doubleSided=True) for m in mats],
        triangleMaterial=[int(x) for x in M],
        pinMask=[bool(x) for x in pin_mask],
        pins=[dict(vertex=p["vertex"], bone=p["bone"], weight=p["weight"],
                   position=[round(float(x) * scale, 5)
                             for x in (p["position"][0] * -1.0,
                                       p["position"][1], p["position"][2])],
                   piece=p["piece"]) for p in pins],
        pieces=[dict(name=n, vertexStart=a, vertexEnd=b, rows=r, cols=c,
                     pins=next((len(p["pins"]) for p in outfit["pieces"]
                                if p["name"] == n), 0))
                for n, a, b, r, c in piece_ranges],
        fabric=outfit["fabric"],
        unity=dict(
            solver=dict(
                substeps=int(unity.get("substeps", 1)),
                iterations=int(unity.get("iterations", 4)),
                gravity=float(unity.get("gravity", 9.81)),
                damping=float(unity.get("damping", 1.2))),
            pins=unity.get("pins", "auto"),
            wind=float(unity.get("wind", 1.0)),
        ),
    )
    with open(path, "w") as f:
        json.dump(manifest, f)
    return path


def export_cast_manifest(path, model, bones, outfits):
    """Character-level manifest for the Unity importer: palette + bones + outfits.

    Colours are linear (WAM holds linear internally, as does a Unity material's
    colour property). Bone names are the skeleton's own, which is also what the
    pin records name.
    """
    from .mesh import mat_rgb
    palette = {}
    for name, rgb in model.palette.items():
        palette[name] = [round(float(c), 5) for c in rgb]
    for name in getattr(model, "textures", {}) or {}:
        if name not in palette:
            palette[name] = [round(float(c), 5) for c in mat_rgb(model, name)]
    manifest = dict(
        schema=1,
        kind="wam-cast-character",
        character=model.name,
        heightMeters=float(model.height),
        space="unity",
        palette=palette,
        bones=[b.name for b in bones.values()] if isinstance(bones, dict) else
              [b.name for b in bones],
        outfits=[o["name"] for o in outfits],
    )
    with open(path, "w") as f:
        json.dump(manifest, f)
    return path


def fit_report(outfits):
    """One lint line per piece: measured fit against the body it covers."""
    lines = []
    for outfit in outfits:
        for piece in outfit["pieces"]:
            f = piece["fit"]
            lines.append(
                "outfit %r piece %r: %d verts, %d tris, %d pins — gap to body "
                "min %.4f mean %.4f max %.4f (clearance %.4f)"
                % (outfit["name"], piece["name"], len(piece["verts"]),
                   len(piece["tris"]), len(piece["pins"]),
                   f["minGap"], f["meanGap"], f["maxGap"], f["clearance"]))
    return lines

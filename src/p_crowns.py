"""Platonic-solid crowns in fine pen. Exact 3D geometry, orthographic projection, balanced on a vertex.
Centre: icosahedron containing dodecahedron > cube > tetrahedron > octahedron, each inscribed in the next
(Kepler's cosmic model): dodecahedron vertices = icosahedron face centres, cube = 8 dodecahedron vertices,
tetrahedron = 4 alternate cube vertices, octahedron = tetrahedron edge midpoints."""
from common import *
import itertools


def edges_by_length(V, tol=1e-3):
    d = np.linalg.norm(V[:, None] - V[None], axis=2)
    dm = np.min(d[d > 1e-6])
    return [(i, j) for i in range(len(V)) for j in range(i + 1, len(V)) if abs(d[i, j] - dm) < tol * max(1, dm)]


def octahedron():
    V = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float)
    return V, edges_by_length(V)


def icosahedron():
    V = []
    for a in (1, -1):
        for b in (PHI, -PHI):
            V += [(0, a, b), (a, b, 0), (b, 0, a)]
    V = np.array(V, float)
    return V, edges_by_length(V)


def dodecahedron():
    V = [(x, y, z) for x in (1, -1) for y in (1, -1) for z in (1, -1)]
    for a in (1, -1):
        for b in (1, -1):
            V += [(0, a / PHI, b * PHI), (a / PHI, b * PHI, 0), (b * PHI, 0, a / PHI)]
    V = np.array(V, float)
    return V, edges_by_length(V)


def kepler_nest():
    I, Ie = icosahedron()
    # faces of the icosahedron = triangles of mutually adjacent vertices
    adj = {(i, j) for i, j in Ie}
    faces = [(i, j, k) for i, j, k in itertools.combinations(range(len(I)), 3)
             if (i, j) in adj and (j, k) in adj and (i, k) in adj]
    assert len(faces) == 20
    D = np.array([I[list(f)].mean(0) for f in faces])      # dodecahedron inscribed (vertices at face centres)
    De = edges_by_length(D)
    cube_idx = [i for i, v in enumerate(D) if abs(abs(v[0]) - abs(v[1])) < 1e-6 and abs(abs(v[1]) - abs(v[2])) < 1e-6]
    assert len(cube_idx) == 8, len(cube_idx)
    C = D[cube_idx]; Ce = edges_by_length(C)
    tet_idx = [i for i, v in enumerate(C) if np.sign(v[0] * v[1] * v[2]) > 0]
    T = C[tet_idx]; Te = edges_by_length(T)
    O = np.array([(T[i] + T[j]) / 2 for i, j in Te]); Oe = edges_by_length(O)
    assert len(Oe) == 12
    return (I, Ie), (D, De), (C, Ce), (T, Te), (O, Oe)


def rot_x(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def rot_y(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_to(v, target):
    v = v / np.linalg.norm(v); t = target / np.linalg.norm(target)
    ax = np.cross(v, t); sn = np.linalg.norm(ax); cs = float(v @ t)
    if sn < 1e-9:
        return np.eye(3) if cs > 0 else rot_x(math.pi)
    ax /= sn
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + sn * K + (1 - cs) * (K @ K)


def orient(down_vertex, yaw, tilt):
    """rotation (Y up) putting `down_vertex` pointing down, then yaw about the vertical axis and a viewer tilt."""
    return rot_x(tilt) @ rot_y(yaw) @ rot_to(np.asarray(down_vertex, float), np.array([0, -1.0, 0]))


def project(V, Rm):
    Q = V @ Rm.T
    return np.stack([Q[:, 0], -Q[:, 1]], 1), Q[:, 2]     # screen x, y(down), depth (+z toward viewer)


class Solid:
    def __init__(self, V, E, Rm):
        self.V, self.E, self.Rm = V, E, Rm
        self.xy, self.z = project(V, Rm)


def draw_solid(ctx, sol, scale, origin, width, alpha=1.0, depth_cue=True):
    pts = sol.xy * scale + np.array(origin)
    zmax = max(abs(sol.z).max(), 1e-9)
    for (i, j) in sol.E:
        zm = (sol.z[i] + sol.z[j]) / 2 / zmax
        a = alpha * (0.95 if zm >= -0.02 else (0.42 if depth_cue else 0.95))
        ctx.set_source_rgba(0, 0, 0, a)
        ctx.set_line_width(P(width) * (1.0 if zm >= -0.02 else 0.8))
        ctx.move_to(P(pts[i][0]), P(pts[i][1])); ctx.line_to(P(pts[j][0]), P(pts[j][1])); ctx.stroke()


def place(V, E, down_vertex, target_w, tip_xy, yaw, tilt):
    """build a Solid scaled so its projected width == target_w, bottom vertex resting on tip_xy (design px)."""
    Rm = orient(down_vertex, yaw, tilt)
    sol = Solid(V, E, Rm)
    w = sol.xy[:, 0].max() - sol.xy[:, 0].min()
    scale = target_w / w
    bottom = sol.xy[:, 1].argmax()
    origin = (tip_xy[0] - sol.xy[bottom, 0] * scale, tip_xy[1] - sol.xy[bottom, 1] * scale)
    return sol, scale, origin


def build():
    hair = Layer(ss=3)
    info = {}
    ctx = hair.ctx
    O_, Oe = octahedron(); D_, De = dodecahedron()
    (I, Ie), (Dn, Den), (C, Ce), (T, Te), (On, Oen) = kepler_nest()
    # outer pair: octahedra on a vertex, ~1/6 of the width
    for sgn in (-1, 1):
        cx = 576 + sgn * TOWER_X['o']
        sol, sc, org = place(O_, Oe, (0, 1, 0), 192, (cx, TIP['o']), yaw=math.radians(24 * sgn), tilt=math.radians(11))
        draw_solid(ctx, sol, sc, org, 1.05)
        info[('o', sgn)] = (sol, sc, org)
    # inner pair: dodecahedra on a vertex
    for sgn in (-1, 1):
        cx = 576 + sgn * TOWER_X['i']
        sol, sc, org = place(D_, De, (1, 1, 1), 192, (cx, TIP['i']), yaw=math.radians(17 * sgn), tilt=math.radians(10))
        draw_solid(ctx, sol, sc, org, 1.05)
        info[('i', sgn)] = (sol, sc, org)
    # central: icosahedron ~30% of the width, with the Kepler nest inside (all share one orientation + scale)
    Rm = orient(I[0], math.radians(12), math.radians(9))
    solI = Solid(I, Ie, Rm)
    w = solI.xy[:, 0].max() - solI.xy[:, 0].min()
    scale = 0.30 * 1152 / w
    bottom = solI.xy[:, 1].argmax()
    org = (576 - solI.xy[bottom, 0] * scale, TIP['c'] - solI.xy[bottom, 1] * scale)
    draw_solid(ctx, solI, scale, org, 1.5)
    # inner solids are scaled copies: dual-inscribed sizes are already exact in the shared coordinate frame
    for (V_, E_), wd, al in (((Dn, Den), 1.25, 1.0), ((C, Ce), 1.2, 1.0), ((T, Te), 1.1, 1.0), ((On, Oen), 1.05, 1.0)):
        draw_solid(ctx, Solid(V_, E_, Rm), scale, org, wd, al)
    info['c'] = (solI, scale, org)
    info['centre_xy'] = (org[0], org[1])

    # tower lines bloom open into each solid: from a ring on the spindle up to the solid's lower vertices
    for key, sgn in (('o', -1), ('o', 1), ('i', -1), ('i', 1), ('c', 1)):
        sol, sc, org = info[(key, sgn)] if key != 'c' else info['c']
        cx = 576 + sgn * TOWER_X[key] if key != 'c' else 576
        pts = sol.xy * sc + np.array(org)
        b = sol.xy[:, 1].argmax()
        nbrs = [j for (i, j) in sol.E if i == b] + [i for (i, j) in sol.E if j == b]
        s_ring = 0.80
        R = RMAX[key] * tower_profile(s_ring)
        y_ring = TB[key] - s_ring * (TB[key] - TIP[key])
        for k in range(16):
            th = 2 * math.pi * k / 16
            x0 = cx + R * math.sin(th)
            tgt = min(nbrs, key=lambda j: abs(pts[j][0] - x0 - (pts[j][0] - cx) * 0.0) + 0.001 * abs(pts[j][1]))
            # choose neighbour on the same side
            side = [j for j in nbrs if (pts[j][0] - cx) * (x0 - cx) >= 0] or nbrs
            tgt = side[k % len(side)]
            a = 0.6 if math.cos(th) > 0 else 0.25
            ctx.set_source_rgba(0, 0, 0, a); ctx.set_line_width(P(0.5))
            ctx.move_to(P(x0), P(y_ring)); ctx.line_to(P(pts[tgt][0]), P(pts[tgt][1])); ctx.stroke()
    return hair.array(), info


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join('.', 'output', 'prev_crowns.png')
    h, info = build()
    save_preview(h[int(round(200 * S)):int(round(1100 * S))], out)
    print('crowns ok', info['centre_xy'])

#!/usr/bin/env python3
"""Generate the decorative hero SVG and inject it into index.html.

Two independent layers, deliberately placed apart and never connected:

1. Bony labyrinth, right ear, lateral view (anterior to the left): a schematic drawn from
   standard anatomical descriptions -- cochlea with ~2.5 turns arising anterior-inferior to the
   vestibule; superior and posterior semicircular canals joined by the common crus; lateral canal
   loop projecting posteriorly; ampullated ends of the superior and lateral canals anterior-superior
   and of the posterior canal inferior. Proportions are stylised, not measured.

2. Directed acyclic graph: the exact topology (17 nodes, 16 parent->child edges) of the BPPV family
   network in ClinKBE v0.3.0, a public release (https://github.com/ndongwoo/clinkbe, tag v0.3.0,
   knowledge/bundles/vestibular/clinical_v0_3/generated/active_bppv_cpd_native_bn_v0_3.json;
   Zenodo doi:10.5281/zenodo.22194098). Only structure is drawn; node names, states and CPDs are
   not shown, and no inference is performed or implied.

Usage:  python tools/hero_art.py        (rewrites the block between the hero-art markers)
"""
import math
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"

W, H = 640, 820


def fmt(x):
    return f"{x:.1f}".rstrip("0").rstrip(".")


# ---------------------------------------------------------------- geometry helpers
def bezier(p0, p1, p2, p3, n):
    pts = []
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t ** 2, t ** 3
        pts.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return pts


def chain(*segments, n=40):
    """Join cubic segments [(p0,p1,p2,p3), ...] into one polyline."""
    pts = []
    for seg in segments:
        s = bezier(*seg, n)
        pts.extend(s if not pts else s[1:])
    return pts


def tube(center, width, cap_start=False, cap_end=False):
    """Closed outline of a tube of variable width around a centre polyline."""
    left, right = [], []
    n = len(center)
    for i, (x, y) in enumerate(center):
        xa, ya = center[max(i - 1, 0)]
        xb, yb = center[min(i + 1, n - 1)]
        tx, ty = xb - xa, yb - ya
        L = math.hypot(tx, ty) or 1
        nx, ny = -ty / L, tx / L
        w = width(i / (n - 1)) / 2
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    d = "M" + " L".join(f"{fmt(x)},{fmt(y)}" for x, y in left)
    w_end = width(1) / 2
    d += f" A{fmt(w_end)},{fmt(w_end)} 0 0 0 " if cap_end else " L"
    d += " L".join(f"{fmt(x)},{fmt(y)}" for x, y in reversed(right))
    if cap_start:
        w0 = width(0) / 2
        d += f" A{fmt(w0)},{fmt(w0)} 0 0 1 {fmt(left[0][0])},{fmt(left[0][1])}"
    return d + " Z"


def polyline(pts):
    return "M" + " L".join(f"{fmt(x)},{fmt(y)}" for x, y in pts)


def ampulla(at, length, base, peak):
    """Width profile for a canal whose ampulla (a bulb) sits at its vestibular end.
    `at` is "start" or "end"; `length` is the fraction of the canal the bulb occupies."""
    def w(t):
        u = t if at == "start" else 1 - t
        if u <= 0.45 * length:
            return peak
        if u <= length:
            k = (u - 0.45 * length) / (0.55 * length)
            return base + (peak - base) * 0.5 * (1 + math.cos(math.pi * k))
        return base
    return w


def toward(p, q, dist):
    """Point `dist` units from p in the direction of q."""
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    return (p[0] + (q[0] - p[0]) / L * dist, p[1] + (q[1] - p[1]) / L * dist)


# ---------------------------------------------------------------- 1. labyrinth
def labyrinth():
    """Return (closed outline paths, extra line paths). Each canal and the cochlea run a few
    units into the vestibule; the caller masks overlapping interiors so the outline reads as
    one continuous bony labyrinth."""
    shapes, lines = [], []
    V = (318, 300)                      # vestibule centre
    # Vestibule: an ovoid chamber.
    rx, ry, rot = 50, 36, math.radians(-18)
    vest = []
    for k in range(72):
        a = 2 * math.pi * k / 72
        x, y = rx * math.cos(a), ry * math.sin(a)
        vest.append((V[0] + x * math.cos(rot) - y * math.sin(rot), V[1] + x * math.sin(rot) + y * math.cos(rot)))
    shapes.append(polyline(vest) + " Z")

    # Cochlea: logarithmic spiral, ~2.6 turns, anterior-inferior to the vestibule; tube width
    # proportional to radius; the basal turn opens into the vestibule.
    R0, turns, r_end = 98, 2.6, 21
    a0 = math.radians(-4)
    S = (290, 330)                      # basal turn meets the vestibule here
    C = (S[0] - R0 * math.cos(a0), S[1] - R0 * math.sin(a0))
    b = math.log(R0 / r_end) / (turns * 2 * math.pi)
    th_max = turns * 2 * math.pi
    N = 280
    spiral = []
    for i in range(N + 1):
        th = th_max * i / N
        r = R0 * math.exp(-b * th)
        spiral.append((C[0] + r * math.cos(a0 + th), C[1] + r * math.sin(a0 + th), 0.33 * r))
    s0x, s0y = spiral[0][:2]
    tx, ty = -math.sin(a0), math.cos(a0)          # direction of travel at the base
    stub = [(s0x - tx * d, s0y - ty * d, 0.33 * R0) for d in (30, 15)]
    coch = stub + spiral
    widths = [c[2] for c in coch]
    pts = [(c[0], c[1]) for c in coch]
    M = len(pts) - 1
    shapes.append(tube(pts, lambda t: widths[round(t * M)], cap_end=True))
    # Osseous spiral lamina, hinted along the centreline of the basal and middle turns.
    lines.append(polyline(pts[len(stub) + 6:int(M * 0.86)]))

    J = (362, 215)                      # top of the common crus

    # Superior (anterior) canal: ~300 deg arc through its ampullated end (anterior-superior
    # vestibule) and the common crus, bulging anterior-superiorly.
    A_sup = (292, 266)
    sup = [toward(A_sup, V, 16)] + arc_through(A_sup, J, 80, bulge=-1)
    shapes.append(tube(sup, ampulla("start", 0.16, 9, 19)))

    # Posterior canal: from the common crus, bulging posteriorly, down to its ampulla at the
    # inferior-posterior vestibule.
    P_amp = (352, 326)
    post = arc_through(J, P_amp, 80, bulge=-1) + [toward(P_amp, V, 16)]
    shapes.append(tube(post, ampulla("end", 0.16, 9, 19)))

    # Common crus: shared non-ampullated limb of the superior and posterior canals.
    crus = chain(((J[0], J[1] - 4), (360, 240), (352, 266), (342, 292)), n=14)
    shapes.append(tube(crus, lambda t: 12))

    # Lateral (horizontal) canal: horizontal plane, so foreshortened to a flat loop in this view.
    # Ampulla anterior-superior beside the superior ampulla; the loop projects posteriorly.
    lat = chain(((312, 284), (340, 236), (462, 236), (476, 280)),
                ((476, 280), (488, 318), (404, 326), (350, 304)))
    shapes.append(tube(lat, ampulla("start", 0.17, 9, 18)))
    return shapes, lines


def arc_through(p, q, r, bulge, n=100):
    """Major arc of radius r from p to q; bulge=+1/-1 picks the side the centre lies on
    (relative to the direction p->q, rotated clockwise on screen)."""
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    h = math.sqrt(r * r - (L / 2) ** 2)
    nx, ny = -dy / L * bulge, dx / L * bulge
    c = (mx + nx * h, my + ny * h)
    a0 = math.degrees(math.atan2(p[1] - c[1], p[0] - c[0]))
    a1 = math.degrees(math.atan2(q[1] - c[1], q[0] - c[0]))
    # go the long way round
    span = (a1 - a0) % 360
    if span < 180:
        span -= 360
    return arc(c, r, a0, a0 + span, n)


def arc(c, r, a0, a1, n):
    """Points on a circle from a0 to a1 degrees (screen coordinates, y down)."""
    return [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


# ---------------------------------------------------------------- 2. DAG (ClinKBE v0.3.0, BPPV family)
# parent -> child edges, copied from the public release (see module docstring).
EDGES = [
    ("bppv_family_state", "latent_positional_triggered_brief_vertigo"),
    ("bppv_family_state", "latent_pc_bppv_positional_response"),
    ("bppv_family_state", "latent_hc_bppv_roll_response"),
    ("bppv_family_state", "latent_subjective_positional_syndrome"),
    ("latent_pc_bppv_positional_response", "dix_hallpike_bppv_response"),
    ("latent_hc_bppv_roll_response", "roll_test_bppv_response"),
    ("dix_hallpike_bppv_response", "dh_torsional_upbeating_nystagmus"),
    ("dix_hallpike_bppv_response", "positional_nystagmus_latency_present"),
    ("dix_hallpike_bppv_response", "positional_nystagmus_duration_less_than_60s"),
    ("roll_test_bppv_response", "roll_test_horizontal_nystagmus"),
    ("roll_test_bppv_response", "horizontal_geotropic_nystagmus"),
    ("roll_test_bppv_response", "horizontal_apogeotropic_nystagmus"),
    ("latent_positional_triggered_brief_vertigo", "typical_positional_history"),
    ("typical_positional_history", "hx_positional_trigger"),
    ("latent_subjective_positional_syndrome", "subjective_bppv_pattern"),
    ("subjective_bppv_pattern", "positional_vertigo_without_visible_nystagmus"),
]


def dag(top=596, bottom=792, left=70, right=570):
    parents = {}
    for p, c in EDGES:
        parents.setdefault(c, []).append(p)
    nodes = {n for e in EDGES for n in e}
    assert len(nodes) == 17 and len(EDGES) == 16
    depth = {}

    def d(n):
        if n not in depth:
            depth[n] = 0 if n not in parents else 1 + max(d(p) for p in parents[n])
        return depth[n]

    for n in nodes:
        d(n)
    levels = max(depth.values()) + 1
    children = {}
    for p, c in EDGES:
        children.setdefault(p, []).append(c)

    # Leaf order by depth-first traversal keeps every subtree contiguous (no crossings).
    order = []

    def dfs(n):
        order.append(n)
        for c in children.get(n, []):
            dfs(c)

    dfs("bppv_family_state")
    leaves = [n for n in order if n not in children]
    pos = {}
    step = (right - left) / (len(leaves) - 1)
    for i, n in enumerate(leaves):
        pos[n] = left + i * step

    def place(n):
        if n in pos:
            return pos[n]
        xs = [place(c) for c in children[n]]
        pos[n] = sum(xs) / len(xs)
        return pos[n]

    place("bppv_family_state")
    ys = {k: top + (bottom - top) * k / (levels - 1) for k in range(levels)}
    xy = {n: (pos[n], ys[depth[n]]) for n in nodes}
    # Leaves can sit at different depths; draw each node on its own level.

    out = ['<g class="dag-edges">']
    r_node = {n: (6.5 if n == "bppv_family_state" else 4.5) for n in nodes}
    for p, c in EDGES:
        (x1, y1), (x2, y2) = xy[p], xy[c]
        L = math.hypot(x2 - x1, y2 - y1)
        ux, uy = (x2 - x1) / L, (y2 - y1) / L
        sx, sy = x1 + ux * (r_node[p] + 1.5), y1 + uy * (r_node[p] + 1.5)
        ex, ey = x2 - ux * (r_node[c] + 2.5), y2 - uy * (r_node[c] + 2.5)
        out.append(f'<path class="dag-edge" d="M{fmt(sx)},{fmt(sy)} L{fmt(ex)},{fmt(ey)}"/>')
        # arrowhead
        ah, aw = 6, 2.6
        bx, by = ex - ux * ah, ey - uy * ah
        out.append(
            f'<path class="dag-arrow" d="M{fmt(ex)},{fmt(ey)} L{fmt(bx - uy * aw)},{fmt(by + ux * aw)} L{fmt(bx + uy * aw)},{fmt(by - ux * aw)} Z"/>'
        )
    out.append("</g>")
    out.append('<g class="dag-nodes">')
    for n in order:
        x, y = xy[n]
        cls = "dag-node root" if n == "bppv_family_state" else "dag-node"
        out.append(f'<circle class="{cls}" cx="{fmt(x)}" cy="{fmt(y)}" r="{r_node[n]}"/>')
    out.append("</g>")
    return out


def svg():
    shapes, lines = labyrinth()
    defs = ["<defs>"]
    for i, d in enumerate(shapes):
        defs.append(f'<path id="lab{i}" d="{d}"/>')
    # Mask for each outline: hide the parts that run inside any other piece (outline of the union).
    for i in range(len(shapes)):
        others = "".join(f'<use href="#lab{j}"/>' for j in range(len(shapes)) if j != i)
        defs.append(f'<mask id="labm{i}" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">'
                    f'<rect width="{W}" height="{H}" fill="#fff"/><g fill="#000">{others}</g></mask>')
    defs.append("</defs>")
    ear = ['<g class="ear-layer">',
           '<g class="ear-fill">' + "".join(f'<use href="#lab{i}"/>' for i in range(len(shapes))) + "</g>",
           '<g class="ear-lines">' + "".join(f'<use href="#lab{i}" mask="url(#labm{i})"/>' for i in range(len(shapes))) + "</g>",
           *[f'<path class="ear-lamina" d="{d}"/>' for d in lines],
           "</g>"]
    parts = [
        f'<svg class="hero-art" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
        'preserveAspectRatio="xMidYMid meet" aria-hidden="true" focusable="false">',
        *defs, *ear,
        '<line class="hero-art-rule" x1="150" y1="548" x2="490" y2="548"/>',
        '<g class="dag-layer">', *dag(), "</g>",
        "</svg>",
    ]
    return "\n".join("    " + p for p in parts)


def main():
    html = INDEX.read_text(encoding="utf-8")
    pat = re.compile(r"(<!-- hero-art:start[^>]*-->\n)(.*?)(\s*<!-- hero-art:end -->)", re.S)
    if not pat.search(html):
        raise SystemExit("hero-art markers not found in index.html")
    html = pat.sub(lambda m: m.group(1) + svg() + m.group(3), html, count=1)
    INDEX.write_text(html, encoding="utf-8", newline="\n")
    print(f"hero art written ({len(svg())} bytes)")


if __name__ == "__main__":
    main()

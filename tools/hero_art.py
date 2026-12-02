#!/usr/bin/env python3
"""Generate the decorative hero SVG and inject it into index.html.

Two independent layers, deliberately placed apart and never connected:

1. Bony labyrinth, right ear, lateral view (anterior to the left). A decorative schematic drawn
   from standard anatomical descriptions, not from imaging or measurements:
   - cochlea of ~2.6 turns anterior-inferior to the vestibule, drawn as a cone seen slightly
     obliquely (turn centres drift towards the apex; the osseous spiral lamina is hinted);
   - vestibule with the oval window on its lateral wall; round window at the basal turn;
   - superior and posterior semicircular canals joined by the common crus, ampullated ends of the
     superior and lateral canals anterior-superior and of the posterior canal inferior;
   - lateral canal foreshortened (it lies roughly in the horizontal plane), loop projecting
     posteriorly.

2. Directed acyclic graph: the exact topology (17 nodes, 16 parent->child edges) of the BPPV family
   network in ClinKBE v0.3.4, a public release (https://github.com/ndongwoo/clinkbe, tag v0.3.4,
   knowledge/bundles/vestibular/clinical_v0_3/generated/active_bppv_cpd_native_bn_v0_3.json;
   Zenodo doi:10.5281/zenodo.24742552). The graph is identical in v0.3.0 through v0.3.4; those
   releases changed evidence rules and input validation, not the network structure. Only structure is drawn; node names, states and CPDs are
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
def catmull_rom(points, n=14):
    """Smooth curve through all points (uniform Catmull-Rom)."""
    pts = [points[0]] + list(points) + [points[-1]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(
                0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                       + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    out.append(tuple(points[-1]))
    return out


def tube(center, width, cap_end=False):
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
    return d + " Z"


def polyline(pts):
    return "M" + " L".join(f"{fmt(x)},{fmt(y)}" for x, y in pts)


def ellipse(cx, cy, rx, ry, rot_deg, n=48):
    r = math.radians(rot_deg)
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        x, y = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + x * math.cos(r) - y * math.sin(r), cy + x * math.sin(r) + y * math.cos(r)))
    return polyline(pts) + " Z"


def canal_width(at, bulb, base, peak, thin=0.0):
    """Canal lumen: an ampulla (bulb) at its vestibular end, slightly thinner towards the arc top."""
    def w(t):
        u = t if at == "start" else 1 - t
        mid = base * (1 - thin * math.sin(math.pi * t))
        if u <= 0.45 * bulb:
            return peak
        if u <= bulb:
            k = (u - 0.45 * bulb) / (0.55 * bulb)
            return mid + (peak - mid) * 0.5 * (1 + math.cos(math.pi * k))
        return mid
    return w


# ---------------------------------------------------------------- 1. labyrinth
def labyrinth():
    """Return (outline paths, detail paths, window paths). Canal and cochlear ends run a few units
    into the vestibule; svg() masks overlapping interiors so the outline reads as one bony labyrinth."""
    shapes, details, windows = [], [], []

    # Vestibule: an irregular ovoid chamber (slightly flattened inferiorly).
    vest_pts = [(268, 300), (276, 276), (298, 262), (330, 258), (356, 266), (370, 288),
                (366, 314), (346, 332), (316, 338), (288, 330), (272, 316)]
    closed = catmull_rom(vest_pts[-1:] + vest_pts + vest_pts[:2], n=10)
    shapes.append(polyline(closed[10:-10]) + " Z")

    # Cochlea: logarithmic spiral seen slightly obliquely, with turn centres drifting towards the
    # apex so the turns read as a cone rather than a flat coil.
    R0, turns, r_end = 98, 2.6, 19
    a0 = math.radians(-6)
    b = math.log(R0 / r_end) / (turns * 2 * math.pi)
    S = (288, 328)                                   # where the basal turn meets the vestibule
    C0 = (S[0] - R0 * math.cos(a0), S[1] - 0.9 * R0 * math.sin(a0))
    drift = (-0.30, 0.16)                            # apex direction (anterior, slightly inferior)
    N = 320
    coch = []
    for i in range(N + 1):
        th = turns * 2 * math.pi * i / N
        r = R0 * math.exp(-b * th)
        cx, cy = C0[0] + drift[0] * (R0 - r), C0[1] + drift[1] * (R0 - r)
        coch.append((cx + r * math.cos(a0 + th), cy + 0.9 * r * math.sin(a0 + th), 0.34 * r))
    tx, ty = -math.sin(a0), math.cos(a0)
    stub = [(coch[0][0] - tx * d, coch[0][1] - ty * d, coch[0][2]) for d in (30, 15)]
    coch = stub + coch
    widths = [c[2] for c in coch]
    pts = [(c[0], c[1]) for c in coch]
    M = len(pts) - 1
    shapes.append(tube(pts, lambda t: widths[round(t * M)], cap_end=True))
    # Osseous spiral lamina along the basal and middle turns.
    details.append(polyline(pts[len(stub) + 8:int(M * 0.82)]))
    # Round window niche on the basal turn, just below the vestibule.
    rw = pts[len(stub) + 14]
    windows.append(ellipse(rw[0] + 6, rw[1] + 4, 7.5, 5.5, 20))
    # Oval window on the lateral wall of the vestibule (stapes footplate site).
    windows.append(ellipse(312, 306, 15, 7.5, -14))

    J = (366, 214)                                   # top of the common crus

    # Superior (anterior) canal: tall, slightly forward-leaning arc.
    sup = catmull_rom([(296, 278), (280, 256), (258, 226), (246, 184), (254, 138), (282, 104),
                       (324, 92), (362, 104), (384, 136), (386, 176), (376, 202), J], n=12)
    shapes.append(tube(sup, canal_width("start", 0.15, 9.5, 20, thin=0.12)))

    # Posterior canal: from the common crus, out posteriorly and down, its inferior limb running
    # forward to the ampulla at the inferior-posterior vestibule.
    post = catmull_rom([J, (396, 198), (440, 200), (482, 226), (504, 270), (502, 318), (478, 356),
                        (436, 372), (396, 362), (368, 340), (348, 322)], n=12)
    shapes.append(tube(post, canal_width("end", 0.16, 9.5, 20, thin=0.12)))

    # Common crus: shared non-ampullated limb of the superior and posterior canals.
    crus = catmull_rom([(J[0] + 1, J[1] - 5), (362, 236), (354, 262), (344, 290)], n=10)
    shapes.append(tube(crus, lambda t: 12.5))

    # Lateral (horizontal) canal: foreshortened loop, ampulla anterior-superior.
    lat = catmull_rom([(312, 282), (326, 262), (356, 246), (404, 238), (452, 242), (482, 260),
                       (486, 284), (464, 302), (420, 310), (380, 308), (352, 300), (338, 296)], n=12)
    shapes.append(tube(lat, canal_width("start", 0.16, 9, 19, thin=0.08)))
    return shapes, details, windows


# ---------------------------------------------------------------- 2. DAG (ClinKBE v0.3.4, BPPV family)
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
ROOT_NODE = "bppv_family_state"


def dag(top=592, bottom=796, left=56, right=584):
    parents, children = {}, {}
    for p, c in EDGES:
        parents.setdefault(c, []).append(p)
        children.setdefault(p, []).append(c)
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

    order = []

    def dfs(n):
        order.append(n)
        for c in children.get(n, []):
            dfs(c)

    dfs(ROOT_NODE)
    leaves = [n for n in order if n not in children]
    pos = {n: left + i * (right - left) / (len(leaves) - 1) for i, n in enumerate(leaves)}

    def place(n):
        if n not in pos:
            xs = [place(c) for c in children[n]]
            pos[n] = sum(xs) / len(xs)
        return pos[n]

    place(ROOT_NODE)
    ys = {k: top + (bottom - top) * k / (levels - 1) for k in range(levels)}
    xy = {n: (pos[n], ys[depth[n]]) for n in nodes}
    r_node = {n: (8 if n == ROOT_NODE else 5.5) for n in nodes}

    out = [f'<circle class="dag-halo" cx="{fmt(xy[ROOT_NODE][0])}" cy="{fmt(xy[ROOT_NODE][1])}" r="18"/>',
           '<g class="dag-edges">']
    for p, c in EDGES:
        (x1, y1), (x2, y2) = xy[p], xy[c]
        L = math.hypot(x2 - x1, y2 - y1)
        ux, uy = (x2 - x1) / L, (y2 - y1) / L
        sx, sy = x1 + ux * (r_node[p] + 2), y1 + uy * (r_node[p] + 2)
        ex, ey = x2 - ux * (r_node[c] + 3), y2 - uy * (r_node[c] + 3)
        ah, aw = 7.5, 3.4
        bx, by = ex - ux * ah, ey - uy * ah
        out.append(f'<path class="dag-edge" d="M{fmt(sx)},{fmt(sy)} L{fmt(bx)},{fmt(by)}"/>')
        out.append(f'<path class="dag-arrow" d="M{fmt(ex)},{fmt(ey)} L{fmt(bx - uy * aw)},{fmt(by + ux * aw)} '
                   f'L{fmt(bx + uy * aw)},{fmt(by - ux * aw)} Z"/>')
    out.append("</g>")
    out.append('<g class="dag-nodes">')
    for n in order:
        x, y = xy[n]
        cls = "dag-node root" if n == ROOT_NODE else "dag-node"
        out.append(f'<circle class="{cls}" cx="{fmt(x)}" cy="{fmt(y)}" r="{r_node[n]}"/>')
    out.append("</g>")
    return out


def svg():
    shapes, details, windows = labyrinth()
    defs = ["<defs>",
            '<linearGradient id="earShade" x1="0" y1="0" x2="1" y2="1">'
            '<stop offset="0" stop-color="#bfe3f5"/>'
            '<stop offset="1" stop-color="#3f7fa3"/></linearGradient>']
    for i, d in enumerate(shapes):
        defs.append(f'<path id="lab{i}" d="{d}"/>')
    # One mask per outline hides the parts running inside another piece: the union's outline.
    for i in range(len(shapes)):
        others = "".join(f'<use href="#lab{j}"/>' for j in range(len(shapes)) if j != i)
        defs.append(f'<mask id="labm{i}" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">'
                    f'<rect width="{W}" height="{H}" fill="#fff"/><g fill="#000">{others}</g></mask>')
    defs.append("</defs>")
    ear = ['<g class="ear-layer">',
           '<g class="ear-fill">' + "".join(f'<use href="#lab{i}"/>' for i in range(len(shapes))) + "</g>",
           '<g class="ear-lines">' + "".join(f'<use href="#lab{i}" mask="url(#labm{i})"/>' for i in range(len(shapes))) + "</g>",
           *[f'<path class="ear-detail" d="{d}"/>' for d in details],
           *[f'<path class="ear-window" d="{d}"/>' for d in windows],
           "</g>"]
    parts = [
        f'<svg class="hero-art" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
        'preserveAspectRatio="xMidYMid meet" aria-hidden="true" focusable="false">',
        *defs, *ear,
        '<line class="hero-art-rule" x1="170" y1="540" x2="470" y2="540"/>',
        '<g class="dag-layer">', *dag(), "</g>",
        "</svg>",
    ]
    return "\n".join("    " + p for p in parts)


def main():
    html = INDEX.read_text(encoding="utf-8")
    pat = re.compile(r"(<!-- hero-art:start[^>]*-->\n)(.*?)(\s*<!-- hero-art:end -->)", re.S)
    if not pat.search(html):
        raise SystemExit("hero-art markers not found in index.html")
    art = svg()
    html = pat.sub(lambda m: m.group(1) + art + m.group(3), html, count=1)
    INDEX.write_text(html, encoding="utf-8", newline="\n")
    print(f"hero art written ({len(art)} bytes)")


if __name__ == "__main__":
    main()

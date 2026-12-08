#!/usr/bin/env python3
"""
Bend Along Path

Select an object or group first, then a path. The object is bent so its
length runs along the path, starting at the path's start.

The edge on the outside of each bend keeps its length, so the object's
length does not change. Everything nearer the inside of the bend is
compressed along the length, more the nearer it is to the inside edge.
The width across the object does not change.

The object's long side is the longer side of its bounding box. Its centre
line follows the path. Its end nearer the path's start goes there.

If the path is inside the selected group, the path is left as it is.
"""
import math

import inkex
from inkex import EffectExtension, PathElement, ShapeElement, Transform
from inkex.paths import CubicSuperPath

STEP_MM = 0.5          # longest stretch of a curve mapped as one piece
SAMPLES_PER_SEG = 400  # samples per guide segment
NODETYPES = "sodipodi:nodetypes"
SHAPES = (inkex.Rectangle, inkex.Circle, inkex.Ellipse, inkex.Line,
          inkex.Polyline, inkex.Polygon)
GEOMETRY = {"x", "y", "width", "height", "rx", "ry", "cx", "cy", "r", "x1", "y1", "x2", "y2", "points", "d"}


def bez(p, t):
    mt = 1 - t
    return (mt**3 * p[0][0] + 3 * mt * mt * t * p[1][0] + 3 * mt * t * t * p[2][0] + t**3 * p[3][0],
            mt**3 * p[0][1] + 3 * mt * mt * t * p[1][1] + 3 * mt * t * t * p[2][1] + t**3 * p[3][1])


def bez_d1(p, t):
    mt = 1 - t
    return tuple(3 * mt * mt * (p[1][i] - p[0][i]) + 6 * mt * t * (p[2][i] - p[1][i])
                 + 3 * t * t * (p[3][i] - p[2][i]) for i in (0, 1))


def bez_d2(p, t):
    return tuple(6 * (1 - t) * (p[2][i] - 2 * p[1][i] + p[0][i])
                 + 6 * t * (p[3][i] - 2 * p[2][i] + p[1][i]) for i in (0, 1))


def split(p, t):
    """De Casteljau split of a cubic at t."""
    lerp = lambda a, b: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    a, b, c = lerp(p[0], p[1]), lerp(p[1], p[2]), lerp(p[2], p[3])
    d, e = lerp(a, b), lerp(b, c)
    f = lerp(d, e)
    return (p[0], a, d, f), (f, e, c, p[3])


class Guide:
    """The guide path, sampled, with the distance along it measured on the
    outside edge of the bent object (centre line distance stretched by the
    curvature times half the object's width)."""

    def __init__(self, segs):
        self.pts, self.tan, self.k, self.s = [], [], [], []
        s = 0.0
        last = None
        for p in segs:
            for j in range(SAMPLES_PER_SEG + (1 if p is segs[-1] else 0)):
                t = j / SAMPLES_PER_SEG
                pt = bez(p, t)
                d1 = bez_d1(p, t)
                n = math.hypot(*d1)
                if n < 1e-12:
                    d1 = bez_d1(p, min(max(t, 1e-3), 1 - 1e-3))
                    n = math.hypot(*d1) or 1.0
                d2 = bez_d2(p, t)
                k = (d1[0] * d2[1] - d1[1] * d2[0]) / (n ** 3)
                if last is not None:
                    s += math.hypot(pt[0] - last[0], pt[1] - last[1])
                last = pt
                self.pts.append(pt)
                self.tan.append((d1[0] / n, d1[1] / n))
                self.k.append(k)
                self.s.append(s)
        self.length = s

    def set_half_width(self, h):
        self.u = [0.0]
        for i in range(1, len(self.s)):
            ds = self.s[i] - self.s[i - 1]
            k = 0.5 * (abs(self.k[i]) + abs(self.k[i - 1]))
            self.u.append(self.u[-1] + ds * (1 + k * h))

    def place(self, u, v):
        """Point for distance u along the outside edge, v across."""
        U = self.u
        if u <= 0:
            i, f = 0, None
        elif u >= U[-1]:
            i, f = len(U) - 1, None
        else:
            lo, hi = 0, len(U) - 1
            while hi - lo > 1:
                mid = (lo + hi) // 2
                if U[mid] <= u:
                    lo = mid
                else:
                    hi = mid
            i, f = lo, (u - U[lo]) / ((U[hi] - U[lo]) or 1)
        if f is None:
            # past an end: carry on straight along the end tangent
            p, t = self.pts[i], self.tan[i]
            extra = u - U[i]
        else:
            a, b = self.pts[i], self.pts[i + 1]
            p = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
            ta, tb = self.tan[i], self.tan[i + 1]
            t = (ta[0] + (tb[0] - ta[0]) * f, ta[1] + (tb[1] - ta[1]) * f)
            n = math.hypot(*t) or 1
            t = (t[0] / n, t[1] / n)
            extra = 0.0
        nx, ny = -t[1], t[0]
        return (p[0] + t[0] * extra + nx * v, p[1] + t[1] * extra + ny * v)


class BendAlongPath(EffectExtension):

    def effect(self):
        sel = list(self.svg.selection.values())
        if len(sel) != 2 or not isinstance(sel[-1], PathElement):
            raise inkex.AbortExtension(
                "Select the object or group first, then the path to bend it along.")
        target, guide_el = sel

        guide_doc = guide_el.path.to_absolute().transform(guide_el.composed_transform())
        segs = []
        for sub in CubicSuperPath(guide_doc):
            for a, b in zip(sub, sub[1:]):
                segs.append((tuple(a[1]), tuple(a[2]), tuple(b[0]), tuple(b[1])))
            break  # first subpath only
        if not segs:
            raise inkex.AbortExtension("The path has no length.")
        guide = Guide(segs)

        # Turn simple shapes into paths so they can bend.
        for el in list(target.descendants()):
            if isinstance(el, SHAPES) and el is not guide_el:
                path = el.to_path_element()
                # to_path_element keeps only style and transform; keep id, fill="..." and Ink/Stitch attributes too.
                for key, value in el.attrib.items():
                    if key not in GEOMETRY and key not in path.attrib:
                        path.set(key, value)
                el.replace_with(path)
        paths = [e for e in target.descendants() if isinstance(e, PathElement)]
        if isinstance(target, PathElement):
            paths = [target]
        skipped = [e for e in target.descendants()
                   if isinstance(e, ShapeElement) and not isinstance(e, (PathElement, inkex.Group))]

        # Every path in document coordinates.
        doc = {}
        for el in paths:
            T = el.composed_transform()
            doc[el] = (T, CubicSuperPath(el.path.to_absolute().transform(T)))

        bent = [e for e in paths if e is not guide_el]
        pts = [tuple(q) for e in bent for sub in doc[e][1] for node in sub for q in node]
        if not pts:
            raise inkex.AbortExtension("Nothing to bend in the first selected object.")
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)

        # Long axis and which end goes to the path start.
        if x1 - x0 >= y1 - y0:
            eu = (1.0, 0.0)
            ends = ((x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2))
        else:
            eu = (0.0, 1.0)
            ends = (((x0 + x1) / 2, y0), ((x0 + x1) / 2, y1))
        start = guide.pts[0]
        d0 = math.dist(ends[0], start)
        d1 = math.dist(ends[1], start)
        if d1 < d0:
            eu = (-eu[0], -eu[1])
            ends = (ends[1], ends[0])
        ev = (-eu[1], eu[0])
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        origin = ends[0]

        def uv(p):
            return ((p[0] - origin[0]) * eu[0] + (p[1] - origin[1]) * eu[1],
                    (p[0] - cx) * ev[0] + (p[1] - cy) * ev[1])

        vs = [uv(p)[1] for p in pts]
        guide.set_half_width(max(abs(min(vs)), abs(max(vs))))

        def warp(p):
            u, v = uv(p)
            return guide.place(u, v)

        step = self.svg.unittouu("%gmm" % STEP_MM)

        # New coordinates go in the target's parent space; transforms inside
        # the target are dropped.
        parent = target.getparent()
        inv = -parent.composed_transform() if parent is not None else Transform()
        for el in [target] + list(target.descendants()):
            if isinstance(el, (inkex.Group, PathElement)) and "transform" in el.attrib:
                del el.attrib["transform"]

        for el in paths:
            T, csp = doc[el]
            out = []
            for sub in csp:
                if el is guide_el:
                    out.append(sub)
                    continue
                new = []
                for a, b in zip(sub, sub[1:]):
                    seg = (tuple(a[1]), tuple(a[2]), tuple(b[0]), tuple(b[1]))
                    us = [uv(q)[0] for q in seg]
                    n = max(1, math.ceil((max(us) - min(us)) / step))
                    pieces, rest = [], seg
                    for i in range(n, 1, -1):
                        first, rest = split(rest, 1 / i)
                        pieces.append(first)
                    pieces.append(rest)
                    for pc in pieces:
                        w = [warp(q) for q in pc]
                        if not new:
                            new.append([list(w[0]), list(w[0]), list(w[0])])
                        new[-1][2] = list(w[1])
                        new.append([list(w[2]), list(w[3]), list(w[3])])
                if len(sub) == 1:
                    w = warp(sub[0][1])
                    new = [[list(w), list(w), list(w)]]
                out.append(new)
            path = inkex.Path(CubicSuperPath(out))
            el.path = path.transform(inv)
            if el.attrib.get(NODETYPES):
                del el.attrib[NODETYPES]
            # keep stroke width when a scaling transform was flattened
            scale = math.sqrt(abs(T.a * T.d - T.b * T.c))
            pscale = math.sqrt(abs(inv.a * inv.d - inv.b * inv.c))
            f = scale * pscale
            if abs(f - 1) > 1e-6:
                sw = el.style.get("stroke-width")
                if sw:
                    el.style["stroke-width"] = str(self.svg.unittouu(sw) * f)

        if skipped:
            self.msg("%d object(s) that are not shapes (text, clones, images) were not bent."
                     % len(skipped))


if __name__ == "__main__":
    BendAlongPath().run()

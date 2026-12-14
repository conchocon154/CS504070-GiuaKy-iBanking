"""Tiny SVG helper for drawing UML-style diagrams without external tools."""
import math
import html

INK = '#26374a'
FILL = '#eef4fb'
HEAD = '#d5e3f2'
LANE = '#f8fafd'
SOFT = '#fff7e6'
FONT = 'Arial, Helvetica, sans-serif'


def esc(t):
    return html.escape(str(t), quote=False)


class Box:
    def __init__(self, x, y, w, h):
        self.x, self.y, self.w, self.h = x, y, w, h

    @property
    def cx(self):
        return self.x + self.w / 2

    @property
    def cy(self):
        return self.y + self.h / 2

    def t(self, dx=0):
        return (self.cx + dx, self.y)

    def b(self, dx=0):
        return (self.cx + dx, self.y + self.h)

    def l(self, dy=0):
        return (self.x, self.cy + dy)

    def r(self, dy=0):
        return (self.x + self.w, self.cy + dy)

    @property
    def bottom(self):
        return self.y + self.h

    @property
    def right(self):
        return self.x + self.w


class SVG:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.parts = []

    def raw(self, s):
        self.parts.append(s)

    # ---------- primitives ----------
    def rect(self, x, y, w, h, rx=0, fill=FILL, stroke=INK, sw=1.3, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        self.raw(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
                 f'stroke="{stroke}" stroke-width="{sw}"{d}/>')
        return Box(x, y, w, h)

    def text(self, x, y, t, size=12.5, anchor='middle', weight='normal', italic=False,
             fill=INK, underline=False, lh=None):
        lines = str(t).split('\n')
        lh = lh or size * 1.25
        y0 = y - (len(lines) - 1) * lh / 2
        st = ' font-style="italic"' if italic else ''
        ud = ' text-decoration="underline"' if underline else ''
        for i, ln in enumerate(lines):
            self.raw(f'<text x="{x}" y="{y0 + i * lh:.1f}" text-anchor="{anchor}" '
                     f'dominant-baseline="central" font-family="{FONT}" font-size="{size}" '
                     f'font-weight="{weight}" fill="{fill}"{st}{ud}>{esc(ln)}</text>')

    def label(self, x, y, t, size=11.5, anchor='middle', italic=False, weight='normal'):
        lines = str(t).split('\n')
        w = max(len(l) for l in lines) * size * 0.55 + 8
        h = len(lines) * size * 1.25 + 3
        bx = {'middle': x - w / 2, 'start': x - 4, 'end': x - w + 4}[anchor]
        self.raw(f'<rect x="{bx:.1f}" y="{y - h / 2:.1f}" width="{w:.1f}" height="{h:.1f}" '
                 f'fill="#ffffff" fill-opacity="0.92"/>')
        self.text(x, y, t, size, anchor, italic=italic, weight=weight)

    def line(self, pts, end=None, start=None, dash=False, sw=1.3, color=INK):
        d = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)
        attrs = ''
        if end:
            attrs += f' marker-end="url(#{end})"'
        if start:
            attrs += f' marker-start="url(#{start})"'
        if dash:
            attrs += ' stroke-dasharray="6 4"'
        self.raw(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}"{attrs}/>')

    def path(self, d, end=None, dash=False, fill='none'):
        attrs = f' marker-end="url(#{end})"' if end else ''
        if dash:
            attrs += ' stroke-dasharray="6 4"'
        self.raw(f'<path d="{d}" fill="{fill}" stroke="{INK}" stroke-width="1.3"{attrs}/>')

    def poly(self, pts, fill=FILL, stroke=INK, sw=1.3):
        p = ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts)
        self.raw(f'<polygon points="{p}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def circle(self, cx, cy, r, fill=INK, stroke=INK, sw=1.3):
        self.raw(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def ellipse(self, cx, cy, rx, ry, fill=FILL, stroke=INK):
        self.raw(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="{stroke}" stroke-width="1.3"/>')

    # ---------- output ----------
    def svg(self):
        defs = f'''<defs>
<marker id="open" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="12" markerHeight="12" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M1,1 L11,6 L1,11" fill="none" stroke="{INK}" stroke-width="1.4"/></marker>
<marker id="filled" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M1,1 L11,6 L1,11 z" fill="{INK}"/></marker>
<marker id="tri" viewBox="0 0 16 16" refX="15" refY="8" markerWidth="16" markerHeight="16" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M1,1 L15,8 L1,15 z" fill="#ffffff" stroke="{INK}" stroke-width="1.3"/></marker>
<marker id="diamond" viewBox="0 0 20 12" refX="19" refY="6" markerWidth="20" markerHeight="12" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M1,6 L10,1 L19,6 L10,11 z" fill="{INK}"/></marker>
</defs>'''
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}">{defs}'
                f'<rect width="{self.w}" height="{self.h}" fill="#ffffff"/>' + ''.join(self.parts) + '</svg>')


# ---------- UML building blocks ----------
def actor(s, cx, y, name):
    """Stick figure; y is roughly the hip line."""
    s.circle(cx, y - 46, 10, fill='#ffffff')
    s.line([(cx, y - 36), (cx, y - 2)])
    s.line([(cx - 18, y - 24), (cx + 18, y - 24)])
    s.line([(cx - 15, y + 24), (cx, y - 2), (cx + 15, y + 24)])
    s.text(cx, y + 40, name, 12.5, weight='bold')


def ell_pt(cx, cy, rx, ry, tx, ty):
    dx, dy = tx - cx, ty - cy
    k = 1 / math.sqrt((dx / rx) ** 2 + (dy / ry) ** 2)
    return (cx + dx * k, cy + dy * k)


def lanes(s, names, xs, top, height, head=34):
    for i, n in enumerate(names):
        x0, x1 = xs[i], xs[i + 1]
        s.rect(x0, top, x1 - x0, height, fill=LANE, sw=1.2)
        s.rect(x0, top, x1 - x0, head, fill=HEAD, sw=1.2)
        s.text((x0 + x1) / 2, top + head / 2, n, 13.5, weight='bold')


def action(s, cx, cy, t, w=180, fill=FILL):
    n = len(t.split('\n'))
    h = 16 * n + 18
    s.rect(cx - w / 2, cy - h / 2, w, h, rx=14, fill=fill)
    s.text(cx, cy, t, 12.5)
    return Box(cx - w / 2, cy - h / 2, w, h)


def decision(s, cx, cy, r=20, q=None, q_side='right'):
    s.poly([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill='#ffffff')
    if q:
        if q_side == 'right':
            s.text(cx + r + 6, cy - r + 2, q, 11.5, anchor='start', italic=True)
        else:
            s.text(cx - r - 6, cy - r + 2, q, 11.5, anchor='end', italic=True)
    return Box(cx - r, cy - r, 2 * r, 2 * r)


def start(s, cx, cy):
    s.circle(cx, cy, 10)
    return Box(cx - 10, cy - 10, 20, 20)


def end(s, cx, cy):
    s.circle(cx, cy, 12, fill='#ffffff', sw=1.6)
    s.circle(cx, cy, 7.5)
    return Box(cx - 12, cy - 12, 24, 24)


def flow(s, pts, guard=None, at=None, anchor='middle'):
    s.line(pts, end='filled')
    if guard and at:
        s.label(at[0], at[1], guard, 11.5, anchor=anchor)


def cls(s, x, y, w, name, attrs=(), methods=None, stereo=None, fs=12.3, head_fill=HEAD):
    lh = 16
    hh = 28 + (14 if stereo else 0)
    ah = len(attrs) * lh + 10 if attrs else 12
    mh = (len(methods) * lh + 10) if methods else (12 if methods is not None else 0)
    h = hh + ah + mh
    s.rect(x, y, w, h, fill='#ffffff', sw=1.4)
    s.rect(x, y, w, hh, fill=head_fill, sw=1.4)
    if stereo:
        s.text(x + w / 2, y + 12, f'«{stereo}»', 11)
        s.text(x + w / 2, y + 29, name, 13, weight='bold')
    else:
        s.text(x + w / 2, y + hh / 2, name, 13, weight='bold')
    yy = y + hh + 5 + lh / 2
    for a in attrs:
        s.text(x + 8, yy, a, fs, anchor='start')
        yy += lh
    if methods is not None:
        my = y + hh + ah
        s.line([(x, my), (x + w, my)], sw=1.4)
        yy = my + 5 + lh / 2
        for m in methods:
            s.text(x + 8, yy, m, fs, anchor='start')
            yy += lh
    return Box(x, y, w, h)


def assoc(s, pts, m1=None, m2=None, name=None, end=None, start=None, dash=False,
          s1=1, s2=-1, name_seg=0, name_side=-1, name_off=13):
    s.line(pts, end=end, start=start, dash=dash)

    def place(p, q, m, side):
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy) or 1
        ux, uy = dx / L, dy / L
        px, py = -uy * side, ux * side
        x = p[0] + ux * 18 + px * 9
        y = p[1] + uy * 18 + py * 9
        anchor = 'start' if px > 0.3 else ('end' if px < -0.3 else 'middle')
        s.text(x, y, m, 11.5, anchor=anchor)

    if m1:
        place(pts[0], pts[1], m1, s1)
    if m2:
        place(pts[-1], pts[-2], m2, s2)
    if name:
        p, q = pts[name_seg], pts[name_seg + 1]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy) or 1
        px, py = -dy / L * name_side, dx / L * name_side
        anchor = 'start' if px > 0.3 else ('end' if px < -0.3 else 'middle')
        s.text(mx + px * name_off, my + py * name_off, name, 11.5, anchor=anchor, italic=True)


def frame(s, x1, y1, x2, y2, kind, guard, else_y=None, else_guard=None):
    s.rect(x1, y1, x2 - x1, y2 - y1, fill='none', sw=1.2)
    w = len(kind) * 7.5 + 16
    s.poly([(x1, y1), (x1 + w, y1), (x1 + w, y1 + 12), (x1 + w - 8, y1 + 20), (x1, y1 + 20)],
           fill=HEAD, sw=1.2)
    s.text(x1 + 6, y1 + 10, kind, 11.5, anchor='start', weight='bold')
    s.text(x1 + w + 8, y1 + 11, guard, 11.5, anchor='start')
    if else_y:
        s.line([(x1, else_y), (x2, else_y)], dash=True, sw=1.1)
        s.text(x1 + 8, else_y + 12, else_guard, 11.5, anchor='start')


def lifeline_box(s, cx, top, name, w=None):
    w = w or max(110, len(name) * 7.6 + 24)
    s.rect(cx - w / 2, top, w, 36, fill=HEAD)
    s.text(cx, top + 18, name, 12.5, weight='bold', underline=True)
    return top + 36


def msg(s, x1, x2, y, t, ret=False, size=11.8):
    s.line([(x1, y), (x2, y)], end='open' if ret else 'filled', dash=ret)
    s.text((x1 + x2) / 2, y - 9, t, size)


def self_msg(s, x, y, t, w=34, h=22):
    s.line([(x, y), (x + w, y), (x + w, y + h), (x + 2, y + h)], end='filled')
    s.text(x + w + 6, y + h / 2, t, 11.8, anchor='start')


def box3d(s, x, y, w, h, d=14, fill=FILL):
    s.poly([(x, y + d), (x + d, y), (x + w, y), (x + w - d, y + d)], fill='#c9d9ea')
    s.poly([(x + w - d, y + d), (x + w, y), (x + w, y + h - d), (x + w - d, y + h)], fill='#b7cbe0')
    s.rect(x, y + d, w - d, h - d, fill=fill, sw=1.3)
    return Box(x, y + d, w - d, h - d)


def cylinder(s, cx, y, w, h, label):
    ry = 10
    x0, x1 = cx - w / 2, cx + w / 2
    s.raw(f'<path d="M{x0},{y + ry} L{x0},{y + h - ry} A{w / 2},{ry} 0 0 0 {x1},{y + h - ry} '
          f'L{x1},{y + ry}" fill="{FILL}" stroke="{INK}" stroke-width="1.3"/>')
    s.ellipse(cx, y + ry, w / 2, ry, fill='#dbe7f4')
    s.text(cx, y + h / 2 + 6, label, 12.5)
    return Box(x0, y, w, h)


def component(s, x, y, w, h, name, sub=None, fill=FILL):
    s.rect(x, y, w, h, fill=fill)
    ix, iy = x + w - 24, y + 8
    s.rect(ix, iy, 14, 18, fill='#ffffff', sw=1.1)
    s.rect(ix - 4, iy + 3, 8, 4, fill='#ffffff', sw=1.1)
    s.rect(ix - 4, iy + 11, 8, 4, fill='#ffffff', sw=1.1)
    s.text(x + w / 2 - 6, y + 16, '«component»', 10.5)
    s.text(x + w / 2 - 6, y + 34, name, 12.5, weight='bold')
    if sub:
        s.text(x + w / 2, y + h - 16, sub, 10.8, italic=True)
    return Box(x, y, w, h)

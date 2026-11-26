"""xLeverage mark directions, 100 x 100 box, filled geometry only."""
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.varLib.instancer import instantiateVariableFont

def brackets(t=11, h=84, w=26, inset=8):
    y0 = (100 - h) / 2; y1 = y0 + h; L = inset; R = 100 - inset
    left = f"M{L} {y0}h{w}v{t}h{-(w-t)}v{h-2*t}h{w-t}v{t}h{-w}Z"
    right = f"M{R} {y0}h{-w}v{t}h{w-t}v{h-2*t}h{-(w-t)}v{t}h{w}Z"
    return left + right

def x_cross(c=50, s=19, t=11):
    """An x of two bars with square-cut ends, centred."""
    import math
    k = t / 2 / math.sqrt(2)
    a = f"M{c-s-k} {c-s+k}L{c-s+k} {c-s-k}L{c+s+k} {c+s-k}L{c+s-k} {c+s+k}Z"
    b = f"M{c+s-k} {c-s-k}L{c+s+k} {c-s+k}L{c-s+k} {c+s+k}L{c-s-k} {c+s-k}Z"
    return a + b

def mark_A():   # [x]
    return brackets() + x_cross()

def mark_C():   # [≡] the index: three constituents with different weights
    bars = "".join(f"M34 {y}h{w}v11h{-w}Z" for y, w in ((28, 32), (44.5, 22), (61, 27)))
    return brackets() + bars

def mark_D():   # [·] a single solid square: one thesis, held in a basket
    return brackets() + "M37 37h26v26h-26Z"

def mark_E():   # [x] where the x's rising stroke breaks out of the bracket: leverage
    import math
    t = 11; k = t / 2 / math.sqrt(2)
    up = f"M{31-k} {69+k}L{31+k} {69-k}" + f"L{90+k} {10-k}L{90-k} {10+k}" + "Z"
    up = f"M{31-k} {69-k}L{31+k} {69+k}L{88+k} {12+k}L{88-k} {12-k}Z"
    down = f"M{31-k} {31+k}L{31+k} {31-k}L{69+k} {69-k}L{69-k} {69+k}Z"
    head = "M74 6H94V26H86V14H74Z"
    left = "M8 8h26v11h-15v62h15v11h-26Z"
    right = "M92 81v11h-26v-11h15v-30h11Z"
    return left + right + down + up + head

def text_path(text, font, wght, tracking=-0.02, size=100, axes=None):
    f = TTFont(font)
    loc = {"wght": wght}; loc.update(axes or {})
    loc = {k: v for k, v in loc.items() if k in [a.axisTag for a in f["fvar"].axes]} if "fvar" in f else {}
    if loc: f = instantiateVariableFont(f, loc)
    gs = f.getGlyphSet(); cmap = f.getBestCmap(); upm = f["head"].unitsPerEm
    sc = size / upm; pen = SVGPathPen(gs); bp = BoundsPen(gs); x = 0
    for ch in text:
        g = cmap[ord(ch)]
        for p in (pen, bp):
            gs[g].draw(TransformPen(p, (sc, 0, 0, -sc, x, 0)))
        x += gs[g].width * sc + tracking * size
    return pen.getCommands(), bp.bounds


def cap_height(font, wght, axes=None, size=100):
    """Height of 'L' in the same units as text_path (top of L to baseline)."""
    d, (x0, y0, x1, y1) = text_path("L", font, wght, 0, size, axes)
    return -y0

def bracket_lockup(word, font, wght, tracking, mark_fill, word_fill, axes=None, scale=1.16, gap=0.10, mark=None):
    """[x] + word, the mark standing in for the x. Bracket height = cap height x scale,
    centred on the caps; the gap after the mark is `gap` x cap height."""
    d, (x0, y0, x1, y1) = text_path(word, font, wght, tracking, 100, axes)
    cap = cap_height(font, wght, axes)
    bh = cap * scale                  # bracket height, 84 of the mark's 100 units
    ms = bh / 0.84                    # full mark box
    top = -cap - (bh - cap) / 2       # bracket top relative to baseline
    my = top - ms * 0.08              # mark box top (brackets start at 8 units)
    mx = -ms * 0.08                   # trim the mark's left inset
    wx = ms * 0.84 + cap * gap - x0   # word starts after the right bracket
    vx0 = 0; vy0 = min(my + ms * 0.08, y0); vx1 = wx + x1; vy1 = max(y1, my + ms * 0.92)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vx0:.1f} {vy0:.1f} {vx1-vx0:.1f} {vy1-vy0:.1f}"><title>[x]Leverage</title>'
            f'<g transform="translate({mx:.2f} {my:.2f}) scale({ms/100:.4f})"><path fill="{mark_fill}" d="{mark or mark_final()}"/></g>'
            f'<path transform="translate({wx:.2f} 0)" fill="{word_fill}" d="{d}"/></svg>')


def x_flush(a=31.0, b=69.0, t=11.0):
    """An x whose arms are cut flush to a square box [a, b]: every edge is horizontal, vertical or 45 degrees.
    t is the stroke measured perpendicular to the arm."""
    k = t / 2 * 2 ** 0.5  # half-width measured along an axis
    def P(pts): return "M" + "L".join(f"{x:.3f} {y:.3f}" for x, y in pts) + "Z"
    bar1 = [(a, a), (a + k, a), (b, b - k), (b, b), (b - k, b), (a, a + k)]            # top-left to bottom-right
    bar2 = [(100 - x, y) for x, y in bar1][::-1]                                       # mirrored, same winding
    return P(bar1) + P(bar2)

def mark_final():
    return brackets() + x_flush(30.0, 70.0, 11.0)

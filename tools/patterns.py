"""Noether dither pattern library. Every tile is built on the same 64 x 64 blue-noise mask, so all tiles
are seamless and every pattern in the brand shares one grain."""
import base64, io, pathlib, sys
import numpy as np
from PIL import Image
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import dither as D

MINT, GREEN, INK, W, PAPER = "#97FCB9", "#50D27B", "#04070A", "#FFFFFF", "#E9FBEF"
Y, K = MINT, INK
LONG, SHORT = GREEN, "#FF6B6B"
CELL = 1
MASK = D.blue_noise()

def tile_bits(L):
    """L is an (h, w) field whose size is a multiple of 64 in each axis; returns seamless bits."""
    h, w = L.shape
    return (L > np.tile(MASK, (h // 64, w // 64))).astype(np.uint8)

def to_img(bits, fg, bg, cell=CELL):
    return D.colorize(bits, fg, bg).resize((bits.shape[1] * cell, bits.shape[0] * cell), Image.NEAREST)

def save(img, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("P", palette=Image.ADAPTIVE, colors=4).save(path, optimize=True)

DENSITIES = [5, 10, 20, 30, 40, 50, 60, 70, 80, 90]
COLORWAYS = {"mint-on-ink": (MINT, INK), "green-on-ink": (GREEN, INK), "white-on-ink": (W, INK), "ink-on-mint": (INK, MINT),
             "ink-on-paper": (INK, PAPER), "long-on-ink": (LONG, INK), "short-on-ink": (SHORT, INK)}

def build(root):
    out = root / "assets/Patterns"
    # 1. density tiles: 64 x 64 cells -> 128 px seamless squares
    for cw, (fg, bg) in COLORWAYS.items():
        if cw.startswith(("long", "short", "green", "white")):
            levels = [10, 20, 30, 50]
        else:
            levels = DENSITIES
        for d in levels:
            save(to_img(tile_bits(np.full((64, 64), d / 100)), fg, bg), out / "density" / f"xl-density-{d:02d}-{cw}.png")
    # 2. fades: repeat-x tiles, 128 px wide, 512 px tall; dense at the top
    y = np.linspace(0, 1, 256)[:, None] * np.ones((1, 64))
    for name, L in {"fade-down": (1 - y) ** 1.6, "fade-up": y ** 1.6,
                    "dissolve-down": np.clip((0.78 - y) / 0.6, 0, 1) ** 1.3}.items():
        for cw in ("mint-on-ink", "ink-on-mint", "ink-on-paper"):
            fg, bg = COLORWAYS[cw]
            save(to_img(tile_bits(L), fg, bg), out / "fades" / f"xl-{name}-{cw}.png")
    # 3. radial glow, 1024 px square
    yy, xx = np.mgrid[0:512, 0:512] / 512.0
    r = np.sqrt((xx - .5) ** 2 + (yy - .5) ** 2)
    save(to_img(tile_bits(np.clip(1 - r / 0.5, 0, 1) ** 2.2), Y, K), out / "fades" / "xl-glow-mint-on-ink.png")
    # 4. data viz examples
    save(chart_fill(1600, 560), out / "data" / "xl-chart-fill-example.png")
    save(depth_chart(1600, 560), out / "data" / "xl-depth-chart-example.png")
    print("patterns ok")

def price_series(n, seed=7):
    rng = np.random.default_rng(seed)
    s = np.cumsum(rng.normal(0.06, 1, n)); s = np.convolve(s, np.ones(9) / 9, "same")
    return (s - s.min()) / np.ptp(s)

def chart_fill(Wd, Hd, fg=Y, bg=K, seed=7, top=0.12, bottom=0.92):
    """Price line with a dithered area fill: dense under the line, fading to nothing at the base."""
    w, h = Wd // CELL, Hd // CELL
    s = price_series(w, seed)[5:-5]; s = np.interp(np.linspace(0, len(s) - 1, w), np.arange(len(s)), s)
    line_y = (bottom - (bottom - top) * s) * h
    yy = np.arange(h)[:, None]
    below = yy >= line_y[None, :]
    t = np.clip((yy - line_y[None, :]) / (bottom * h - line_y[None, :] + 1e-6), 0, 1)
    L = np.where(below, 0.62 * (1 - t) ** 1.8, 0)
    bits = D.dither(L.astype(np.float32))
    img = to_img(bits, fg, bg)
    # crisp 2 px line on top
    from PIL import ImageDraw
    dr = ImageDraw.Draw(img)
    pts = [(x * CELL, float(line_y[x] * CELL)) for x in range(w)]
    dr.line(pts, fill=fg, width=3)
    return img

def depth_chart(Wd, Hd, seed=3):
    """Order-book depth: bids (long) rise to the left, asks (short) to the right, as dithered areas."""
    w, h = Wd // CELL, Hd // CELL; rng = np.random.default_rng(seed)
    mid = w // 2
    bid = np.cumsum(rng.gamma(2, 1, mid))[::-1]; ask = np.cumsum(rng.gamma(2, 1, w - mid))
    depth = np.concatenate([bid, ask]); depth = depth / depth.max()
    ytop = (0.95 - 0.8 * depth) * h
    yy = np.arange(h)[:, None]
    inside = (yy >= ytop[None, :]) & (yy < 0.95 * h)
    t = np.clip((yy - ytop[None, :]) / (0.95 * h - ytop[None, :] + 1e-6), 0, 1)
    L = np.where(inside, 0.55 * (1 - t) ** 1.3 + 0.08, 0).astype(np.float32)
    bits = D.dither(L)
    rgb = np.zeros((h, w, 3), np.uint8)
    hx = lambda c: [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    xs = np.arange(w)[None, :].repeat(h, 0)
    rgb[(bits == 1) & (xs < mid)] = hx(LONG); rgb[(bits == 1) & (xs >= mid)] = hx(SHORT)
    edge = np.abs(yy - ytop[None, :]) < 1.0
    rgb[edge & (xs < mid)] = hx(LONG); rgb[edge & (xs >= mid)] = hx(SHORT)
    return Image.fromarray(rgb).resize((w * CELL, h * CELL), Image.NEAREST)

if __name__ == "__main__":
    build(HERE.parent if HERE.name == "tools" else HERE / "kit")

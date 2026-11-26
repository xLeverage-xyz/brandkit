"""xLeverage brand kit. Run: python3 tools/build.py (from the kit root or anywhere)."""
import base64, io, json, pathlib, re, sys
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dither as D
import logo as LG
import hashlib

ROOT = HERE.parent if HERE.name == "tools" else HERE / "kit"
FONTS = ROOT / "fonts" if (ROOT / "fonts/Archivo.ttf").exists() else HERE / "fonts"
INK, MINT, GREEN, WHITE = "#04070A", "#97FCB9", "#50D27B", "#FFFFFF"
PAPER, SURFACE, LINE, MUTED, SHORT = "#E9FBEF", "#0B1115", "#1B242B", "#7E8C86", "#FF6B6B"
CELL = 1  # one dot = one pixel at 1x: the grain of a fine print

# ------------------------------------------------------------------ logo
MARK = LG.mark_final()
ARCHIVO = str(FONTS / "Archivo.ttf")
WGHT, WDTH, TRACK = 580, 112, -0.02

def write(rel, s):
    p = ROOT / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(s)

def mark_svg(fill, bg=None, pad=0, radius=0, title="xLeverage"):
    v = 100 + 2 * pad
    bgr = f'<rect width="{v}" height="{v}" rx="{radius}" fill="{bg}"/>' if bg else ""
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-pad} {-pad} {v} {v}"><title>{title}</title>{bgr.replace("<rect ", f"<rect x=\"{-pad}\" y=\"{-pad}\" ")}<path fill="{fill}" d="{MARK}"/></svg>'

def lockup_svg(mf, wf):
    """[x]Leverage: the mark stands in for the x. See logo.bracket_lockup for construction."""
    return LG.bracket_lockup("Leverage", ARCHIVO, WGHT, TRACK, mf, wf, {"wdth": WDTH}, gap=0.12, mark=MARK)

def build_logos():
    for v, (mf, wf) in {"mint": (MINT, WHITE), "white": (WHITE, WHITE), "ink": (INK, INK), "all-mint": (MINT, MINT)}.items():
        write(f"assets/Logos/xl-logo-{v}.svg", lockup_svg(mf, wf))
    for v, c in {"mint": MINT, "green": GREEN, "white": WHITE, "ink": INK}.items():
        write(f"assets/Logos/xl-mark-{v}.svg", mark_svg(c))
    write("assets/Logos/xl-app-tile.svg", mark_svg(INK, MINT, pad=22, radius=30))
    write("assets/Logos/xl-app-tile-ink.svg", mark_svg(MINT, INK, pad=22, radius=30))
    write("assets/Favicons/favicon.svg", mark_svg(INK, MINT, pad=16, radius=22))

# ------------------------------------------------------------------ dither
def dither_img(fn, W_, H_, scale=1, boxes=(), fg=MINT, bg=INK, work=None, **kw):
    bw, bh = W_ // CELL, H_ // CELL
    ww, wh = work or (bw, bh)
    L = fn(wh, ww, **kw)
    if boxes: L = D.hush(L, boxes)
    if (ww, wh) != (bw, bh):
        L = np.asarray(Image.fromarray(L.astype(np.float32), "F").resize((bw, bh), Image.BICUBIC))
    img = D.colorize(D.dither(np.clip(L, 0, 1)), fg, bg)
    return img.resize((bw * CELL * scale, bh * CELL * scale), Image.NEAREST)

def save_png(img, path):
    path = pathlib.Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("P", palette=Image.ADAPTIVE, colors=4).save(path, optimize=True)

def uri(img):
    b = io.BytesIO(); img.convert("P", palette=Image.ADAPTIVE, colors=4).save(b, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()

# thesis plates: one scene per thesis
PLATES = {
    "track":     (D.track,     "Running shoes",      {}),
    "seascape":  (D.seascape,  "Water and shipping", {}),
    "mountains": (D.mountains, "Metals and mining",  {"work": (960, 540)}),
    "eclipse":   (D.eclipse,   "Space economy",      {}),
    "clouds":    (D.clouds,    "AI and compute",     {}),
    "planet":    (D.planet,    "Climate",            {}),
}
COLORWAYS = {"mint-on-ink": (MINT, INK), "green-on-ink": (GREEN, INK), "white-on-ink": (WHITE, INK), "ink-on-mint": (INK, MINT)}

def build_plates():
    out = ROOT / "assets/Plates"
    for name, (fn, _, kw) in PLATES.items():
        W_, H_ = (1080, 1080) if name == "planet" else (1920, 1080)
        for cw, (fg, bg) in COLORWAYS.items():
            k = dict(kw)
            if name == "planet" and cw == "ink-on-mint": k["shadow_ink"] = True
            save_png(dither_img(fn, W_, H_, 2, fg=fg, bg=bg, **k), out / f"xl-plate-{name}-{cw}@2x.png")
        print("plate", name)

# ------------------------------------------------------------------ Genesis series (finance x web3 art)
SERIES = [  # (render name, number, title, line)
    ("clouds_lever", "01", "Above the clouds", "A small weight, placed with conviction."),
    ("perpetual", "02", "Perpetual", "A market that never expires."),
    ("ticker_tunnel", "03", "Ticker tunnel", "Every price, all at once."),
    ("globe", "04", "Global markets", "Open everywhere, all the time."),
    ("ridgeline", "05", "Market memory", "Every line, a history of conviction."),
    ("the_block", "06", "The block", "Built one piece at a time."),
    ("coin_towers", "07", "Store of value", "What holds, compounds."),
    ("liquidity", "08", "Liquidity", "Capital flows around what holds value."),
]
TRI = ["#04070A", "#50D27B", "#97FCB9", "#FFFFFF"]      # ink, green, mint, white: the tri-tone dither
TRI_LIGHT = ["#97FCB9", "#50D27B", "#04070A"]           # on mint: light becomes ink
THESES = ["RUNNING SHOES", "SPACE ECONOMY", "AI COMPUTE", "WATER", "GLP-1", "NUCLEAR", "ROBOTICS", "LUXURY", "DEFENSE", "COPPER", "LONGEVITY", "ESPORTS"]
MOTTO = "Trade the thesis."
SUB = "Have a view on the world? Turn it into a position."
RENDERS = HERE / "renders"

def art_L(name, portrait=False):
    """Cached luminance render at 1920 x 1080 (or the portrait render). Renders and caches if missing."""
    import art2 as A2
    if portrait:
        f = RENDERS / f"{name}_portrait.npy"
        if not f.exists():
            import art3 as A3
            if name == "clouds_lever": L = A2.clouds_lever(1280, 720, cam=(5.0, 4.6, -21.0), target=(1.2, 4.6, 0.0), fov=1.25)
            elif hasattr(A3, name): L = getattr(A3, name)(1920, 1080)
            else: L = getattr(A2, name)(1920, 1080)
            np.save(f, L.astype(np.float32))
        L = np.load(f)
        if name == "clouds_lever":
            L = np.clip(np.asarray(Image.fromarray(L, "F").resize((1080, 1920), Image.BICUBIC)), 0, 1)
            L = np.clip((L - 0.03) / 0.9, 0, 1) ** 1.2
        return L
    if name == "clouds_lever":
        f = RENDERS / "clouds_lever_1280.npy"
        if not f.exists(): np.save(f, A2.clouds_lever(720, 1280).astype(np.float32))
        L = np.load(f)
        L = np.clip(np.asarray(Image.fromarray(L, "F").resize((1920, 1080), Image.BICUBIC)), 0, 1)
        return np.clip((L - 0.03) / 0.9, 0, 1) ** 1.2
    f = RENDERS / f"{name}_1920.npy"
    if not f.exists():
        import art3 as A3
        src = A3 if hasattr(A3, name) else A2
        np.save(f, getattr(src, name)(1080, 1920).astype(np.float32))
    return np.load(f)

def crop_L(L, x0, y0, x1, y1, out_w, out_h):
    """Crop a fractional region of a luminance render and resample to the dither grid."""
    h, w = L.shape
    c = L[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]
    if c.shape != (out_h, out_w):
        c = np.asarray(Image.fromarray(c.astype(np.float32), "F").resize((out_w, out_h), Image.BICUBIC))
    return np.clip(c, 0, 1)

def art_img(L, W_, H_, fg=MINT, bg=INK, boxes=(), region=(0, 0, 1, 1), pal=None):
    """Crop, hush and dither a render. Tri-tone by default; pass fg/bg with pal=False for two-tone."""
    bw, bh = W_ // CELL, H_ // CELL
    c = crop_L(L, *region, bw, bh)
    if boxes: c = D.hush(c, boxes, protect=False)
    if pal is None: pal = TRI if bg == INK else TRI_LIGHT
    if pal is False: return D.colorize(D.dither(c), fg, bg).resize((bw * CELL, bh * CELL), Image.NEAREST)
    return D.dither_levels(c, pal).resize((bw * CELL, bh * CELL), Image.NEAREST)

def fit(L, W_, H_, fx=0.5, fy=0.5, zoom=1.0):
    """Largest region of L with the aspect W_/H_ (divided by zoom), centred near (fx, fy)."""
    h, w = L.shape; a = W_ / H_
    rw, rh = (1.0, (w / a) / h) if w / h < a or True else (1.0, 1.0)
    if (w / a) <= h: rw, rh = 1.0, (w / a) / h
    else: rw, rh = (h * a) / w, 1.0
    rw /= zoom; rh /= zoom
    x0 = min(max(fx - rw / 2, 0), 1 - rw); y0 = min(max(fy - rh / 2, 0), 1 - rh)
    return (x0, y0, x0 + rw, y0 + rh)

def art_id(title):
    return "0x" + hashlib.sha256(title.encode()).hexdigest()[:4] + "…" + hashlib.sha256(title[::-1].encode()).hexdigest()[:4]

def build_series():
    out = ROOT / "assets/Art"
    for name, num, title, _ in SERIES:
        L = art_L(name)
        L2 = np.clip(np.asarray(Image.fromarray(L.astype(np.float32), "F").resize((3840, 2160), Image.BICUBIC)), 0, 1)
        editions = {"tri-tone": TRI, "mint-on-ink": [INK, MINT], "white-on-ink": [INK, WHITE], "ink-on-mint": TRI_LIGHT}
        for cw, pal in editions.items():
            save_png(D.dither_levels(L2, pal), out / f"xl-genesis-{num}-{name.replace('_', '-')}-{cw}@2x.png")
        print("art", name)

# ------------------------------------------------------------------ templates
def b64f(p): return base64.b64encode(pathlib.Path(p).read_bytes()).decode()
FF = (f"@font-face{{font-family:'Archivo';src:url(data:font/ttf;base64,{b64f(FONTS/'Archivo.ttf')}) format('truetype');font-weight:100 900;font-stretch:62% 125%}}"
      f"@font-face{{font-family:'Geist Mono';src:url(data:font/ttf;base64,{b64f(FONTS/'GeistMono.ttf')}) format('truetype');font-weight:100 900}}")

def page(Wd, Hd, body, bg=INK, fg=WHITE):
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{FF}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{Wd}px;height:{Hd}px;overflow:hidden;background:{bg};color:{fg}}}
body{{position:relative;font-family:'Archivo',sans-serif;-webkit-font-smoothing:antialiased}}
.a{{position:absolute}} .img{{position:absolute;image-rendering:pixelated}}
.lk svg{{height:100%;width:auto;display:block}}
.h{{font-weight:560;font-stretch:112%;letter-spacing:-0.03em;line-height:1}}
.lead{{font-weight:400;letter-spacing:-0.01em;line-height:1.4}}
.mono{{font-family:'Geist Mono',monospace;letter-spacing:0}}
.m{{color:{MUTED}}} .fig{{font-weight:560;font-stretch:112%;letter-spacing:-0.03em;font-variant-numeric:tabular-nums}}
.chip{{display:inline-flex;align-items:center;gap:8px;border:1px solid {LINE};border-radius:999px;padding:6px 12px;font:500 14px 'Geist Mono',monospace}}
</style></head><body>{body}</body></html>"""

def lk(mf, wf, h): return f'<div class="lk" style="height:{h}px">{lockup_svg(mf, wf)}</div>'

def tile_uri(rel): return "data:image/png;base64," + b64f(ROOT / "assets/Patterns" / rel)

# ------------------------------------------------------------------ design system
def frame(W_, H_, inset=24, col=MINT, tick=16, alpha=0.30):
    """Terminal frame: a hairline border with corner ticks."""
    x0, y0, x1, y1 = inset, inset, W_ - inset, H_ - inset
    ln = f"rgba(151,252,185,{alpha})" if col == MINT else f"rgba(4,7,10,{alpha + 0.2})"
    t = "".join(f'<path d="M{x} {y + dy * tick}V{y}H{x + dx * tick}" fill="none" stroke="{col}" stroke-width="2"/>'
                for x, y, dx, dy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)))
    return (f'<svg class="a" style="left:0;top:0" width="{W_}" height="{H_}"><rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" '
            f'fill="none" stroke="{ln}" stroke-width="1"/>{t}</svg>')

def meta(text, x=None, y=None, right=None, bottom=None, col=MINT, size=13):
    pos = "".join(f"{k}:{v}px;" for k, v in (("left", x), ("top", y), ("right", right), ("bottom", bottom)) if v is not None)
    return f'<div class="a mono" style="{pos}font-size:{size}px;letter-spacing:.08em;text-transform:uppercase;color:{col};opacity:.85">{text}</div>'

def ticker(W_, y, h=40, col=MINT, bg=INK, size=14, offset=0):
    """Thesis ticker: the names of thesis markets, never prices (no fake numbers in public)."""
    items = (THESES * 3)[offset:offset + 24]
    txt = "".join(f'<span style="margin-right:34px"><span style="opacity:.6">[x]</span>&nbsp;{t}</span>' for t in items)
    ln = "rgba(151,252,185,.25)" if bg == INK else "rgba(4,7,10,.3)"
    return (f'<div class="a mono" style="left:0;top:{y}px;width:{W_}px;height:{h}px;background:{bg};border-top:1px solid {ln};'
            f'white-space:nowrap;overflow:hidden;font-size:{size}px;letter-spacing:.08em;color:{col};display:flex;align-items:center;padding-left:24px">{txt}</div>')

def brackets_svg(H_, col=MINT, t=None, arm=None):
    """The [ and ] of the logo, scaled up as a frame. Proportions follow the mark: stroke 11, arms 26 of 84."""
    t = t or H_ * 11 / 84; arm = arm or H_ * 26 / 84
    left = f'<svg width="{arm:.1f}" height="{H_}" viewBox="0 0 {arm:.1f} {H_}"><path fill="{col}" d="M0 0h{arm:.1f}v{t:.1f}h{-(arm - t):.1f}v{H_ - 2 * t:.1f}h{arm - t:.1f}v{t:.1f}h{-arm:.1f}Z"/></svg>'
    right = f'<svg width="{arm:.1f}" height="{H_}" viewBox="0 0 {arm:.1f} {H_}"><path fill="{col}" d="M{arm:.1f} 0h{-arm:.1f}v{t:.1f}h{arm - t:.1f}v{H_ - 2 * t:.1f}h{-(arm - t):.1f}v{t:.1f}h{arm:.1f}Z"/></svg>'
    return left, right, arm

def poster(num, name, title, line, light=False):
    """Genesis poster 1080 x 1350: framed plate, terminal labels, caption."""
    L = art_L(name)
    bg, word = (MINT, INK) if light else (INK, WHITE)
    plate = uri(art_img(L, 1032, 1032, bg=bg, region=fit(L, 1032, 1032, fy=0.5)))
    muted = "#2E5C40" if light else MUTED
    return page(1080, 1350, f"""
<img class="img" src="{plate}" style="left:24px;top:24px;width:1032px;height:1032px">
{frame(1080, 1350, col=INK if light else MINT)}
<div class="a" style="left:24px;right:24px;top:1056px;height:1px;background:{'rgba(4,7,10,.35)' if light else 'rgba(151,252,185,.3)'}"></div>
{meta(f"GENESIS {num}/08", x=48, y=48, col=INK if light else MINT)}{meta(art_id(title), right=48, y=48, col=INK if light else MINT)}
<div class="a h" style="left:52px;top:1090px;font-size:68px;color:{word}">{title}</div>
<div class="a lead" style="left:54px;top:1178px;font-size:23px;color:{muted}">{line}</div>
<div class="a" style="right:52px;bottom:56px">{lk(INK if light else MINT, word, 30)}</div>
{meta("xleverage.xyz", x=54, bottom=58, col=INK if light else MINT)}""", bg=bg, fg=word)

def banner_terminal(name, motto=None, sub=None, fy=0.5, zoom=1.0, art_right=False):
    """X banner with the terminal frame, labels, thesis ticker, logo lower right (the photo covers lower left)."""
    L = art_L(name)
    boxes = [(0.74, 0.62, 1.0, 1.0)]
    if motto: boxes.append((0.0, 0.0, 0.46, 0.62) if not art_right else (0.0, 0.0, 0.5, 1.0))
    img = uri(art_img(L, 1500, 460, boxes=boxes, region=fit(L, 1500, 460, fy=fy, zoom=zoom)))
    body = f'<img class="img" src="{img}" style="left:0;top:0;width:1500px;height:460px">'
    body += ticker(1500, 460, 40)
    body += frame(1500, 460, inset=18, tick=14)
    body += meta("THESIS MARKETS", x=40, y=38) + meta("xleverage.xyz", right=40, y=38)
    if motto:
        body += f'<div class="a h" style="left:40px;top:96px;font-size:58px">{motto}</div>'
        if sub: body += f'<div class="a lead" style="left:42px;top:170px;font-size:20px;width:560px;color:#C9D4CE">{sub}</div>'
    body += f'<div class="a" style="right:40px;bottom:{40 + 38}px">{lk(MINT, WHITE, 30)}</div>'
    return page(1500, 500, body)

def banner_brackets(name, fy=0.5, zoom=1.0, light=False):
    """The logo's brackets become a frame holding the art. Placed clear of the profile photo."""
    L = art_L(name)
    bg, word = (MINT, INK) if light else (INK, WHITE)
    x0, x1 = 250, 1110
    img = uri(art_img(L, x1 - x0, 420, bg=bg, region=fit(L, x1 - x0, 420, fy=fy, zoom=zoom)))
    lb, rb, arm = brackets_svg(420, INK if light else MINT, t=26)
    body = f'<img class="img" src="{img}" style="left:{x0}px;top:40px;width:{x1 - x0}px;height:420px">'
    body += f'<div class="a" style="left:{x0 - arm - 18:.0f}px;top:40px">{lb}</div><div class="a" style="left:{x1 + 18}px;top:40px">{rb}</div>'
    body += f'<div class="a" style="right:40px;bottom:40px">{lk(INK if light else MINT, word, 26)}</div>'
    body += meta("THESIS MARKETS", right=40, y=40, col=INK if light else MINT)
    return page(1500, 500, body, bg=bg, fg=word)

def banner_art(name, fy=0.5, zoom=1.0):
    L = art_L(name)
    img = uri(art_img(L, 1500, 500, boxes=[(0.76, 0.7, 1.0, 1.0)], region=fit(L, 1500, 500, fy=fy, zoom=zoom)))
    return page(1500, 500, f'<img class="img" src="{img}" style="left:0;top:0;width:1500px;height:500px"><div class="a" style="right:40px;bottom:40px">{lk(MINT, WHITE, 28)}</div>')

def templates():
    T = {}
    # Genesis posters
    for name, num, title, line in SERIES:
        T[f"xl-genesis-{num}-poster-1080x1350"] = (1080, 1350, poster(num, name, title, line))
    T["xl-genesis-02-poster-light-1080x1350"] = (1080, 1350, poster("02", "perpetual", "Perpetual", "A market that never expires.", light=True))
    T["xl-genesis-08-poster-light-1080x1350"] = (1080, 1350, poster("08", "liquidity", "Liquidity", "Capital flows around what holds value.", light=True))

    # X banners
    T["xl-x-banner-perpetual-1500x500"] = (1500, 500, banner_terminal("perpetual", fy=0.5, zoom=1.15))
    T["xl-x-banner-clouds-motto-1500x500"] = (1500, 500, banner_terminal("clouds_lever", motto=MOTTO, sub=SUB, fy=0.42))
    T["xl-x-banner-globe-motto-1500x500"] = (1500, 500, banner_terminal("globe", motto="Every belief has a market.", fy=0.5, zoom=1.0))
    T["xl-x-banner-tunnel-brackets-1500x500"] = (1500, 500, banner_brackets("ticker_tunnel", fy=0.5))
    T["xl-x-banner-liquidity-brackets-light-1500x500"] = (1500, 500, banner_brackets("liquidity", fy=0.5, zoom=1.15, light=True))
    T["xl-x-banner-block-1500x500"] = (1500, 500, banner_art("the_block", fy=0.5, zoom=1.0))
    T["xl-x-banner-ridgeline-1500x500"] = (1500, 500, banner_art("ridgeline", fy=0.42))

    # Avatars: circle-safe
    for nm, (mf, bg) in {"xl-avatar": (INK, MINT), "xl-avatar-ink": (MINT, INK)}.items():
        box = 238
        html = page(400, 400, f'<div class="a" style="left:0;top:0;width:400px;height:400px;background:{bg}"></div><div class="a" style="left:{(400-box)//2}px;top:{(400-box)//2}px;width:{box}px;height:{box}px">{mark_svg(mf)}</div>', bg=bg)
        T[f"{nm}-400"] = (400, 400, html); T[f"{nm}-1000"] = (400, 400, html, 2.5)

    # Square posts 1080 x 1080
    Lp = art_L("ticker_tunnel")
    lb, rb, arm = brackets_svg(760, MINT, t=30, arm=74)
    T["xl-post-new-thesis-1080x1080"] = (1080, 1080, page(1080, 1080, f"""
<img class="img" src="{uri(art_img(art_L('globe'), 800, 760, region=fit(art_L('globe'), 800, 760, zoom=1.35)))}" style="left:140px;top:150px;width:800px;height:760px">
<div class="a" style="left:{140 - arm - 18:.0f}px;top:150px">{lb}</div><div class="a" style="left:{940 + 18}px;top:150px">{rb}</div>
{meta("NEW THESIS", x=56, y=64)}{meta("THESIS 004", right=56, y=64)}
<div class="a h" style="left:54px;top:950px;font-size:56px">[Thesis name]</div>
<div class="a" style="right:56px;bottom:62px">{lk(MINT, WHITE, 28)}</div>"""))
    T["xl-post-motto-1080x1080"] = (1080, 1080, page(1080, 1080, f"""
<img class="img" src="{uri(art_img(art_L('perpetual'), 1080, 1080, boxes=[(0, 0, 1, 0.3)], region=fit(art_L('perpetual'), 1080, 1080, zoom=1.0)))}" style="left:0;top:0;width:1080px;height:1080px">
{frame(1080, 1080)}{meta("GENESIS 02", x=48, y=48)}{meta("xleverage.xyz", right=48, y=48)}
<div class="a h" style="left:52px;top:110px;font-size:92px;width:980px">Conviction, leveraged.</div>
<div class="a" style="right:52px;bottom:56px">{lk(MINT, WHITE, 30)}</div>"""))
    T["xl-post-light-1080x1080"] = (1080, 1080, page(1080, 1080, f"""
<img class="img" src="{uri(art_img(art_L('ridgeline'), 1080, 1080, bg=MINT, boxes=[(0, 0, 1, 0.3)], region=fit(art_L('ridgeline'), 1080, 1080, fy=0.55)))}" style="left:0;top:0;width:1080px;height:1080px">
{frame(1080, 1080, col=INK)}{meta("GENESIS 05", x=48, y=48, col=INK)}{meta("xleverage.xyz", right=48, y=48, col=INK)}
<div class="a h" style="left:52px;top:110px;font-size:92px;width:980px;color:{INK}">Long ideas. Short noise.</div>
<div class="a" style="right:52px;bottom:56px">{lk(INK, INK, 30)}</div>""", bg=MINT, fg=INK))

    # Deck
    Lv = art_L("clouds_lever")
    T["xl-deck-cover-1920x1080"] = (1920, 1080, page(1920, 1080, f"""
<img class="img" src="{uri(art_img(Lv, 1920, 1040, boxes=[(0, 0, 0.5, 0.36)], region=fit(Lv, 1920, 1040, fy=0.5)))}" style="left:0;top:0;width:1920px;height:1040px">
{ticker(1920, 1040, 40, offset=3)}{frame(1920, 1040, inset=28, tick=18)}
<div class="a" style="left:72px;top:72px">{lk(MINT, WHITE, 40)}</div>{meta("[Presentation title] / [Month Year]", right=72, y=80, size=15)}
<div class="a h" style="left:72px;top:176px;font-size:108px;width:1300px">{MOTTO}</div>
<div class="a lead" style="left:74px;top:310px;font-size:26px;width:820px;color:#C9D4CE">{SUB}</div>"""))
    T["xl-deck-section-1920x1080"] = (1920, 1080, page(1920, 1080, f"""
<img class="img" src="{uri(art_img(art_L('liquidity'), 1920, 1080, bg=MINT, boxes=[(0, 0.62, 0.42, 1)]))}" style="left:0;top:0;width:1920px;height:1080px">
{frame(1920, 1080, inset=28, tick=18, col=INK)}{meta("SECTION 02", x=72, y=72, col=INK, size=15)}
<div class="a h" style="left:72px;top:780px;font-size:104px;color:{INK}">[Section title]</div>
<div class="a" style="right:72px;bottom:72px">{lk(INK, INK, 32)}</div>""", bg=MINT, fg=INK))
    Lb = art_L("the_block")
    T["xl-deck-content-1920x1080"] = (1920, 1080, page(1920, 1080, f"""
<img class="img" src="{uri(art_img(Lb, 860, 1080, region=fit(Lb, 860, 1080, fx=0.53)))}" style="left:1060px;top:0;width:860px;height:1080px">
{frame(1920, 1080, inset=28, tick=18)}{meta("03 / HOW IT WORKS", x=72, y=72, size=15)}
<div class="a h" style="left:72px;top:170px;font-size:72px;width:900px">A thesis becomes one index you can trade.</div>
""" + "".join(f"""<div class="a" style="left:72px;top:{430 + i * 150}px;width:900px;display:flex;gap:28px">
<div class="mono" style="font-size:16px;color:{MINT};width:40px;padding-top:6px">0{i+1}</div>
<div><div style="font-size:28px;font-weight:560;font-stretch:112%;letter-spacing:-.02em">{t}</div><div class="m" style="font-size:19px;margin-top:8px;line-height:1.45">{d}</div></div></div>"""
        for i, (t, d) in enumerate([("Pick a thesis", "A belief about the world, written down in plain words."),
                                    ("We build the index", "Constituents and weights set by published thesis rules."),
                                    ("Go long or short", "One position on the whole idea, with the leverage you choose.")])) + f"""
<div class="a" style="left:72px;bottom:72px">{lk(MINT, WHITE, 28)}</div>"""))

    # Link preview and web hero
    Lpp = art_L("perpetual")
    T["xl-link-preview-1200x630"] = (1200, 630, page(1200, 630, f"""
<img class="img" src="{uri(art_img(Lpp, 1200, 630, boxes=[(0, 0, 0.48, 0.5)], region=fit(Lpp, 1200, 630, fx=0.62, zoom=1.1)))}" style="left:0;top:0;width:1200px;height:630px">
{frame(1200, 630, inset=20, tick=14)}
<div class="a" style="left:52px;top:52px">{lk(MINT, WHITE, 30)}</div>
<div class="a h" style="left:52px;top:124px;font-size:60px;width:620px">{MOTTO}</div>
{meta("xleverage.xyz", x=54, bottom=50, size=15)}"""))
    T["xl-web-hero-1440x900"] = (1440, 900, page(1440, 900, f"""
<img class="img" src="{uri(art_img(Lpp, 1440, 900, boxes=[(0, 0.08, 0.52, 0.6)], region=fit(Lpp, 1440, 900, fx=0.62, zoom=1.05)))}" style="left:0;top:0;width:1440px;height:900px">
<div class="a" style="left:56px;top:36px">{lk(MINT, WHITE, 28)}</div>
<div class="a" style="right:56px;top:30px;display:flex;gap:36px;align-items:center;font-size:16px"><span>Theses</span><span>Genesis</span><span>Docs</span>
<span style="background:{MINT};color:{INK};font-weight:600;padding:11px 20px;border-radius:12px">Trade</span></div>
{meta("THESIS MARKETS / PERPETUAL", x=58, y=160, size=14)}
<div class="a h" style="left:56px;top:196px;font-size:92px;width:760px;line-height:1">{MOTTO}</div>
<div class="a lead" style="left:58px;top:318px;font-size:21px;width:560px;color:#C9D4CE">Pick a thesis about the world. We turn it into one index, fully explained, that you can go long or short.</div>
<div class="a" style="left:58px;top:420px;display:flex;gap:14px;font-size:17px;font-weight:600">
<span style="background:{MINT};color:{INK};padding:15px 26px;border-radius:12px">Explore theses</span>
<span style="border:1px solid #33403A;padding:14px 25px;border-radius:12px;background:{INK}">How it works</span></div>
{ticker(1440, 860, 40, offset=5)}"""))

    # Stories
    for nm, name in {"tunnel": "ticker_tunnel", "clouds": "clouds_lever"}.items():
        L = art_L(name, portrait=True)
        T[f"xl-story-{nm}-1080x1920"] = (1080, 1920, page(1080, 1920, f"""
<img class="img" src="{uri(art_img(L, 1080, 1920, boxes=[(0, 0, 1, 0.24)]))}" style="left:0;top:0;width:1080px;height:1920px">
{frame(1080, 1920, inset=28, tick=18)}
<div class="a" style="left:72px;top:84px">{lk(MINT, WHITE, 34)}</div>{meta("xleverage.xyz", right=72, y=92, size=15)}
<div class="a h" style="left:72px;top:190px;font-size:96px;width:940px">{MOTTO}</div>
<div class="a lead" style="left:74px;top:316px;font-size:30px;width:860px;color:#C9D4CE">{SUB}</div>"""))

    T["xl-product-thesis-1600x1000"] = (1600, 1000, product())
    return T

def product():
    import patterns as PT
    chart = uri(PT.chart_fill(1000, 380, fg=MINT, bg=INK, seed=12))
    plate = uri(dither_img(D.track, 440, 200, hy=0.40))
    tl = tile_uri("density/xl-density-20-long-on-ink.png")
    cons = [("NKE", "Nike", 40, "+1.8%"), ("ADS", "Adidas", 35, "+0.9%"), ("ONON", "On Holding", 25, "+3.2%")]
    crow = "".join(f"""<div style="display:flex;align-items:center;gap:12px;padding:12px 0;border-top:1px solid {LINE};font-size:14px">
<span class="mono" style="width:56px;color:{MINT}">{t}</span><span style="flex:1">{n}</span>
<span style="width:120px;height:10px;position:relative;background:{LINE};border-radius:2px;overflow:hidden"><span style="position:absolute;left:0;top:0;bottom:0;width:{w*2}%;background:url({tl}) repeat;background-size:128px;image-rendering:pixelated"></span><span style="position:absolute;left:0;top:0;bottom:0;width:{w*2}%;border-right:2px solid {GREEN}"></span></span>
<span class="mono m" style="width:44px;text-align:right">{w}%</span><span class="mono" style="width:60px;text-align:right;color:{GREEN}">{c}</span></div>""" for t, n, w, c in cons)
    return page(1600, 1000, f"""
<div class="a" style="left:0;top:0;right:0;height:64px;border-bottom:1px solid {LINE};display:flex;align-items:center;padding:0 28px;gap:32px;font-size:15px">
<div style="height:24px">{lk(MINT, WHITE, 24)}</div><span>Theses</span><span class="m">Portfolio</span><span class="m">Leaderboard</span>
<span style="margin-left:auto;background:{MINT};color:{INK};font-weight:600;padding:9px 18px;border-radius:10px">Connect</span></div>
<div class="a" style="left:28px;top:88px;display:flex;align-items:center;gap:16px">
<span class="chip" style="color:{MINT}">THESIS 001</span><span style="font-size:26px;font-weight:500;letter-spacing:-.02em">Running shoes</span>
<span class="fig" style="font-size:30px;margin-left:10px">142.38</span><span class="mono" style="color:{GREEN};font-size:15px">+12.4% 1Y</span>
<span class="mono m" style="font-size:13px;margin-left:8px">Example data</span></div>
<div class="a" style="left:28px;top:144px;width:1000px;height:380px;border:1px solid {LINE};border-radius:14px;overflow:hidden">
<img class="img" src="{chart}" style="left:0;top:0;width:1000px;height:380px"></div>
<div class="a" style="left:28px;top:544px;width:1000px;height:428px;border:1px solid {LINE};border-radius:14px;padding:22px 24px">
<div style="display:flex;gap:28px"><div style="flex:1">
<div class="mono m" style="font-size:12px">THE THESIS</div>
<div class="lead" style="font-size:15px;margin-top:8px;color:#D5DED9">Running keeps growing for the next decade: more races, more runners, more shoes. This index holds the brands on runners' feet, weighted by revenue from running.</div>
<div class="mono m" style="font-size:12px;margin-top:16px">RULES</div>
<div class="lead m" style="font-size:14px;margin-top:8px">Rebalanced quarterly. Constituents and weights set by thesis market rules, published in full below.</div></div>
<div style="width:440px;height:200px;flex:none;position:relative;border-radius:10px;overflow:hidden"><img class="img" src="{plate}" style="left:0;top:0;width:440px;height:200px"></div></div>
<div class="mono m" style="font-size:12px;margin-top:18px;margin-bottom:2px">CONSTITUENTS</div>{crow}</div>
<div class="a" style="left:1052px;top:144px;width:520px;height:828px;border:1px solid {LINE};border-radius:14px;padding:22px">
<div style="display:flex;background:{SURFACE};border-radius:12px;padding:4px;font-size:15px;font-weight:600">
<span style="flex:1;text-align:center;background:{MINT};color:{INK};border-radius:9px;padding:11px 0">Long</span><span class="m" style="flex:1;text-align:center;padding:11px 0">Short</span></div>
<div class="mono m" style="font-size:12px;margin-top:28px">AMOUNT</div>
<div style="border:1px solid {LINE};border-radius:10px;padding:14px;margin-top:8px;font-size:20px;display:flex;justify-content:space-between"><span class="fig">500.00</span><span class="mono m">USDC</span></div>
<div class="mono m" style="font-size:12px;margin-top:22px">LEVERAGE</div>
<div style="display:flex;gap:8px;margin-top:8px">""" + "".join(f'<span class="mono" style="flex:1;text-align:center;padding:11px 0;border-radius:10px;border:1px solid {MINT if v=="3x" else LINE};color:{MINT if v=="3x" else WHITE}">{v}</span>' for v in ("1x", "2x", "3x", "5x")) + f"""</div>
<div class="mono m" style="font-size:13px;line-height:2.1;margin-top:28px">Exposure&nbsp;&nbsp;<span style="color:#fff">1,500.00 USDC</span><br>Entry&nbsp;&nbsp;<span style="color:#fff">142.38</span><br>Liquidation&nbsp;&nbsp;<span style="color:#fff">97.10</span><br>Fee&nbsp;&nbsp;<span style="color:#fff">0.05%</span></div>
<div style="position:absolute;left:22px;right:22px;bottom:22px;background:{MINT};color:{INK};text-align:center;font-weight:600;font-size:17px;padding:17px 0;border-radius:12px">Go long on running shoes</div></div>""")

def render(T):
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, spec in T.items():
            Wd, Hd, html = spec[:3]; sc = spec[3] if len(spec) > 3 else None
            for scale, suf in ([(sc, "")] if sc else [(1, ""), (2, "@2x")]):
                pg = b.new_page(viewport={"width": Wd, "height": Hd}, device_scale_factor=scale)
                pg.set_content(html); pg.wait_for_timeout(200)
                out = ROOT / "assets/Templates" / f"{name}{suf}.png"; out.parent.mkdir(parents=True, exist_ok=True)
                pg.screenshot(path=str(out)); pg.close()
            print("template", name)
        for f in sorted((ROOT / "assets/Logos").glob("*.svg")):
            svg = f.read_text(); vw, vh = map(float, re.search(r'viewBox="[-\d.]+ [-\d.]+ ([\d.]+) ([\d.]+)"', svg).groups())
            Wd = 2000 if vw / vh > 1.5 else 1024; Hd = round(Wd * vh / vw)
            pg = b.new_page(viewport={"width": Wd, "height": Hd})
            pg.set_content('<body style="margin:0;background:transparent">' + svg.replace("<svg ", f'<svg width="{Wd}" height="{Hd}" ', 1) + "</body>")
            pg.screenshot(path=str(f.with_suffix(".png")), omit_background=True); pg.close()
        fav = (ROOT / "assets/Favicons/favicon.svg").read_text()
        for s, n in [(16, "favicon-16x16.png"), (32, "favicon-32x32.png"), (48, "favicon-48x48.png"), (180, "apple-touch-icon.png"), (192, "icon-192.png"), (512, "icon-512.png")]:
            pg = b.new_page(viewport={"width": s, "height": s})
            pg.set_content('<body style="margin:0;background:transparent">' + fav.replace("<svg ", f'<svg width="{s}" height="{s}" ', 1) + "</body>")
            pg.screenshot(path=str(ROOT / "assets/Favicons" / n), omit_background=True); pg.close()
        mk = mark_svg(INK, MINT, pad=46)
        pg = b.new_page(viewport={"width": 512, "height": 512})
        pg.set_content('<body style="margin:0">' + mk.replace("<svg ", '<svg width="512" height="512" ', 1) + "</body>")
        pg.screenshot(path=str(ROOT / "assets/Favicons/icon-maskable-512.png")); pg.close()
        b.close()
    ims = [Image.open(ROOT / "assets/Favicons" / f) for f in ("favicon-16x16.png", "favicon-32x32.png", "favicon-48x48.png")]
    ims[2].save(ROOT / "assets/Favicons/favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    write("assets/Favicons/site.webmanifest", json.dumps({"name": "xLeverage", "short_name": "xLeverage", "theme_color": INK, "background_color": INK, "display": "standalone",
        "icons": [{"src": "/icon-192.png", "sizes": "192x192", "type": "image/png"}, {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png"},
                  {"src": "/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}]}, indent=2))

def tokens():
    t = {"color": {"ink": [INK, "Ground of the product and most visuals"], "mint": [MINT, "The brand: logo, dither ink, primary actions, mint grounds"],
                   "green": [GREEN, "Secondary: positive change, long, charts, a second dither ink"], "white": [WHITE, "Text on ink"],
                   "paper": [PAPER, "Light ground for documents and the light mode"], "surface": [SURFACE, "Raised panels on ink"],
                   "line": [LINE, "Borders and dividers on ink"], "muted": [MUTED, "Secondary text on ink"],
                   "short": [SHORT, "Negative change and short, market data only"]},
         "font": {"sans": "Archivo (headlines at width 112, text at width 100)", "mono": "Geist Mono"},
         "type": {"display": "104/1.0/-3%", "h1": "60/1.05/-3%", "h2": "42/1.1/-2.5%", "h3": "28/1.2/-2%", "lead": "22/1.4/-1%", "body": "16/1.5/0", "label": "12/1.4/0 mono uppercase"},
         "radius": {"s": "6px", "m": "10px", "l": "14px", "tile": "30% of the tile"},
         "dither": {"method": "Blue-noise threshold, 64 x 64 mask", "dot": f"{CELL} px at 1x", "colors": "Two per image"}}
    write("tokens.json", json.dumps(t, indent=2))
    css = [":root {"] + [f"  --{k}: {v[0]}; /* {v[1]} */" for k, v in t["color"].items()] + [
        "  --font-sans: \"Archivo\", \"Helvetica Neue\", Arial, sans-serif;", "  --font-mono: \"Geist Mono\", ui-monospace, monospace;",
        "  --radius-s: 6px; --radius-m: 10px; --radius-l: 14px;"]
    for k, v in t["type"].items():
        sz, lh, tr = v.split()[0].split("/")
        wt = 560 if k in ("display", "h1", "h2", "h3") else 400
        fam = "var(--font-mono)" if k == "label" else "var(--font-sans)"
        css.append(f"  --text-{k}: {wt} {sz}px/{lh} {fam}; --tracking-{k}: {float(tr.strip('%'))/100:g}em;")
    css += ["}", "h1, h2, h3, .display { font-stretch: 112%; font-weight: 560; }", ".label { font: var(--text-label); text-transform: uppercase; color: var(--muted); }", ".figures { font-variant-numeric: tabular-nums; letter-spacing: -0.04em; }"]
    write("tokens.css", "\n".join(css) + "\n")

if __name__ == "__main__":
    build_logos(); tokens(); build_plates(); build_series()
    import patterns; patterns.build(ROOT)
    render(templates())

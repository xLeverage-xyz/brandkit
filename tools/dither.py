"""Noether dither engine v4.
- Blue-noise threshold dithering (void-and-cluster mask): even, organic dots, no worms, no banding.
- 1 px dots at native resolution; @2x renders get twice the dots, not bigger dots.
- Scenes are lit procedurally (normals, shadows, fresnel) so the dither has real tonal depth."""
import numpy as np, pathlib
from PIL import Image
from scipy import ndimage

CACHE = pathlib.Path(__file__).with_name("bluenoise64.npy")

def blue_noise(n=64, sigma=1.5, seed=1):
    if CACHE.exists(): return np.load(CACHE)
    rng = np.random.default_rng(seed)
    # gaussian kernel on a torus
    ax = np.arange(n); ax = np.minimum(ax, n - ax)
    k = np.exp(-(ax[:, None] ** 2 + ax[None, :] ** 2) / (2 * sigma ** 2))
    def energy(b): return np.real(np.fft.ifft2(np.fft.fft2(b) * np.fft.fft2(k)))
    # initial binary pattern: 10% random, then relax
    b = (rng.random((n, n)) < 0.1).astype(float)
    while True:
        e = energy(b); i1 = np.unravel_index(np.argmax(np.where(b == 1, e, -1e9)), b.shape); b[i1] = 0
        e = energy(b); i0 = np.unravel_index(np.argmin(np.where(b == 0, e, 1e9)), b.shape)
        if i0 == i1: b[i1] = 1; break
        b[i0] = 1
    rank = np.zeros((n, n)); ones = int(b.sum())
    kf = np.fft.fft2(k)
    bb = b.copy()
    for r in range(ones - 1, -1, -1):  # phase 1: remove tightest clusters
        e = np.real(np.fft.ifft2(np.fft.fft2(bb) * kf)); i = np.unravel_index(np.argmax(np.where(bb == 1, e, -1e9)), bb.shape)
        bb[i] = 0; rank[i] = r
    bb = b.copy()
    E = np.real(np.fft.ifft2(np.fft.fft2(bb) * kf))
    for r in range(ones, n * n):  # phase 2/3: fill largest voids
        i = np.unravel_index(np.argmin(np.where(bb == 0, E, 1e9)), bb.shape)
        bb[i] = 1; rank[i] = r
        E += np.roll(np.roll(k, i[0], 0), i[1], 1)
    mask = (rank + 0.5) / (n * n)
    np.save(CACHE, mask); return mask

def dither(L):
    m = blue_noise(); h, w = L.shape
    t = np.tile(m, (h // 64 + 1, w // 64 + 1))[:h, :w]
    return (L > t).astype(np.uint8)

def colorize(bits, fg, bg):
    hx = lambda c: np.array([int(c[i:i+2], 16) for i in (1, 3, 5)], np.uint8)
    return Image.fromarray(np.where(bits[..., None] == 1, hx(fg), hx(bg)).astype(np.uint8))

# ------------------------------------------------------------- noise
def fbm(h, w, seed=0, octaves=6, base=3, stretch=(1, 1), lac=2.0, gain=0.5):
    rng = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); amp, tot = 1.0, 0.0
    for o in range(octaves):
        f = base * lac ** o
        gh = max(2, int(f / stretch[0])) + 1; gw = max(2, int(f * w / h / stretch[1])) + 1
        g = rng.random((gh, gw)).astype(np.float32)
        out += amp * np.asarray(Image.fromarray(g, "F").resize((w, h), Image.BICUBIC)); tot += amp; amp *= gain
    out /= tot; return (out - out.min()) / (np.ptp(out) + 1e-9)

def warp(h, w, seed, base=2.5, amt=0.35, octaves=6, stretch=(1, 1)):
    """Domain-warped fbm: the source of soft, natural cloud and silk forms."""
    qx = fbm(h, w, seed + 10, 4, base, stretch); qy = fbm(h, w, seed + 20, 4, base, stretch)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    f = fbm(h, w, seed, octaves, base, stretch)
    return ndimage.map_coordinates(f, [np.clip(y + (qy - .5) * amt * h, 0, h - 1), np.clip(x + (qx - .5) * amt * w, 0, w - 1)], order=1)

def tone(L, black=0.0, white=1.0, gamma=1.0):
    return np.clip((L - black) / (white - black), 0, 1) ** gamma

def grid(h, w):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); return y / h, x / w

# ------------------------------------------------------------- scenes
def seascape(h, w, seed=3, sun_x=0.68, hy=0.58, sun_r=0.085):
    """Sun on the horizon over open water: warped, sunlit clouds and a fresnel sea with fine glints."""
    y, x = grid(h, w); asp = w / h
    dx = (x - sun_x) * asp; up = np.clip(hy - y, 0, 1)
    dsun = np.sqrt(dx ** 2 + (y - hy) ** 2)
    # sky: luminous low band, dark zenith
    sky = 0.05 + 0.62 * np.exp(-up / 0.16) + 0.5 * np.exp(-dsun / 0.06) + 0.2 * np.exp(-dsun / 0.22)
    # clouds: horizontally stretched warped noise, lit from below by the sun, darker cores
    c = 0.6 * fbm(h, w, seed, 7, base=4, stretch=(1, 3.5)) + 0.4 * warp(h, w, seed + 1, base=3, amt=0.15)
    dens = tone(c, 0.46, 0.70) * np.clip((up - 0.02) / 0.12, 0, 1) * np.clip(1 - up / 0.50, 0, 1)
    rim = np.exp(-dsun / 0.45)
    edge = np.clip(1 - dens, 0, 1) ** 2
    cloud_l = 0.26 + 0.85 * rim * (0.45 + 0.55 * edge)
    sky = sky * (1 - dens) + cloud_l * dens
    L = np.where(y < hy, sky, 0)
    L = np.where((y < hy) & (dsun < sun_r), 1.0, L)
    # sea
    dep = np.clip(y - hy, 1e-4, 1); z = 1 / (dep + 0.006)
    n1 = fbm(h, w, seed + 5, 6, base=6, stretch=(1, 14))
    n2 = fbm(h, w, seed + 6, 5, base=24, stretch=(1, 9))
    wave = np.sin(z * 2.6 + n1 * 7 + x * 2) * 0.6 + (n2 - .5) * 1.6
    fres = 0.04 + 0.5 * np.exp(-dep / 0.05)
    col = np.exp(-(dx / (0.03 + 0.9 * dep)) ** 2)
    glints = 1.5 * col * tone(wave, 0.05, 1.0, 1.3) * (1.05 - dep)
    sea = fres * (0.55 + 0.45 * np.sin(z * 2.6 + n1 * 7)) * 0.55 + glints
    L = np.where(y >= hy, np.clip(sea, 0, 1), L)
    return tone(np.clip(L, 0, 1), 0.03, 0.92, 1.0)

def ridge_heights(w, seed, n):
    rng = np.random.default_rng(seed)
    return [np.cumsum(rng.normal(0, 1, w + 400)) for _ in range(n)]

def mountains(h, w, seed=8, hy=0.40):
    """Heightfield range lit from the upper right with cast shadows. Ridges come from random-walk price series."""
    y, x = grid(h, w)
    H = warp(h, w, seed, base=1.6, amt=0.2, octaves=8)
    H = H ** 1.6
    ridged = 1 - np.abs(fbm(h, w, seed + 3, 7, base=3) * 2 - 1)
    H = 0.75 * H + 0.25 * ridged * H
    # project: screen y = horizon + depth-scaled height
    out = np.zeros((h, w), np.float32); ybuf = np.full(w, h, np.int32)
    Hs = H * 0.9
    gy, gx = np.gradient(Hs * 40)
    light = np.clip(0.55 + (-gx * 0.7 + gy * 0.5), 0, 1)
    # cast shadows along x (light from the right)
    sh = np.zeros_like(Hs); run = np.full(h, -1e9, np.float32)
    for xi in range(w - 1, -1, -1):
        run = np.maximum(run - 0.0028, Hs[:, xi]); sh[:, xi] = (run - Hs[:, xi]) > 0.004
    shade = light * (1 - 0.8 * sh)
    rows = np.linspace(0, 1, h)
    for r in range(h - 1, -1, -1):  # near to far, occluded by what is already drawn
        t = rows[r]; d = 0.05 + t ** 1.25
        base = hy + (1 - hy) * t ** 1.25
        ys = (base * h - Hs[r] * h * 0.55 * (0.25 + 0.75 * t) * (1 - 0.9 * t ** 2.2)).astype(np.int32)
        haze = 0.35 + 0.65 * t
        val = shade[r] * haze
        for xi in np.nonzero(ys < ybuf)[0]:
            y0 = max(ys[xi], 0); y1 = ybuf[xi]
            if y0 < y1: out[y0:y1, xi] = val[xi]
        ybuf = np.minimum(ybuf, np.maximum(ys, 0))
    skyv = 0.03 + 0.45 * np.exp(-np.clip(hy - y, 0, 1) / 0.12)
    out = np.where(out == 0, skyv * (y < 0.9), out)
    out *= np.clip((0.97 - y) / 0.30, 0, 1) ** 1.4
    return tone(np.clip(out, 0, 1), 0.04, 0.85, 1.3)

def planet(h, w, cx=0.5, cy=0.5, r=0.36, seed=11, shadow_ink=False):
    """Sphere with banded, warped surface and a soft terminator on the 45 degree axis."""
    y, x = grid(h, w); asp = w / h
    X = (x - cx) * asp / r; Y = (y - cy) / r; R2 = X ** 2 + Y ** 2; inside = R2 <= 1
    Z = np.sqrt(np.clip(1 - R2, 0, 1))
    l = np.array([0.6, -0.6, 0.53]); l /= np.linalg.norm(l)
    lam = np.clip(X * l[0] + Y * l[1] + Z * l[2], 0, 1)
    lat = np.arcsin(np.clip(Y, -1, 1))
    bands = warp(h, w, seed, base=1.5, amt=0.12, stretch=(1, 5))
    surf = 0.75 + 0.25 * np.sin(lat * 9 + bands * 6)
    body = np.clip(0.0 + 1.05 * (lam ** 1.35) * surf, 0, 1)
    limb = np.clip((1 - Z) * 1.2, 0, 1) * 0.35 * lam
    body = np.clip(body * (1 - limb) + limb * 0.2, 0, 1)
    if shadow_ink:
        return np.where(inside, 1 - body, 0.0)
    atm = np.exp(-np.clip(np.sqrt(R2) - 1, 0, 9) / 0.025) * (~inside) * np.clip(X * l[0] + Y * l[1] + 0.3, 0, 1) * 0.7
    stars = (np.random.default_rng(seed).random((h, w)) > 0.9993) * 0.9
    return np.where(inside, body, np.maximum(atm, stars))

def silk(h, w, seed=4):
    """Draped fabric folds running on the 45 degree axis: soft, deep tonal range."""
    y, x = grid(h, w); asp = w / h
    u = (x * asp + y) / 1.4142; v = (x * asp - y) / 1.4142
    n = warp(h, w, seed, base=1.2, amt=0.18, octaves=3)
    hgt = np.sin(u * 7 + n * 3.2) * 0.7 + np.sin(u * 17 + n * 4 + v * 1.5) * 0.12
    gy, gx = np.gradient(hgt * 30)
    nz = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1)
    lam = np.clip((-gx * 0.55 - gy * 0.55) * nz + nz * 0.6, 0, 1)
    spec = np.clip(lam, 0, 1) ** 18
    return np.clip(0.9 * lam ** 2.6 + 0.7 * spec, 0, 1)

def hush(L, boxes, soft=0.18, keep=0.0, protect=True):
    h, w = L.shape; y, x = grid(h, w); m = np.ones_like(L)
    for x0, y0, x1, y1 in boxes:
        dx = np.maximum(np.maximum(x0 - x, x - x1), 0); dy = np.maximum(np.maximum(y0 - y, y - y1), 0)
        m = np.minimum(m, keep + (1 - keep) * np.clip(np.sqrt(dx ** 2 + dy ** 2) / soft, 0, 1) ** 1.5)
    return np.where((L >= 0.999) & protect, L, L * m)

def render(fn, W, H, fg, bg, scale=1, boxes=(), work=None, cell=1, **kw):
    """Scene computed at W x H (or `work` size), upscaled smoothly to W*scale, then dithered at 1 px."""
    ww, wh = work or (W, H)
    L = fn(wh, ww, **kw)
    if boxes: L = hush(L, boxes)
    tw, th = W * scale // cell, H * scale // cell
    if (ww, wh) != (tw, th):
        L = np.asarray(Image.fromarray(L.astype(np.float32), "F").resize((tw, th), Image.BICUBIC))
    img = colorize(dither(np.clip(L, 0, 1)), fg, bg)
    return img if cell == 1 else img.resize((tw * cell, th * cell), Image.NEAREST)

# ------------------------------------------------------------- v4.2 scenes
def clouds(h, w, seed=21, sun=(0.82, 0.12)):
    """Cloudscape lit from the upper right: density shading by marching toward the light."""
    y, x = grid(h, w); asp = w / h
    d = warp(h, w, seed, base=2.2, amt=0.3, octaves=7)
    d = tone(d, 0.42, 0.85) * np.clip(0.35 + y * 1.1, 0, 1)
    lx, ly = sun[0] - x, sun[1] - y; nrm = np.sqrt((lx * asp) ** 2 + ly ** 2) + 1e-6
    sh = np.zeros_like(d)
    for k in (1, 2, 4, 7):
        dy = (ly / nrm * k * 0.012 * h).astype(np.float32); dx = (lx / nrm * k * 0.012 * h).astype(np.float32)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        sh += ndimage.map_coordinates(d, [np.clip(yy + dy, 0, h - 1), np.clip(xx + dx, 0, w - 1)], order=1)
    light = np.exp(-sh * 0.9)
    dist = np.sqrt(((x - sun[0]) * asp) ** 2 + (y - sun[1]) ** 2)
    sky = 0.0 + 0.18 * np.exp(-dist / 0.3) + 0.9 * np.exp(-dist / 0.04)
    cloud = 0.02 + 1.1 * light ** 1.4 * (0.45 + 0.55 * np.exp(-dist / 0.55))
    a = np.clip(d * 2.2, 0, 1)
    return tone(sky * (1 - a) + cloud * a, 0.03, 0.62, 1.05)

def swell(h, w, seed=31, hy=0.18, sun_x=0.62):
    """Ocean swell close-up in perspective, glitter path toward a low sun."""
    y, x = grid(h, w); asp = w / h
    sea = y > hy; dep = np.clip(y - hy, 1e-3, 1)
    Z = 0.6 / dep; X = (x - 0.5) * asp * Z
    hgt = np.zeros_like(y)
    rng = np.random.default_rng(seed)
    for i in range(9):
        a = rng.uniform(-0.6, 0.6); f = rng.uniform(1.2, 4.5) * (1.35 ** i) * 0.25; ph = rng.uniform(0, 6.28)
        hgt += np.sin((X * np.sin(a) + Z * np.cos(a)) * f + ph) / (1 + i * 0.9)
    hgt += (fbm(h, w, seed, 5, base=10, stretch=(1, 4)) - .5) * 1.2
    gy, gx = np.gradient(hgt)
    gx *= 18 * dep; gy *= 18 * dep
    nx, ny = -gx, -gy; nz = np.ones_like(hgt); nn = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
    nx, ny, nz = nx / nn, ny / nn, nz / nn
    col = np.exp(-(((x - sun_x) * asp) / (0.06 + 0.7 * dep)) ** 2)
    spec = np.clip(-ny * 0.9 + nz * 0.25, 0, 1) ** 6 * col * 2.2
    body = 0.04 + 0.22 * np.clip(nz - 0.6, 0, 1) * 2 * np.exp(-dep * 1.5)
    L = np.where(sea, body + spec, 0)
    up = np.clip(hy - y, 0, 1); dsun = np.sqrt(((x - sun_x) * asp) ** 2 + (y - hy + 0.02) ** 2)
    L = np.where(sea, L, 0.08 + 0.7 * np.exp(-up / 0.07) * (0.4 + 0.6 * np.exp(-dsun / 0.3)) + 0.6 * np.exp(-dsun / 0.05))
    return tone(np.clip(L, 0, 1), 0.03, 0.95, 1.1)

def eclipse(h, w, seed=41, cx=0.5, cy=0.5, r=0.2):
    """Total eclipse: black disc, corona streamers, a single bead of light on the 45 degree axis."""
    y, x = grid(h, w); asp = w / h
    X = (x - cx) * asp; Y = y - cy; R = np.sqrt(X ** 2 + Y ** 2); th = np.arctan2(Y, X)
    rng = np.random.default_rng(seed)
    streak = np.zeros_like(R)
    for k in range(1, 7):
        streak += np.cos(th * (3 * k) + rng.uniform(0, 6.28) + np.log(R + 1e-3) * rng.uniform(-0.6, 0.6)) / k
    streak = (streak - streak.min()) / np.ptp(streak)
    fine = fbm(h, w, seed, 5, base=12)
    corona = np.exp(-(R - r).clip(0) / (0.06 + 0.16 * streak ** 2)) * (0.65 + 0.35 * fine)
    L = np.where(R < r, 0.0, corona)
    bx, by = cx + r * 0.7071 / asp, cy - r * 0.7071
    bead = np.exp(-(((x - bx) * asp) ** 2 + (y - by) ** 2) / (2 * 0.012 ** 2))
    L = np.clip(L + bead * 1.4 * (R >= r * 0.98), 0, 1)
    stars = (np.random.default_rng(seed + 1).random((h, w)) > 0.9994) * 0.8
    return tone(np.maximum(L, stars * (R > r * 2.6)), 0.04, 0.9, 1.2)

def track(h, w, seed=51, hy=0.40, bend=0.9, lights=((0.18, 0.16), (0.55, 0.10), (0.86, 0.19))):
    """Running track at night: lanes converging into a bend, stadium lights, mist."""
    y, x = grid(h, w); asp = w / h
    g = y > hy; dep = np.clip(y - hy, 1e-3, 1)
    z = 0.35 / dep                                  # distance into the scene
    xw = (x - 0.42) * asp * z - bend * 0.035 * z ** 2  # world x, the track bends right
    lane = 0.62
    d = np.abs(((xw / lane) + 0.5) % 1 - 0.5) * lane   # distance to nearest lane line
    px = z / h * asp * 1.2                          # one pixel in world units
    lw = 0.022
    line = np.clip((lw + px - d) / (px + 1e-6), 0, 1) * (np.abs(xw) < lane * 4.02)
    tex = fbm(h, w, seed, 6, base=14, stretch=(1, 3))
    glow_g = 0.35 + sum(np.exp(-(((x - lx) * asp) ** 2 + (y - hy) ** 2 * 4) / 0.08) for lx, _ in lights)
    grain = fbm(h, w, seed + 9, 4, base=60)
    surface = (0.10 + 0.16 * tex + 0.10 * grain) * (0.55 + 0.9 * glow_g) * np.clip(1.3 - dep * 0.8, 0.45, 1)
    pools = sum(np.exp(-(((xw - (lx - 0.42) * 6)) ** 2) / 2.5 - (z - 6) ** 2 / 30) for lx, _ in lights) * 0.18
    surface = (surface + pools) * 0.72
    surface *= (np.abs(xw) < lane * 4.02)
    infield = (0.02 + 0.05 * tex) * (np.abs(xw) >= lane * 4.02) * (0.6 + 0.6 * glow_g)
    haze = np.exp(-dep / 0.05) * 0.35
    L = np.where(g, np.maximum(surface + infield + haze, line * (0.82 - 0.4 * np.exp(-dep / 0.04))), 0)
    # finish line: hatch across the lanes, near the camera
    zf = 1.05; band = np.abs(z - zf) < 0.07
    checker = ((np.floor(xw / 0.155) + np.floor(z / 0.06)) % 2 == 0)
    L = np.where(g & band & (np.abs(xw) < lane * 4.02), np.where(checker, 0.92, 0.04), L)
    # sky: dark, three stadium lights with bloom, mist band at the horizon
    sky = 0.015 + 0.25 * np.exp(-(hy - y).clip(0) / 0.08)
    for lx, ly in lights:
        r = np.sqrt(((x - lx) * asp) ** 2 + (y - ly) ** 2)
        sky += 1.4 * np.exp(-r / 0.012) + 0.35 * np.exp(-r / 0.06) + 0.10 * np.exp(-r / 0.25)
        sky += 0.05 * np.exp(-np.abs((y - ly) / 0.004)) * np.exp(-np.abs((x - lx) * asp) / 0.12)
    L = np.where(g, L, sky)
    return tone(np.clip(L, 0, 1), 0.02, 0.92, 1.1)

# ------------------------------------------------------------- multi-tone
def dither_levels(L, palette):
    """Blue-noise dither across several tones: L in 0..1 maps onto len(palette) colors.
    Between two neighbouring tones the blue-noise mask decides, so gradients stay smooth."""
    n = len(palette) - 1
    m = blue_noise(); h, w = L.shape
    t = np.tile(m, (h // 64 + 1, w // 64 + 1))[:h, :w]
    s = np.clip(L, 0, 1) * n
    base = np.floor(s); frac = s - base
    idx = np.clip(base + (frac > t), 0, n).astype(np.int64)
    hx = lambda c: [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    pal = np.array([hx(c) for c in palette], np.uint8)
    return Image.fromarray(pal[idx])

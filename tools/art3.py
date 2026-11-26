"""xLeverage art, round three: recognisable trading and web3 subjects, rich enough for tri-tone dither."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
FONTS = HERE / "fonts" if (HERE / "fonts/GeistMono.ttf").exists() else HERE.parent / "fonts"

def norm(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)

def tone(L, black=0.0, white=1.0, gamma=1.0):
    return np.clip((L - black) / (white - black), 0, 1) ** gamma

def look(ro, ta):
    ro = np.asarray(ro, float); f = norm(np.asarray(ta, float) - ro)
    r = norm(np.cross(f, [0, 1, 0])); u = np.cross(r, f)
    return ro, f, r, u

def splat(P, val, h, w, cam, fov=1.4):
    """Point-splat renderer with a z-buffer. P: (N,3) points, val: (N,) brightness. Returns image and depth."""
    ro, f, r, u = cam
    q = P - ro; z = q @ f; ok = z > 0.05
    x = (q @ r)[ok] / z[ok]; y = (q @ u)[ok] / z[ok]; z = z[ok]; v = val[ok]
    px = (x * fov * h / 2 + w / 2).astype(np.int64); py = (-y * fov * h / 2 + h / 2).astype(np.int64)
    m = (px >= 0) & (px < w) & (py >= 0) & (py < h)
    px, py, z, v = px[m], py[m], z[m], v[m]
    order = np.argsort(-z)                       # far first; nearer points overwrite
    img = np.zeros(h * w, np.float32); dep = np.full(h * w, np.inf, np.float32)
    idx = py[order] * w + px[order]
    img[idx] = v[order]; dep[idx] = z[order]
    return img.reshape(h, w), dep.reshape(h, w)

def shade(Nn, P, light, cam_pos, albedo, amb=0.08, rim=0.5, spec=0.4):
    l = norm(np.asarray(light, float))
    vdir = norm(cam_pos - P)
    Nn = np.where((np.sum(Nn * vdir, -1) < 0)[:, None], -Nn, Nn)    # two-sided surfaces
    dif = np.clip(Nn @ l, 0, 1)
    hv = norm(l + vdir); sp = np.clip(np.sum(Nn * hv, -1), 0, 1) ** 48
    rm = (1 - np.clip(np.sum(Nn * vdir, -1), 0, 1)) ** 3
    return albedo * (amb + dif) + spec * sp + rim * rm * albedo

def price_walk(n, seed, vol=1.0, drift=0.0):
    rng = np.random.default_rng(seed)
    s = np.cumsum(rng.normal(drift, vol, n)); s = np.convolve(s, np.ones(7) / 7, "same")
    return (s - s.min()) / (np.ptp(s) + 1e-9)

# 1 ------------------------------------------------------------- perpetual: an infinity ribbon of price charts
def perpetual(h, w, seed=4, A=4.2, half=0.62, nu=12000, nv=420):
    t = np.linspace(0, 2 * np.pi, nu, endpoint=False)[:, None]; v = np.linspace(-half, half, nv)[None, :]
    def C(t):
        d = 1 + np.sin(t) ** 2
        return np.stack([A * np.cos(t) / d, A * np.sin(t) * np.cos(t) / d, 0.55 * np.sin(t)], -1)
    def S(t, v):
        c = C(t); T = norm(C(t + 1e-3) - c)
        Z = np.broadcast_to(np.array([0.0, 0.0, 1.0]), T.shape)
        side = norm(np.cross(T, Z)); up = np.cross(side, T)
        phi = t[..., None] * 1.0                       # one full twist around the loop
        wv = np.cos(phi) * up + np.sin(phi) * side
        return c + wv * v[..., None]
    P = S(t, v)
    du = S(t + 1e-4, v) - P; dv = S(t, v + 1e-4) - P
    Nn = norm(np.cross(du, dv))
    pw = price_walk(nu, seed, 1.0, 0.03)
    pv = (pw[:, None] * 1.5 - 0.75) * half
    vv = np.broadcast_to(v, P.shape[:2]); tt = np.broadcast_to(t, P.shape[:2])
    line = np.exp(-((vv - pv) / 0.022) ** 2)
    fill = np.clip(1 - (pv - vv) / (2 * half), 0, 1) * (vv < pv) * 0.45
    lanes = (np.abs(((vv / half) * 3 + 0.5) % 1 - 0.5) < 0.035) * 0.25
    ticks = (np.abs((tt / (2 * np.pi) * 240) % 1 - 0.5) > 0.46) * 0.14
    edge = (np.abs(np.abs(vv) - half) < 0.02) * 0.9
    albedo = 0.18 + 1.1 * line + fill + lanes + ticks + edge
    P = P.reshape(-1, 3); Nn = Nn.reshape(-1, 3); albedo = albedo.reshape(-1)
    a = 0.62; c, s_ = np.cos(a), np.sin(a)
    rot = np.array([[1, 0, 0], [0, c, -s_], [0, s_, c]]); P = P @ rot.T; Nn = Nn @ rot.T
    cam = look([0.0, 0.0, -6.4], [0.0, -0.1, 0.0])
    val = shade(Nn, P, [-0.4, 0.75, -0.55], cam[0], albedo, amb=0.12, rim=0.7, spec=0.6)
    img, dep = splat(P, val, h, w, cam, fov=1.5)
    bg = np.isinf(dep)
    img = np.where(bg, gaussian_filter(np.where(bg, 0, img), 2.0) * 0.0, img)
    yy, xx = np.mgrid[0:h, 0:w] / h
    glow = 0.22 * np.exp(-(((xx - 0.5 * w / h) ** 2) / 0.6 + ((yy - 0.5) ** 2) / 0.12))
    img = np.where(bg, glow, img) + gaussian_filter(np.where(bg, 0, img), h / 90) * 0.35
    return tone(img, 0.02, 1.2, 1.1)

# 2 ------------------------------------------------------------- global markets: a dotted globe and trade arcs
def globe(h, w, seed=7, n=90000, arcs=38):
    rng = np.random.default_rng(seed)
    i = np.arange(n) + 0.5; phi = np.arccos(1 - 2 * i / n); th = np.pi * (1 + 5 ** 0.5) * i
    P = np.stack([np.cos(th) * np.sin(phi), np.cos(phi), np.sin(th) * np.sin(phi)], -1) * 3.0
    # "land": a smooth noise mask gives continents of denser, brighter dots
    k = np.stack([np.sin(P[:, 0] * 1.3 + 1), np.sin(P[:, 1] * 1.7 + 2), np.sin(P[:, 2] * 1.1 + 3)], -1)
    Q = P / 3.0
    land_f = sum(np.sin(Q @ rng.normal(0, fr, 3) + rng.uniform(0, 6.28)) / (1 + o) for o, fr in enumerate([2.2, 3.1, 4.7, 7.3, 11.0]))
    land = land_f > 0.25
    cam_pos = np.array([0.0, 2.2, -8.4]); cam = look(cam_pos, [0.0, -0.4, 0.0])
    Nn = norm(P); l = norm(np.array([-0.6, 0.6, -0.5]))
    lit = np.clip(Nn @ l, 0, 1)
    vis = (Nn @ norm(cam_pos - P).T if False else np.sum(Nn * norm(cam_pos - P), -1)) > 0
    val = np.where(land, 0.20 + 0.55 * lit, 0.05 + 0.12 * lit) * vis
    img, dep = splat(P[vis], val[vis], h, w, cam, fov=1.7)
    # dots are single pixels: grow them slightly so they read as dots
    img = np.maximum(img, gaussian_filter(img, 0.7) * 2.2)
    # arcs: great-circle routes lifted off the surface, hidden where the globe blocks them
    ro, f, r, u = cam
    layer = Image.new("F", (w, h), 0.0); dr = ImageDraw.Draw(layer)
    front = np.sum(norm(P) * norm(cam_pos - P), -1)
    cand = np.where(land & (front > 0.35))[0]
    hubs = P[rng.choice(cand, 22, replace=False)]
    def proj(p):
        q = p - ro; z = q @ f
        return (q @ r) / z * 1.7 * h / 2 + w / 2, -(q @ u) / z * 1.7 * h / 2 + h / 2, z
    def occluded(p):
        d = p - ro; L_ = np.linalg.norm(d); dn = d / L_
        b = ro @ dn; c = ro @ ro - 9.0; disc = b * b - c
        if disc <= 0: return False
        t0 = -b - np.sqrt(disc)
        return 0 < t0 < L_ - 1e-3
    for _ in range(arcs):
        a, b = hubs[rng.choice(len(hubs), 2, replace=False)]
        ang = np.arccos(np.clip(a @ b / 9.0, -1, 1))
        ts = np.linspace(0, 1, 120)
        pts = []
        for t in ts:
            s1 = np.sin((1 - t) * ang) / np.sin(ang + 1e-9); s2 = np.sin(t * ang) / np.sin(ang + 1e-9)
            p = (s1 * a + s2 * b); p = p / np.linalg.norm(p) * (3.0 + 0.55 * ang * np.sin(np.pi * t))
            pts.append(p)
        bright = rng.uniform(0.5, 1.0)
        for p0, p1 in zip(pts[:-1], pts[1:]):
            if occluded(p0) or occluded(p1): continue
            x0, y0, _ = proj(p0); x1, y1, _ = proj(p1)
            dr.line([(x0, y0), (x1, y1)], fill=float(bright), width=max(1, int(h / 900)))
    for p in hubs:
        if occluded(p * 1.001): continue
        x, y, _ = proj(p); rr = 2.6 * h / 1080
        dr.ellipse([x - rr, y - rr, x + rr, y + rr], fill=1.0)
    A = np.asarray(layer)
    out = np.maximum(img, A) + gaussian_filter(A, 3 * h / 1080) * 0.9
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy, cz = proj(np.zeros(3)); D_ = np.linalg.norm(ro)
    rad = np.tan(np.arcsin(3.0 / D_)) * 1.7 * h / 2
    dd = np.hypot(xx - cx, yy - cy) - rad
    atm = np.exp(-np.abs(dd) / (h * 0.012)) * 0.45 * (dd > -h * 0.01) + np.exp(-np.clip(dd, 0, None) / (h * 0.06)) * 0.12 * (dd > 0)
    return tone(out + atm, 0.0, 1.1, 1.05)

# 3 ------------------------------------------------------------- ticker tunnel
TICKS = ["BTC", "ETH", "SOL", "NKE", "ADS", "NVDA", "GOLD", "OIL", "EUR", "SPX", "TSLA", "AAPL", "XLV", "HYPE", "TAO", "ARB"]

def _ticker_texture(rows=56, length=6000, seed=3, size=26):
    rng = np.random.default_rng(seed)
    font = ImageFont.truetype(str(FONTS / "GeistMono.ttf"), size)
    tex = Image.new("L", (length, rows * size), 0); d = ImageDraw.Draw(tex)
    for r in range(rows):
        x = int(rng.uniform(0, 300)); s = ""
        while x < length:
            t = TICKS[rng.integers(len(TICKS))]; p = rng.uniform(1, 99999); c = rng.normal(0, 3)
            item = f"{t} {p:,.2f} {'+' if c >= 0 else ''}{c:.2f}%"
            d.text((x, r * size), item, fill=int(140 + 115 * rng.random()), font=font)
            x += int(d.textlength(item, font=font)) + size * 2
    return np.asarray(tex, np.float32) / 255.0, size

def ticker_tunnel(h, w, seed=3, twist=0.22):
    tex, size = _ticker_texture(seed=seed)
    th_, tw_ = tex.shape; rows = th_ // size
    y, x = np.mgrid[0:h, 0:w].astype(np.float64)
    dx = (x - w * 0.5) / h * 2; dy = -(y - h * 0.5) / h * 2; dz = np.full_like(dx, 1.25)
    rad = np.sqrt(dx ** 2 + dy ** 2) + 1e-9
    t = 1.0 / rad                                   # hit the unit cylinder
    z = t * dz
    ang = np.arctan2(dy, dx) + twist * z
    U = (z * 260) % tw_                              # along the tunnel
    V = ((ang / (2 * np.pi)) % 1) * rows             # around the tunnel
    vi = (np.floor(V) * size + (V % 1) * size * 0.95).astype(np.int64) % th_
    L = tex[vi, U.astype(np.int64)]
    lane = ((V % 1) > 0.97) * 0.18                   # faint rules between lanes
    fog = np.exp(-z / 7.0)
    core = np.exp(-rad / 0.05) * 1.3 + np.exp(-rad / 0.25) * 0.35   # light at the end of the tunnel
    out = (L * 0.95 + lane) * fog * (0.25 + 0.75 * np.clip(rad / 0.9, 0, 1)) + core
    return tone(out, 0.02, 1.0, 1.0)

# 4 ------------------------------------------------------------- ridgeline: market memory
def ridgeline(h, w, n=64, seed=9):
    S = 2; H, W = h * S, w * S
    img = Image.new("F", (W, H), 0.0); d = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)
    # a soft sun behind the range
    yy, xx = np.mgrid[0:H, 0:W]
    sun = np.exp(-(((xx - W * 0.62) ** 2 + (yy - H * 0.30) ** 2) / (H * 0.10) ** 2)) * 0.9
    sun += np.exp(-np.hypot(xx - W * 0.62, yy - H * 0.30) / (H * 0.25)) * 0.25
    base = Image.fromarray(sun.astype(np.float32), "F"); img.paste(base)
    d = ImageDraw.Draw(img)
    xs = np.linspace(0, W, 900)
    for k in range(n):                                  # back to front
        t = k / (n - 1)
        y0 = H * (0.30 + 0.62 * t ** 1.15)
        amp = H * (0.03 + 0.20 * t ** 1.4)
        series = price_walk(len(xs) + 60, seed * 100 + k, 1.0, 0.02)[30:-30]
        env = np.exp(-((xs / W - 0.55) / (0.30 + 0.1 * t)) ** 2)
        ys = y0 - amp * series * (0.35 + 0.65 * env)
        poly = [(0, H)] + list(zip(xs, ys)) + [(W, H)]
        d.polygon(poly, fill=0.0)                       # occlude what is behind
        bright = 0.35 + 0.65 * t ** 0.8
        d.line(list(zip(xs, ys)), fill=float(bright), width=max(1, int(S * (1 + 1.5 * t))))
    L = np.asarray(img.resize((w, h), Image.LANCZOS))
    return tone(L + gaussian_filter(L, h / 200) * 0.25, 0.0, 1.0, 1.0)

# ------------------------------------------------------------- raymarched pieces
import sdf as S

def _sky(sun_dir, glow=1.2, horizon=0.35, width=0.09):
    sd = norm(np.array(sun_dir, float))
    def f(rd):
        up = rd[..., 1]; sun = np.clip(np.sum(rd * sd, -1), 0, 1)
        return 0.0 + horizon * np.exp(-np.abs(up) / width) * (up > -0.05) + glow * sun ** 900 + 0.4 * sun ** 50 + 0.12 * sun ** 6
    return f

# 5 ------------------------------------------------------------- coin towers
def coin_towers(h, w, seed=21):
    C = 2.6; R = 0.95; TH = 0.16
    def heights(ix, iz):
        base = 0.8 + 4.5 * np.exp(-((ix * 0.22) ** 2)) * (0.5 + 0.5 * np.sin(iz * 0.35 + ix * 0.7))
        return np.round((base + S.hash2(ix, iz, seed) * 3.5) / TH) * TH
    def scene(p):
        ix = np.floor(p[:, 0] / C); iz = np.floor(p[:, 2] / C)
        q = p.copy(); q[:, 0] -= (ix + 0.5) * C; q[:, 2] -= (iz + 0.5) * C
        hgt = heights(ix, iz)
        ang = np.arctan2(q[:, 2], q[:, 0])
        r = np.sqrt(q[:, 0] ** 2 + q[:, 2] ** 2)
        fy = np.abs((q[:, 1] / TH) % 1 - 0.5)                     # seam between coins
        rad = R + 0.022 * (np.sin(ang * 90) > 0) - 0.05 * (fy > 0.44)
        jit = (S.hash2(ix * 7 + np.floor(q[:, 1] / TH), iz, 3) - 0.5) * 0.06   # stacks are never perfect
        dd = np.stack([r - rad - jit, np.abs(q[:, 1] - hgt / 2) - hgt / 2], -1)
        d = np.minimum(np.max(dd, -1), 0) + np.linalg.norm(np.maximum(dd, 0), axis=-1)
        empty = (S.hash2(ix, iz, 11) < 0.22)
        d = np.where(empty, 1e3, d)
        d = np.minimum(d * 0.8, C * 0.4)
        return np.minimum(d, p[:, 1] + 0.0), np.where(d < p[:, 1], 1.0, 0.2)
    ro, rd = S.camera(h, w, (-3.0, 8.5, -10.0), (1.5, 2.5, 14.0), fov=1.3)
    sun = (0.0, 0.12, 1.0)
    def gain(m, p, n):
        floor = m < 0.5
        return np.where(floor, 0.18, 1.0 + 0.35 * (np.abs(n[:, 1]) > 0.9))
    out = np.zeros((h, w), np.float32); step = max(8, 60000 // w)
    for r0 in range(0, h, step):
        L, t, hit = S.shade(scene, ro[r0:r0 + step], rd[r0:r0 + step], (-0.45, 0.55, -0.7), _sky(sun),
                            fog=0.035, amb=0.10, mat_gain=gain, steps=180, tmax=110, spec=0.9)
        out[r0:r0 + step] = L
    return tone(out, 0.02, 0.95, 1.15)

# 6 ------------------------------------------------------------- the block
def the_block(h, w, seed=31, n=7):
    c = 1.0; s = 0.43; half = (n - 1) / 2
    rng = np.random.default_rng(seed)
    ids = np.stack(np.meshgrid(*[np.arange(n)] * 3, indexing="ij"), -1).reshape(-1, 3)
    # the top-front corner is still being assembled: some cubes missing, some floating above
    corner = (ids[:, 1] >= n - 2) & (ids[:, 0] >= n - 3) & (ids[:, 2] <= 2)
    missing = set(map(tuple, ids[corner & (rng.random(len(ids)) < 0.75)]))
    floaters = [np.array(m, float) + np.array([rng.uniform(-0.2, 0.2), rng.uniform(1.6, 4.5), rng.uniform(-0.2, 0.2)]) for m in list(missing)[:9]]
    ang = 0.0
    def scene(p):
        q0 = p.copy(); q0[:, 1] -= 3.45
        c_, s_ = np.cos(ang), np.sin(ang); q = q0.copy(); q[:, 0] = c_ * q0[:, 0] - s_ * q0[:, 2]; q[:, 2] = s_ * q0[:, 0] + c_ * q0[:, 2]
        g = np.clip(np.round(q / c + half), 0, n - 1)
        loc = q - (g - half) * c
        d = S.sd_round_box(loc, (s, s, s), 0.04)
        key = g[:, 0] * 10000 + g[:, 1] * 100 + g[:, 2]
        miss = np.isin(key, [a * 10000 + b * 100 + cc for a, b, cc in missing])
        d = np.where(miss, np.maximum(S.sd_box(q, np.full(3, half * c + s)), 0.2), d)   # step over gaps
        for f in floaters:
            lf = q - (f - half) * c
            d = np.minimum(d, S.sd_round_box(lf, (s, s, s), 0.04))
        d = np.minimum(d * 0.9, 0.45)
        return np.minimum(d, p[:, 1]), np.where(d < p[:, 1], 1.0, 0.15)
    ro, rd = S.camera(h, w, (-7.2, 3.4, -9.4), (0.4, 4.6, 0.0), fov=1.25)
    def gain(m, p, n_):
        return np.where(m < 0.5, 0.06 + 0.22 * np.exp(-np.hypot(p[:, 0], p[:, 2]) / 7), 1.0)
    out = np.zeros((h, w), np.float32); step = max(8, 60000 // w)
    for r0 in range(0, h, step):
        L, t, hit = S.shade(scene, ro[r0:r0 + step], rd[r0:r0 + step], (-0.55, 0.75, -0.35), _sky((0.5, 0.25, 1.0), glow=0.9, horizon=0.25, width=0.15),
                            fog=0.008, amb=0.12, mat_gain=gain, steps=170, tmax=80, spec=0.5)
        out[r0:r0 + step] = L
    return tone(out, 0.02, 0.95, 1.1)

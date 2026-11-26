"""xLeverage art, round two: dense, elegant, mathematical. Each returns a 0..1 luminance field."""
import numpy as np
from scipy.ndimage import gaussian_filter

def _grid(h, w, scale=1.0, cx=0.5, cy=0.5):
    y, x = np.mgrid[0:h, 0:w].astype(np.float64)
    X = (x - w * cx) / h * 2 * scale; Y = -(y - h * cy) / h * 2 * scale
    return X, Y

def _lines(field, k, px, width=0.7):
    """Anti-aliased contour lines of a scalar field: k lines per unit, width in pixels."""
    gy, gx = np.gradient(field)
    g = np.sqrt(gx ** 2 + gy ** 2) + 1e-12
    f = field * k
    d = np.abs(f - np.round(f)) / (g * k)          # distance to nearest contour, in pixels
    return np.clip(1 - (d - width * 0.5), 0, 1)

def tone(L, black=0.0, white=1.0, gamma=1.0):
    return np.clip((L - black) / (white - black), 0, 1) ** gamma

# 1 ------------------------------------------------------------- chaos (Clifford attractor)
def chaos(h, w, a=-1.7, b=1.8, c=-0.9, d=-0.4, n_seeds=1_200_000, iters=50, seed=1, scale=1.5, ox=0.0, oy=0.05):
    rng = np.random.default_rng(seed)
    x = rng.uniform(-1, 1, n_seeds); y = rng.uniform(-1, 1, n_seeds)
    H = np.zeros((h, w), np.float64)
    for i in range(iters):
        x, y = np.sin(a * y) + c * np.cos(a * x), np.sin(b * x) + d * np.cos(b * y)
        if i < 8: continue
        u = ((x + ox) * 0.5 * scale * h / 2.2 + w / 2).astype(np.int64)
        v = (-(y + oy) * 0.5 * scale * h / 2.2 + h / 2).astype(np.int64)
        m = (u >= 0) & (u < w) & (v >= 0) & (v < h)
        np.add.at(H, (v[m], u[m]), 1.0)
    L = np.log1p(H) / np.log1p(np.percentile(H[H > 0], 99.7))
    glow = gaussian_filter(L, h / 90) * 0.35
    return tone(L * 0.95 + glow, 0.02, 1.0, 1.15)

# 2 ------------------------------------------------------------- liquidity (flow around a token)
def liquidity(h, w, R=0.42, U=1.0, gamma=-2.2, cx=0.5, k=16.0):
    X, Y = _grid(h, w, 1.0, cx, 0.5)
    z = X + 1j * Y
    r2 = np.abs(z) ** 2
    W = U * (z + R ** 2 / np.where(r2 < 1e-9, 1e-9, z)) + 1j * gamma / (2 * np.pi) * np.log(np.where(r2 < 1e-12, 1e-12, z))
    psi = W.imag
    lines = _lines(psi, k, 1.0, width=1.3)
    speed = np.abs(U * (1 - R ** 2 / np.where(r2 < 1e-9, 1e-9, z ** 2)) + 1j * gamma / (2 * np.pi) / np.where(r2 < 1e-12, 1e-12, z))
    inside = np.sqrt(r2) < R
    # brighter where the flow is fast (hugging the token), fading toward the edges of the frame
    vign = np.exp(-((X / 2.6) ** 2 + (Y / 1.4) ** 2))
    L = lines * (0.35 + 0.75 * np.clip(speed / 2.0, 0, 1)) * (0.45 + 0.55 * vign)
    # the token: rings and a rim
    rr = np.sqrt(r2) / R
    coin = 0.10 + 0.55 * (np.abs(rr - 0.78) < 0.025) + 0.35 * (np.abs(rr - 0.55) < 0.015) + 0.9 * (rr > 0.965)
    L = np.where(inside, coin, L)
    halo = np.exp(-np.clip(np.sqrt(r2) - R, 0, None) / 0.07) * 0.35 * (~inside)
    return tone(L + halo, 0.0, 1.0, 1.0)

# 3 ------------------------------------------------------------- long / short (field lines between two poles)
def long_short(h, w, d=0.62, k=18.0, cx=0.5):
    X, Y = _grid(h, w, 1.0, cx, 0.5)
    th1 = np.arctan2(Y, X + d); th2 = np.arctan2(Y, X - d)
    flux = (th1 - th2) / np.pi                       # field lines are contours of this
    pot = np.log(np.hypot(X + d, Y) / np.hypot(X - d, Y))   # equipotentials
    fl = _lines(np.unwrap(flux, axis=1), k, 1.0, width=1.2)
    eq = _lines(pot, 3.2, 1.0, width=0.8) * 0.14
    r1 = np.hypot(X + d, Y); r2 = np.hypot(X - d, Y)
    near = np.exp(-np.minimum(r1, r2) / 0.6)
    vign = np.exp(-((X / 2.4) ** 2 + (Y / 1.3) ** 2))
    L = (fl * (0.35 + 0.65 * near) + eq) * (0.3 + 0.7 * vign)
    P = 0.085
    for rr in (r1, r2):
        L = np.where(rr < P, 0.95, L)
        L = L + np.exp(-np.clip(rr - P, 0, None) / 0.05) * 0.5
    return tone(L, 0.0, 1.0, 1.0)

# 4 ------------------------------------------------------------- above the clouds
import sdf as S
from sdf import norm

def _hash(ix, iz, s=0):
    h = (ix * 374761393 + iz * 668265263 + s * 982451653) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return (h & 0xFFFF) / 65535.0

def vnoise(x, z, s=0):
    ix = np.floor(x).astype(np.int64); iz = np.floor(z).astype(np.int64)
    fx = x - ix; fz = z - iz
    ux = fx * fx * (3 - 2 * fx); uz = fz * fz * (3 - 2 * fz)
    a = _hash(ix, iz, s); b = _hash(ix + 1, iz, s); c = _hash(ix, iz + 1, s); d = _hash(ix + 1, iz + 1, s)
    return a + (b - a) * ux + (c - a) * uz + (a - b - c + d) * ux * uz

def fbm2(x, z, octaves=6, s=0):
    v = np.zeros_like(x); amp = 0.5; f = 1.0
    for o in range(octaves):
        v += amp * vnoise(x * f, z * f, s + o); f *= 2.03; amp *= 0.5
    return v

def cloud_h(x, z):
    n = fbm2(x * 0.11, z * 0.11, 6, 3)
    billow = 1 - np.abs(2 * fbm2(x * 0.22 + 7, z * 0.22, 4, 9) - 1)
    return 1.4 * (n ** 1.5) * 3.2 + 0.9 * billow ** 2

def clouds_lever(h, w, with_lever=True, cam=(5.0, 4.6, -17.0), target=(1.2, 4.2, 0.0), fov=1.3, sun_dir=(-0.42, 0.10, 1.0)):
    piv = np.array([0.0, 4.6, 0.0], np.float32); ang = -0.105; L0, L1 = -5.0, 14.0; R, T = 2.6, 0.30
    def lever_sdf(p):
        q = S.rot_z(p - np.array([0, 2.55, 0], np.float32), np.pi / 4) if hasattr(S, "rot_z") else None
        c45 = np.cos(np.pi / 4); s45 = np.sin(np.pi / 4); pp = p - np.array([0, 4.6 - 3.0 * 2 ** 0.5, 0], np.float32)
        q = pp.copy(); q[:, 0] = c45 * pp[:, 0] - s45 * pp[:, 1]; q[:, 1] = s45 * pp[:, 0] + c45 * pp[:, 1]
        d_ful = np.maximum(S.sd_box(q, np.array([3.0, 3.0, 1.1], np.float32)), -(p[:, 1] + 1.5))
        ca, sa = np.cos(-ang), np.sin(-ang); b0 = p - piv
        b = b0.copy(); b[:, 0] = ca * b0[:, 0] - sa * b0[:, 1]; b[:, 1] = sa * b0[:, 0] + ca * b0[:, 1]
        d_beam = S.sd_box(b - np.array([(L0 + L1) / 2, 0.22, 0], np.float32), np.array([(L1 - L0) / 2, 0.2, 0.75], np.float32))
        c = b - np.array([L0 + 2.2, 0.42 + R, 0.0], np.float32)
        cy_, sy_ = np.cos(0.55), np.sin(0.55); cc = c.copy(); cc[:, 0] = cy_ * c[:, 0] - sy_ * c[:, 2]; cc[:, 2] = sy_ * c[:, 0] + cy_ * c[:, 2]
        r = np.sqrt(cc[:, 0] ** 2 + cc[:, 1] ** 2); an = np.arctan2(cc[:, 1], cc[:, 0])
        rim = R + 0.035 * (np.sin(an * 110) > 0)
        dd = np.stack([r - rim, np.abs(cc[:, 2]) - T], -1)
        d_coin = np.minimum(np.max(dd, -1), 0) + np.linalg.norm(np.maximum(dd, 0), axis=-1)
        d_coin = d_coin - (np.where(np.abs(r - 2.05) < 0.14, 0.04, 0) + np.where(r < 0.8, 0.05, 0)) * (np.abs(cc[:, 2]) > T - 0.01)
        k = b - np.array([L1 - 1.1, 0.42 + 0.8, 0.0], np.float32)
        d_blk = S.sd_round_box(k, (0.8, 0.8, 0.8), 0.06)
        return np.minimum(np.minimum(d_ful, d_beam), np.minimum(d_coin, d_blk))
    def scene(p):
        dc = (p[:, 1] - cloud_h(p[:, 0], p[:, 2])) * 0.32
        if not with_lever: return dc, np.zeros(len(p), np.float32)
        dl = lever_sdf(p)
        return np.minimum(dc, dl), np.where(dl < dc, 1.0, 0.0).astype(np.float32)
    sd = norm(np.array(sun_dir, np.float32))
    def sky(rd):
        up = rd[..., 1]; sun = np.clip(np.sum(rd * sd, -1), 0, 1)
        ang = np.arctan2(rd[..., 1] - sd[1], rd[..., 0] - sd[0])
        rays = (0.5 + 0.5 * np.cos(ang * 23) * np.cos(ang * 7 + 1.3)) * sun ** 10 * 0.13
        return 0.02 + 0.55 * np.exp(-np.clip(up, 0, None) / 0.10) + 1.3 * sun ** 1200 + 0.45 * sun ** 60 + 0.12 * sun ** 5 + rays
    ro_all, rd_all = S.camera(h, w, cam, target, fov=fov)
    out = np.zeros((h, w), np.float32)
    step = max(8, 60000 // w)                      # rows per strip: keeps memory flat at any size
    for r0 in range(0, h, step):
        ro = ro_all[r0:r0 + step]; rd = rd_all[r0:r0 + step]
        t, hit, mat = S.march(scene, ro, rd, steps=260, tmax=160, maxstep=0.9)
        L = sky(rd).astype(np.float32)
        if hit.any():
            p = (ro + rd * t[..., None])[hit]; m = mat[hit]
            n = S.normal(scene, p, e=0.02)
            dif = np.clip(n @ sd, 0, 1)
            ch = np.clip((p[:, 1] - 0.4) / 4.2, 0, 1)
            back = np.clip(np.sum(rd[hit] * sd, -1), 0, 1) ** 5
            up = np.clip(n[:, 1], 0, 1)
            cloud = 0.05 + 0.42 * up * ch + 0.22 * dif * (0.3 + 0.7 * ch) + 0.30 * ch ** 1.8 + 0.55 * back * ch ** 1.3
            shd = S.soft_shadow(scene, p + n * 0.05, sd, k=8, steps=24, tmax=20) if with_lever else 1.0
            rim = np.clip(1 - np.abs(np.sum(n * -rd[hit], -1)), 0, 1) ** 3 * back
            obj = 0.015 + 0.30 * dif * shd + 0.9 * rim
            col = np.where(m > 0.5, obj, cloud * (0.45 + 0.55 * shd))
            fog = np.exp(-np.where(m > 0.5, 0.006, 0.03) * t[hit]); col = col * fog + (0.55 + 0.4 * back) * (1 - fog)
            L[hit] = col
        out[r0:r0 + step] = L
    L = out
    return np.clip((L - 0.02) / 0.95, 0, 1) ** 1.1

# 5 ------------------------------------------------------------- consensus v2
def consensus(h, w, seed=11, n=2200):
    from PIL import Image, ImageDraw
    from scipy.spatial import cKDTree
    rng = np.random.default_rng(seed)
    u = rng.uniform(0, 2 * np.pi, n); v = rng.uniform(0, 2 * np.pi, n)
    Rr = 6.0; rr = 2.2 + rng.normal(0, 0.28, n)
    P = np.stack([(Rr + rr * np.cos(v)) * np.cos(u), rr * np.sin(v) * 0.85, (Rr + rr * np.cos(v)) * np.sin(u)], -1)
    c, s_ = np.cos(0.5), np.sin(0.5); P[:, 1], P[:, 2] = c * P[:, 1] - s_ * P[:, 2], s_ * P[:, 1] + c * P[:, 2]
    P[:, 2] += 17.5
    f = 1.05 * h
    sx = w * 0.5 + P[:, 0] / P[:, 2] * f; sy = h * 0.52 - P[:, 1] / P[:, 2] * f
    depth = np.clip((P[:, 2] - 11) / 13, 0, 1)
    near = np.zeros((h, w), np.float32); far = np.zeros((h, w), np.float32)
    imN = Image.new("F", (w, h), 0.0); imF = Image.new("F", (w, h), 0.0)
    dN = ImageDraw.Draw(imN); dF = ImageDraw.Draw(imF)
    tree = cKDTree(P); _, nb = tree.query(P, 4)
    for i in range(n):
        for j in nb[i, 1:]:
            if j > i:
                dd = (depth[i] + depth[j]) / 2
                (dF if dd > 0.55 else dN).line([(sx[i], sy[i]), (sx[j], sy[j])], fill=float(0.22 + 0.5 * (1 - dd)), width=1)
    for i in range(n):
        r = (0.8 + 2.2 * (1 - depth[i])) * h / 1080
        hot = rng.random() < 0.035
        k = 2.2 if hot else 1.0
        (dF if depth[i] > 0.55 else dN).ellipse([sx[i] - r * k, sy[i] - r * k, sx[i] + r * k, sy[i] + r * k], fill=float(1.0 if hot else 0.75 + 0.25 * (1 - depth[i])))
    N = np.asarray(imN); F = gaussian_filter(np.asarray(imF), 1.2 * h / 1080) * 1.4
    glow = gaussian_filter(N, 7 * h / 1080) * 0.7
    yy, xx = np.mgrid[0:h, 0:w] / h
    halo = 0.16 * np.exp(-(((xx - 0.5 * w / h) ** 2) / 0.35 + ((yy - 0.52) ** 2) / 0.08))
    return tone(np.maximum(N, F) + glow + halo, 0.0, 1.0, 1.05)

# 6 ------------------------------------------------------------- depth (an order book as a skyline)
def depth(h, w, seed=5, gap=0.035):
    rng = np.random.default_rng(seed)
    X, Y = np.mgrid[0:h, 0:w][1] / w, np.mgrid[0:h, 0:w][0] / h
    cols = np.arange(w)
    mid = 0.5
    # cumulative depth: grows away from the spread, with walls (large resting orders)
    dist = np.abs(cols / w - mid) - gap / 2
    base = np.clip(dist, 0, None)
    walls = sum(a * (1 / (1 + np.exp(-(base - c) / 0.004))) for a, c in rng.uniform([0.04, 0.02], [0.12, 0.42], (7, 2)))
    cum = (base * 0.9 + walls * 0.55 + 0.02 * np.sin(cols * 0.11) * base) * (dist > 0)
    top = 0.86 - np.clip(cum, 0, 0.7)
    every = (cols % 3 == 0)                                   # hairlines every third pixel
    lines = (Y >= top[None, :]) & every[None, :] & (Y < 0.86)
    t = np.clip((Y - top[None, :]) / (0.86 - top[None, :] + 1e-6), 0, 1)
    L = np.where(lines, 0.95 - 0.75 * t, 0.0)
    edge = np.abs(Y - top[None, :]) < 1.5 / h
    L = np.where(edge & (dist[None, :] > 0) & (Y < 0.86), 1.0, L)
    floor = np.abs(Y - 0.86) < 0.8 / h
    L = np.where(floor, 0.5, L)
    refl = (Y > 0.865) & every[None, :] & (Y < 0.86 + (0.86 - top[None, :]) * 0.35)
    L = np.where(refl, 0.22 * (1 - (Y - 0.86) / (0.3)), L)
    glow = gaussian_filter(L, 10 * h / 1080) * 0.5
    return tone(L + glow, 0.0, 1.0, 1.0)

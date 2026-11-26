"""xLeverage art: finance and web3 subjects rendered in 3D, then dithered."""
import numpy as np
import sdf as S
from sdf import norm

def sky_dusk(sun_dir, glow=0.9, base=0.02, horizon=0.35):
    sd = norm(np.array(sun_dir, np.float32))
    def f(rd):
        up = np.clip(rd[..., 1], -1, 1)
        hz = np.exp(-np.abs(up) / 0.12) * horizon
        sun = np.clip(np.sum(rd * sd, -1), 0, 1)
        return base + hz + glow * sun ** 600 + 0.25 * sun ** 30 + 0.08 * sun ** 4
    return f

# 1 ------------------------------------------------------------- candle sculpture
def candle_city(h, w, seed=3, key=(-0.85, 0.45, -0.25), rows=2, cam=(-6.5, 5.5, 1.0), target=(4.0, 6.5, 20.0), fov=0.95):
    """Parallel price series as floating 3D candlesticks, receding diagonally into the light."""
    CZ, RX = 1.35, 4.2
    rng = np.random.default_rng(seed)
    N = 160
    walks = []
    for r in range(rows):
        steps = rng.normal(0.10, 0.9, N); steps = np.convolve(steps, np.ones(3) / 3, "same")
        wk = np.concatenate([[0], np.cumsum(steps)])
        wk = wk - np.linspace(0, wk[-1], len(wk)) * 0.85          # keep a gentle uptrend, not a runaway
        wk = (wk - wk[:40].mean()) / (np.ptp(wk[:120]) + 1e-6) * 16.0
        walks.append(wk)
    W = np.stack(walks)  # rows x N+1 closes
    def scene(p):
        ir = np.clip(np.round(p[:, 0] / RX), 0, rows - 1).astype(int)
        iz = np.floor(p[:, 2] / CZ); izc = np.clip(iz, 0, N - 1).astype(int)
        q = p.copy(); q[:, 0] -= ir * RX; q[:, 2] -= (iz + 0.5) * CZ
        o = W[ir, izc]; c = W[ir, izc + 1]
        lo = np.minimum(o, c); hi = np.maximum(np.maximum(o, c), lo + 1.1 + S.hash2(ir, iz, 4) * 1.4)
        base = 4.0 + ir * 3.0
        y0 = base + lo; y1 = base + hi
        qb = q.copy(); qb[:, 1] -= (y0 + y1) * 0.5
        hb = np.stack([np.full(len(p), 0.42), (y1 - y0) * 0.5, np.full(len(p), 0.42)], -1)
        d_body = S.sd_box(qb, hb)
        w0 = y0 - 0.25 - S.hash2(ir, iz, 9) * 0.9; w1 = y1 + 0.25 + S.hash2(iz, ir, 7) * 1.0
        qw = q.copy(); qw[:, 1] -= (w0 + w1) * 0.5
        hw = np.stack([np.full(len(p), 0.07), (w1 - w0) * 0.5, np.full(len(p), 0.07)], -1)
        d = np.minimum(d_body, S.sd_box(qw, hw))
        d = np.where((iz < 0) | (iz >= N), np.maximum(np.abs(p[:, 2] - N * CZ / 2) - N * CZ / 2, 0.5), d)
        d = np.minimum(d, np.minimum(CZ * 0.45, RX * 0.3))
        m = np.where(c >= o, 1.0, 0.42)
        return d, m
    ro, rd = S.camera(h, w, cam, target, fov=fov)
    sun = (0.35, 0.06, 1.0)
    L, t, hit = S.shade(scene, ro, rd, key, sky_dusk(sun, glow=1.0, horizon=0.42, base=0.0),
                        fog=0.024, amb=0.14, mat_gain=lambda m, p, n: m * 1.5, steps=170, tmax=110)
    return np.clip((L - 0.02) / 0.9, 0, 1) ** 1.15


def rot_y(p, a):
    c, s = np.cos(a), np.sin(a); q = p.copy()
    q[:, 0] = c * p[:, 0] - s * p[:, 2]; q[:, 2] = s * p[:, 0] + c * p[:, 2]; return q

def rot_x(p, a):
    c, s = np.cos(a), np.sin(a); q = p.copy()
    q[:, 1] = c * p[:, 1] - s * p[:, 2]; q[:, 2] = s * p[:, 1] + c * p[:, 2]; return q

# 2 ------------------------------------------------------------- the chain
def chain(h, w, seed=5, n=40, gap=3.4):
    i_all = np.arange(n)
    cx = np.sin(i_all * 0.28) * 3.2; cy = 4.2 + np.sin(i_all * 0.19 + 1) * 1.2; cz = i_all * gap
    ang = i_all * 0.42 + seed; tilt = np.sin(i_all * 0.5) * 0.35
    def scene(p):
        i = np.clip(np.round(p[:, 2] / gap), 0, n - 1).astype(int)
        best = np.full(len(p), 1e3, np.float32); m = np.zeros(len(p), np.float32)
        for di in (-1, 0, 1):
            j = np.clip(i + di, 0, n - 1)
            q = p - np.stack([cx[j], cy[j], cz[j]], -1)
            q = rot_x(rot_y(q, ang[j]), tilt[j])
            d = S.sd_round_box(q, (1.15, 1.15, 1.15), 0.14)
            jn = np.clip(j + 1, 0, n - 1)
            a = np.stack([cx[j], cy[j], cz[j]], -1); b = np.stack([cx[jn], cy[jn], cz[jn]], -1)
            pa = p - a; ba = b - a
            hh = np.clip(np.sum(pa * ba, -1) / (np.sum(ba * ba, -1) + 1e-6), 0, 1)
            dl = np.linalg.norm(pa - ba * hh[:, None], axis=-1) - 0.09
            dd = np.minimum(d, dl)
            sel = dd < best; best = np.where(sel, dd, best); m = np.where(sel, np.where(d < dl, 1.0, 0.7), m)
        return np.minimum(best, 1.2), m
    def gain(m, p, n_):
        # engraved data grid on every face: blocks carry information
        i = np.clip(np.round(p[:, 2] / gap), 0, n - 1).astype(int)
        q = rot_x(rot_y(p - np.stack([cx[i], cy[i], cz[i]], -1), ang[i]), tilt[i])
        g = np.abs(np.modf(q * 4.0 + 10)[0] - 0.5)
        lines = (np.sort(g, -1)[:, 1] > 0.44)
        return m * np.where(lines & (m > 0.9), 0.35, 1.0)
    ro, rd = S.camera(h, w, (-11.0, 1.6, 6.0), (0.5, 5.6, 22.0), fov=1.05)
    L, t, hit = S.shade(scene, ro, rd, (-0.45, 0.7, -0.55), sky_dusk((0.25, 0.08, 1.0), glow=1.0, horizon=0.4, base=0.0),
                        fog=0.03, amb=0.14, mat_gain=gain, steps=150, tmax=150)
    return np.clip((L - 0.02) / 0.9, 0, 1) ** 1.1

# 3 ------------------------------------------------------------- the token
def token(h, w, seed=7):
    R, T = 4.0, 0.34
    ctr = np.array([1.2, R + 0.02, 14.0], np.float32); yaw = 1.0
    def scene(p):
        q = rot_y(p - ctr, yaw)
        ang = np.arctan2(q[:, 1], q[:, 0])
        rim = R + 0.05 * (np.sin(ang * 140) > 0)
        d_coin = S.sd_cyl_z(q, 0, T) if False else None
        r = np.sqrt(q[:, 0] ** 2 + q[:, 1] ** 2)
        dd = np.stack([r - rim, np.abs(q[:, 2]) - T], -1)
        d_coin = np.minimum(np.max(dd, -1), 0) + np.linalg.norm(np.maximum(dd, 0), axis=-1)
        # face relief: two raised rings and a raised core
        relief = np.where(np.abs(r - 3.2) < 0.18, 0.05, 0) + np.where(np.abs(r - 2.3) < 0.08, 0.04, 0) + np.where(r < 1.2, 0.06, 0)
        d_coin = d_coin - relief * (np.abs(q[:, 2]) > T - 0.01)
        floor = p[:, 1]
        m = np.where(d_coin < floor, 1.0, 0.38)
        return np.minimum(d_coin * 0.8, floor), m
    ro, rd = S.camera(h, w, (-2.0, 2.4, 3.0), (1.6, 3.6, 14.0), fov=1.2)
    sun = (0.355, 0.16, 0.92)
    def gain(m, p, n_):
        q = rot_y(p - ctr, yaw); r = np.sqrt(q[:, 0] ** 2 + q[:, 1] ** 2)
        floor = m < 0.5
        grid = (np.abs(np.modf(p[:, 0] * 0.5 + 50)[0] - 0.5) > 0.47) | (np.abs(np.modf(p[:, 2] * 0.5 + 50)[0] - 0.5) > 0.47)
        face = 0.78 - 0.45 * ((np.abs(r - 3.2) < 0.2) | (np.abs(r - 2.3) < 0.1)) + 0.12 * (r < 1.2) + 0.25 * (r > 3.92)
        return np.where(floor, 0.16 + 0.42 * grid * np.exp(-np.abs(p[:, 2] - 14) / 18), face)
    L, t, hit = S.shade(scene, ro, rd, (-0.55, 0.45, -0.7), sky_night(sun, glow=1.3, horizon=0.24, width=0.08),
                        fog=0.03, amb=0.12, mat_gain=gain, steps=140, tmax=120, spec=0.6)
    return np.clip((L - 0.02) / 0.9, 0, 1) ** 1.1

# 4 ------------------------------------------------------------- volatility surface
def vol_surface(h, w, seed=9):
    def hf(x, z):
        smile = 0.022 * x ** 2 * (1.0 + 1.2 * np.exp(-np.maximum(z + 4, 0) / 8.0))
        return 1.2 + smile + 0.35 * np.sin(x * 0.7 + z * 0.3) * np.exp(-z / 30) + 0.15 * np.sin(z * 0.9 + seed)
    def scene(p):
        d = (p[:, 1] - hf(p[:, 0], p[:, 2])) * 0.35
        return d, np.ones(len(p), np.float32)
    def gain(m, p, n_):
        gx = np.abs(np.modf(p[:, 0] * 1.0 + 100)[0] - 0.5) > 0.482
        gz = np.abs(np.modf(p[:, 2] * 1.0 + 100)[0] - 0.5) > 0.482
        return 0.5 + 1.2 * (gx | gz)
    ro, rd = S.camera(h, w, (-12.0, 14.0, -12.0), (0.0, 2.0, 8.0), fov=1.2)
    L, t, hit = S.shade(scene, ro, rd, (-0.4, 0.8, 0.45), sky_dusk((0.2, 0.05, 1.0), glow=0.9, horizon=0.4, base=0.0),
                        fog=0.035, amb=0.10, mat_gain=gain, steps=180, tmax=90)
    return np.clip((L - 0.02) / 0.9, 0, 1) ** 1.1

# 5 ------------------------------------------------------------- the network
def network(h, w, seed=11, n=520):
    from PIL import Image, ImageDraw, ImageFilter
    rng = np.random.default_rng(seed)
    # nodes on a torus-like shell: an orbiting network
    u = rng.uniform(0, 2 * np.pi, n); v = rng.uniform(0, 2 * np.pi, n)
    Rr, rr = 6.0, 2.4 + rng.normal(0, 0.35, n)
    P = np.stack([(Rr + rr * np.cos(v)) * np.cos(u), rr * np.sin(v) * 0.8, (Rr + rr * np.cos(v)) * np.sin(u)], -1)
    P = rot_x(P, 0.55); P[:, 2] += 18
    f = 1.1 * h
    sx = w * 0.56 + P[:, 0] / P[:, 2] * f; sy = h * 0.5 - P[:, 1] / P[:, 2] * f
    depth = np.clip((P[:, 2] - 10) / 16, 0, 1)
    img = Image.new("F", (w, h), 0.0); dr = ImageDraw.Draw(img)
    from scipy.spatial import cKDTree
    tree = cKDTree(P); _, nb = tree.query(P, 4)
    for i in range(n):
        for j in nb[i, 1:]:
            if j > i:
                b = 0.10 + 0.32 * (1 - (depth[i] + depth[j]) / 2)
                dr.line([(sx[i], sy[i]), (sx[j], sy[j])], fill=float(b), width=max(1, int(h / 540)))
    L = np.asarray(img)
    glow = Image.new("F", (w, h), 0.0); dg = ImageDraw.Draw(glow)
    for i in range(n):
        r = (0.6 + 1.6 * (1 - depth[i])) * h / 540; b = 0.6 + 0.4 * (1 - depth[i])
        hot = rng.random() < 0.05
        dg.ellipse([sx[i] - r * (2 if hot else 1), sy[i] - r * (2 if hot else 1), sx[i] + r * (2 if hot else 1), sy[i] + r * (2 if hot else 1)], fill=float(b))
    from scipy.ndimage import gaussian_filter
    G = np.asarray(glow); Gb = gaussian_filter(G, 6 * h / 540)
    yy, xx = np.mgrid[0:h, 0:w] / h
    halo = 0.22 * np.exp(-(((xx - 0.56 * w / h) ** 2 + (yy - 0.5) ** 2) / 0.12))
    return np.clip(np.maximum(L, G) + Gb * 0.8 + halo, 0, 1)


def rot_z(p, a):
    c, s = np.cos(a), np.sin(a); q = p.copy()
    q[:, 0] = c * p[:, 0] - s * p[:, 1]; q[:, 1] = s * p[:, 0] + c * p[:, 1]; return q

def sky_night(sun_dir, glow=1.0, horizon=0.18, base=0.0, width=0.10):
    sd = norm(np.array(sun_dir, np.float32))
    def f(rd):
        up = rd[..., 1]
        hz = np.exp(-np.abs(up) / width) * horizon * (up > -0.02)
        sun = np.clip(np.sum(rd * sd, -1), 0, 1)
        return base + hz + glow * sun ** 900 + 0.35 * sun ** 60 + 0.10 * sun ** 6
    return f

def grid_gain(p, spacing=2.0, width=0.035, fade=40.0, floor_level=0.28, line=0.75):
    gx = np.abs(np.modf(p[:, 0] / spacing + 1000)[0] - 0.5) > 0.5 - width
    gz = np.abs(np.modf(p[:, 2] / spacing + 1000)[0] - 0.5) > 0.5 - width
    return floor_level + line * (gx | gz) * np.exp(-np.abs(p[:, 2]) / fade)

# 6 ------------------------------------------------------------- the lever
def lever(h, w, seed=13):
    """A small block on the long arm lifts a giant token on the short arm: leverage."""
    piv = np.array([0.0, 2.05, 0.0], np.float32); ang = -0.105         # long arm (block) down, short arm (token) up
    L0, L1 = -5.0, 14.0
    R, T = 2.6, 0.30
    # coin sits on the short (left) end, block on the long (right) end, both in beam space
    def scene(p):
        floor = p[:, 1]
        # fulcrum: a triangular prism (diamond cut by the floor)
        q = rot_z(p - np.array([0.0, 0.0, 0.0], np.float32), np.pi / 4)
        d_ful = np.maximum(S.sd_box(q, np.array([1.45, 1.45, 1.1], np.float32)), -p[:, 1])
        # beam
        b = rot_z(p - piv, -ang)
        d_beam = S.sd_box(b - np.array([(L0 + L1) / 2, 0.22, 0], np.float32), np.array([(L1 - L0) / 2, 0.2, 0.75], np.float32))
        # token standing on the left end of the beam
        c = b - np.array([L0 + 2.2, 0.42 + R, 0.0], np.float32)
        c = rot_y(c, 0.55)
        r = np.sqrt(c[:, 0] ** 2 + c[:, 1] ** 2); ang_c = np.arctan2(c[:, 1], c[:, 0])
        rim = R + 0.035 * (np.sin(ang_c * 110) > 0)
        dd = np.stack([r - rim, np.abs(c[:, 2]) - T], -1)
        d_coin = np.minimum(np.max(dd, -1), 0) + np.linalg.norm(np.maximum(dd, 0), axis=-1)
        relief = np.where(np.abs(r - 2.05) < 0.14, 0.04, 0) + np.where(r < 0.8, 0.05, 0)
        d_coin = d_coin - relief * (np.abs(c[:, 2]) > T - 0.01)
        # a small block on the right end
        k = b - np.array([L1 - 1.1, 0.42 + 0.8, 0.0], np.float32)
        d_blk = S.sd_round_box(rot_y(k, 0.35), (0.8, 0.8, 0.8), 0.06)
        ds = [floor, d_ful, d_beam, d_coin, d_blk]
        D_ = np.stack(ds, -1); i = np.argmin(D_, -1)
        mats = np.array([0.0, 0.85, 0.95, 1.0, 1.05], np.float32)
        return D_.min(-1), mats[i] + (i == 0) * 0.0
    def gain(m, p, n):
        floor = m < 0.01
        return np.where(floor, grid_gain(p, 2.0, 0.022, 30.0, 0.16, 0.42), m)
    ro, rd = S.camera(h, w, (6.0, 2.3, -15.0), (1.6, 3.8, 0.0), fov=1.3)
    sun = (-0.55, 0.05, 1.0)
    L, t, hit = S.shade(scene, ro, rd, (0.55, 0.62, -0.55), sky_night(sun, glow=1.0, horizon=0.22),
                        fog=0.018, amb=0.10, mat_gain=gain, steps=160, tmax=120, spec=0.5)
    return np.clip((L - 0.015) / 0.92, 0, 1) ** 1.12


def supersample(fn, h, w, k=2, **kw):
    """Render at k x resolution and box-filter down: clean edges, smooth tone before dithering."""
    from PIL import Image
    L = fn(h * k, w * k, **kw)
    return np.asarray(Image.fromarray(L.astype(np.float32), "F").resize((w, h), Image.BOX))

"""Tiny numpy raymarcher: signed-distance scenes with soft shadows, AO and fog.
Output is a 0..1 luminance field for the dither engine."""
import numpy as np

def norm(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)

def camera(h, w, ro, ta, fov=1.6, roll=0.0):
    ro = np.array(ro, np.float32); ta = np.array(ta, np.float32)
    f = norm(ta - ro); up = np.array([np.sin(roll), np.cos(roll), 0], np.float32)
    r = norm(np.cross(f, up)); u = np.cross(r, f)
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    px = (2 * (xs + 0.5) - w) / h; py = -(2 * (ys + 0.5) - h) / h
    rd = norm(px[..., None] * r + py[..., None] * u + fov * f)
    return np.broadcast_to(ro, rd.shape).copy(), rd

def march(scene, ro, rd, steps=110, tmax=120.0, eps=2e-3, maxstep=None):
    sh = ro.shape[:-1]; ro = ro.reshape(-1, 3); rd = rd.reshape(-1, 3)
    t = np.zeros(len(ro), np.float32); hit = np.zeros(len(ro), bool); mat = np.zeros(len(ro), np.float32)
    act = np.arange(len(ro))
    for _ in range(steps):
        if len(act) == 0: break
        p = ro[act] + rd[act] * t[act, None]
        d, m = scene(p)
        if maxstep is not None: d = np.minimum(d, maxstep)
        done = d < eps * (1 + t[act] * 0.02)
        hit[act[done]] = True; mat[act[done]] = m[done]
        t[act] += d * 0.9
        act = act[~done & (t[act] < tmax)]
    return t.reshape(sh), hit.reshape(sh), mat.reshape(sh)

def normal(scene, p, e=2e-3):
    sh = p.shape; p = p.reshape(-1, 3); n = np.zeros_like(p)
    for i in range(3):
        o = np.zeros(3, np.float32); o[i] = e
        n[:, i] = scene(p + o)[0] - scene(p - o)[0]
    return norm(n).reshape(sh)

def soft_shadow(scene, p, ld, k=10.0, steps=40, tmax=30.0):
    sh = p.shape[:-1]; p = p.reshape(-1, 3); res = np.ones(len(p), np.float32); t = np.full(len(p), 0.04, np.float32)
    for _ in range(steps):
        d, _ = scene(p + ld * t[:, None])
        res = np.minimum(res, k * d / t)
        t += np.clip(d, 0.02, 0.6)
        if (t > tmax).all(): break
    return np.clip(res, 0, 1).reshape(sh)

def ao(scene, p, n, steps=5, delta=0.18):
    sh = p.shape[:-1]; p = p.reshape(-1, 3); n = n.reshape(-1, 3); occ = np.zeros(len(p), np.float32)
    for i in range(1, steps + 1):
        h = delta * i; d, _ = scene(p + n * h)
        occ += (h - d) / (2 ** i)
    return np.clip(1 - 3 * occ, 0, 1).reshape(sh)

# ---------------------------------------------------------------- primitives
def sd_box(p, b):
    q = np.abs(p) - b
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(np.max(q, axis=-1), 0)

def sd_round_box(p, b, r): return sd_box(p, np.asarray(b) - r) - r

def sd_cyl_z(p, r, hz):
    """Cylinder along z: radius r, half-thickness hz."""
    d = np.stack([np.sqrt(p[:, 0] ** 2 + p[:, 1] ** 2) - r, np.abs(p[:, 2]) - hz], -1)
    return np.minimum(np.max(d, -1), 0) + np.linalg.norm(np.maximum(d, 0), axis=-1)

def sd_capsule(p, a, b, r):
    pa = p - a; ba = b - a
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    return np.linalg.norm(pa - ba * h[:, None], axis=-1) - r

def hash2(i, j, s=0.0):
    return np.modf(np.sin(i * 127.1 + j * 311.7 + s * 74.7) * 43758.5453)[0] % 1.0

def shade(scene, ro, rd, light, sky_fn, fog=0.025, amb=0.08, mat_gain=None, steps=110, tmax=120.0, maxstep=None, spec=0.0):
    t, hit, mat = march(scene, ro, rd, steps, tmax, maxstep=maxstep)
    h, w = t.shape
    L = sky_fn(rd).astype(np.float32)
    if hit.any():
        p = (ro + rd * t[..., None])[hit]
        n = normal(scene, p)
        ld = norm(np.array(light, np.float32))
        dif = np.clip(n @ ld, 0, 1)
        shd = soft_shadow(scene, p + n * 0.01, ld)
        occ = ao(scene, p, n)
        g = np.ones(len(p), np.float32) if mat_gain is None else mat_gain(mat[hit], p, n)
        col = (amb * occ + dif * shd) * g
        if spec:
            hv = norm(ld - rd[hit]); col += spec * np.clip(n @ hv[..., None] if False else np.sum(n * hv, -1), 0, 1) ** 40 * shd
        fg = np.exp(-fog * t[hit])
        L[hit] = col * fg + sky_fn(rd[hit]) * (1 - fg)
    return np.clip(L, 0, 1), t, hit
